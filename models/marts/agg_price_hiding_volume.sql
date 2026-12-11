-- queries.sql Q2: 고객 수(주문)는 줄었는데 객단가가 오른 분기 요약
with flagged as (
    select * from {{ ref('fct_price_volume') }}
    where is_price_hiding_volume
)

select
    count(*)            as quarters,
    min(fiscal_quarter) as first_quarter,
    max(fiscal_quarter) as last_quarter,
    min(orders_pct)     as worst_orders_pct
from flagged
