-- 불러오기 검증: 분기가 빠짐없이 이어지는지 (분기 말일 간격 약 13주 = 84~98일)
with ordered as (
    select
        fiscal_quarter,
        quarter_end,
        quarter_end - lag(quarter_end) over (order by quarter_end) as days_since_prev
    from {{ ref('stg_sbux_comps') }}
)
select *
from ordered
where days_since_prev not between 84 and 98
