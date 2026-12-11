-- 데이터 품질 테스트: 매출 성장률 ≈ 주문 변화율 + 객단가 변화율
-- 원자료가 정수 반올림이라 1%p까지는 허용. 이 쿼리가 행을 반환하면 테스트 실패.
select
    fiscal_quarter,
    sales_pct,
    orders_pct,
    avg_bill_pct,
    sales_pct - orders_pct - avg_bill_pct as diff
from {{ ref('stg_sbux_comps') }}
where abs(sales_pct - orders_pct - avg_bill_pct) > 1
