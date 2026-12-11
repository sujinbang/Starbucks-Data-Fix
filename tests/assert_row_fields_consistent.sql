-- 불러오기 검증: 행 안의 값끼리 맞는지
--   1) 'FY2024 Q2' 라벨 = fiscal_year, quarter 컬럼
--   2) 실적 발표일은 분기 말일 이후, 90일 이내
--   3) 변화율은 상식적인 범위 (±30%p) 안
select fiscal_quarter, fiscal_year, quarter, quarter_end, release_date
from {{ ref('stg_sbux_comps') }}
where fiscal_quarter <> 'FY' || fiscal_year || ' Q' || quarter
   or release_date <= quarter_end
   or release_date > quarter_end + 90
   or greatest(abs(sales_pct), abs(orders_pct), abs(avg_bill_pct),
               abs(na_sales_pct), abs(na_orders_pct), abs(na_avg_bill_pct)) > 30
