-- queries.sql Q1 + Q3 + Q2의 조건을 합친 분기별 팩트 테이블
-- 매출을 주문 건수(volume)와 객단가(price)로 쪼개고, 성장 중 주문 증가 몫을 계산
with comps as (
    select * from {{ ref('stg_sbux_comps') }}
),

final as (
    select
        fiscal_quarter,
        fiscal_year,
        quarter,
        quarter_end,
        sales_pct,
        orders_pct,
        avg_bill_pct,

        -- Q3: 매출이 늘었을 때, 그 성장 중 주문 증가가 차지한 비율
        case when sales_pct > 0
             then round(100 * orders_pct / sales_pct)
        end as pct_of_growth_from_orders,

        -- Q2: 주문은 줄었는데 객단가가 올라 매출 하락을 가린 분기
        (orders_pct < 0 and avg_bill_pct > 0) as is_price_hiding_volume
    from comps
)

select * from final
order by quarter_end
