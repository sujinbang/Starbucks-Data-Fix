-- 원본 CSV를 정리하는 층: 타입 고정, 컬럼명 정리. 분석 로직은 넣지 않습니다.
with source as (
    select * from {{ source('raw', 'starbucks_quarterly_comps') }}
),

renamed as (
    select
        fiscal_quarter,
        cast(fiscal_year as integer)            as fiscal_year,
        cast(quarter as integer)                as quarter,
        cast(quarter_end as date)               as quarter_end,
        cast(release_date as date)              as release_date,

        -- 미국 기존점(13개월 이상 운영) 전년 동기 대비 %
        cast(us_comp_pct as double)             as sales_pct,      -- 기존점 매출 성장률
        cast(us_transactions_pct as double)     as orders_pct,     -- 주문 건수 변화율
        cast(us_ticket_pct as double)           as avg_bill_pct,   -- 객단가 변화율

        cast(na_comp_pct as double)             as na_sales_pct,
        cast(na_transactions_pct as double)     as na_orders_pct,
        cast(na_ticket_pct as double)           as na_avg_bill_pct,
        cast(global_comp_pct as double)         as global_sales_pct,
        cast(global_transactions_pct as double) as global_orders_pct,
        cast(global_ticket_pct as double)       as global_avg_bill_pct,

        source_url
    from source
)

select * from renamed
