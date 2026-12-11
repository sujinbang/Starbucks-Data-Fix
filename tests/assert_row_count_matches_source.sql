-- 불러오기 검증: 원본 CSV 행 수 = staging 행 수 (행이 빠지거나 중복되지 않았는지)
with src as (select count(*) as n from {{ source('raw', 'starbucks_quarterly_comps') }}),
     stg as (select count(*) as n from {{ ref('stg_sbux_comps') }})
select src.n as source_rows, stg.n as staging_rows
from src, stg
where src.n <> stg.n
