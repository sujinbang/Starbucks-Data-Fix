-- queries.sql Q4: FY2023 같은 분기 대비 누적 변화 (전년비를 곱해 쌓는 "stacked comps", 근사치)
-- FY2024 이후 모든 연도가 있는 분기만 나옵니다. FY2026 Q4가 추가되면 자동으로 포함됩니다.
with comps as (
    select * from {{ ref('stg_sbux_comps') }}
    where fiscal_year >= 2024
),

latest_year as (
    select max(fiscal_year) as max_year from {{ ref('stg_sbux_comps') }}
),

stacked as (
    select
        quarter,
        max(fiscal_year)                     as latest_year,
        count(*)                             as years_stacked,
        product(1 + sales_pct    / 100) - 1  as sales_growth,
        product(1 + orders_pct   / 100) - 1  as orders_growth,
        product(1 + avg_bill_pct / 100) - 1  as avg_bill_growth
    from comps
    group by quarter
)

select
    'FY' || s.latest_year || ' Q' || s.quarter  as latest,
    'FY2023 Q' || s.quarter                     as compared_with,
    round(100 * s.sales_growth, 1)              as sales_vs_2023_pct,
    round(100 * s.orders_growth, 1)             as orders_vs_2023_pct,
    round(100 * s.avg_bill_growth, 1)           as avg_bill_vs_2023_pct
from stacked s
cross join latest_year l
where s.years_stacked = l.max_year - 2023
order by s.quarter
