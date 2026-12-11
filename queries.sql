-- The Starbucks Data Fix: price vs volume, 4 queries (plus the 2 short versions shown on screen) on Starbucks' own quarterly earnings releases (FY2023 Q1 onwards)
-- Data: data/starbucks_quarterly_comps.csv (built by build_data.py from the SEC 8-K exhibit 99.1 releases, CIK 829224)
-- Every % is a change vs the same quarter a year earlier, in US company-operated stores open 13 months or longer.
--   comp = comparable store sales (the sales number), transactions = number of orders, ticket = average spend per order.
-- New quarter: add one line to build_data.py, rebuild, rerun. Nothing below needs editing.
CREATE OR REPLACE TABLE sbux AS SELECT * FROM read_csv_auto('data/starbucks_quarterly_comps.csv');

-- Q1. Split sales into its two parts, for each quarter: how many orders (volume) and how much each order cost (price)
-- us_comp_pct | Comparable Store Sales | 기존점 매출 성장률
-- us_transactions_pct | Change in Transactions | 주문 건수 변화율
-- us_ticket_pct | Change in Ticket | 주문 1건당 평균 결제액(객단가) 변화율
SELECT fiscal_quarter, quarter_end,
       us_comp_pct         AS sales,
       us_transactions_pct AS orders,
       us_ticket_pct       AS avg_bill
FROM sbux ORDER BY quarter_end;

-- Q2. Count the quarters where fewer orders came in but each order cost more (price hiding a fall in volume)
-- 고객수는 줄었는데 객단가가 오른 분기
-- 매출 5% 상승 보고 시, 해당 기간에 고객이 늘은건지? 가격이 상승한건지? 세부사항 확인을 위해
-- 실제 가격은 계속 상승, 고객은 2024년에 줄었음을 확인
SELECT COUNT(*)            AS quarters,
       MIN(fiscal_quarter) AS first_quarter,
       MAX(fiscal_quarter) AS last_quarter,
       MIN(us_transactions_pct) AS worst_orders_pct
FROM sbux
WHERE us_transactions_pct < 0 AND us_ticket_pct > 0;

-- On screen in the reel (SQL moment 1): the same count, nothing else
SELECT COUNT(*) FROM sbux WHERE us_transactions_pct < 0 AND us_ticket_pct > 0;

-- Q3. When sales grew, how much of the growth came from more orders, and how much from a higher bill?
-- 매출 성장률 대비 주문 건수 변화율
-- 2023년 : 거의 가격 인상으로 인한 매출 성장
-- 2026년 : 고객 주문 횟수 증가로 인한 매출 성장
SELECT fiscal_quarter, 
       us_comp_pct AS sales, 
       us_transactions_pct AS orders, 
       us_ticket_pct AS avg_bill,
       ROUND(100 * us_transactions_pct / us_comp_pct) AS pct_of_growth_from_orders
FROM sbux
WHERE us_comp_pct > 0
ORDER BY quarter_end;

-- Q4. Multiply each year's change together, for the same quarter, back to FY2023: are orders back to where they were?
--     (multiplying year-on-year comps is the analyst's "stacked comps", an approximation, so round it and say "about")
--     Only quarters with all years since FY2023 show up, so FY2026 Q4 appears by itself once its row is added.
-- 매출성장율, 주문 변화율, 객단가 변화율(작년 대비 숫자)
-- 기존 분석까지는 2026년에 가격변동이 줄어 매출이 다시 회복하고 있다로 결론을 냈는데
-- orders(주문 변화율)가 2023년에 비해 2026년도에 더 안좋은 수치
-- 매출 증가, 주문량은 회복 X, 객단가 상승

SELECT 'FY' || MAX(fiscal_year) || ' Q' || quarter AS latest, 'FY2023 Q' || quarter AS compared_with,
       ROUND(100 * (PRODUCT(1 + us_comp_pct / 100) - 1), 1)         AS sales_vs_2023_pct,
       ROUND(100 * (PRODUCT(1 + us_transactions_pct / 100) - 1), 1) AS orders_vs_2023_pct,
       ROUND(100 * (PRODUCT(1 + us_ticket_pct / 100) - 1), 1)       AS avg_bill_vs_2023_pct
FROM sbux
WHERE fiscal_year >= 2024
GROUP BY quarter
HAVING COUNT(*) = (SELECT MAX(fiscal_year) FROM sbux) - 2023
ORDER BY quarter;

-- On screen in the reel (the same maths, one quarter): orders in Apr to Jun 2026 vs Apr to Jun 2023
SELECT ROUND(100 * (PRODUCT(1 + us_transactions_pct / 100) - 1)) AS orders_vs_2023_pct
FROM sbux WHERE quarter = 3 AND fiscal_year >= 2024;
