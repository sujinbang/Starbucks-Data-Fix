"""
Starbucks 기존점 실적 파이프라인

  fetch_releases  : SEC 8-K 실적발표에서 분기 데이터 수집 (build_data.py → data/starbucks_quarterly_comps.csv)
  sync_csv        : dbt가 읽는 위치(프로젝트 루트)로 CSV 반영
  dbt_build       : staging/marts 모델 생성 + 데이터 테스트 24개 (실패하면 여기서 멈춤)
  report_latest   : 최신 분기 숫자를 로그에 출력 → 대시보드는 starbucks_dbt.duckdb 를 자동으로 다시 읽음

새 분기: build_data.py 의 RELEASES 에 한 줄 추가 → 다음 실행(또는 수동 Trigger) 때 반영
"""
import os
from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

# airflow/dags/ 의 두 단계 위 = 프로젝트 폴더
PROJECT = Path(os.environ.get("STARBUCKS_PROJECT", Path(__file__).resolve().parents[2]))
PY = PROJECT / ".venv" / "bin" / "python"   # dbt·duckdb 가 설치된 프로젝트 venv
DBT = PROJECT / ".venv" / "bin" / "dbt"

common = dict(cwd=str(PROJECT), append_env=True)

with DAG(
    dag_id="starbucks_pipeline",
    description="SEC 실적발표 수집 → dbt build(모델+테스트) → 대시보드 데이터 갱신",
    schedule="0 9 * * 1",                                  # 매주 월요일 09:00 (KST)
    start_date=pendulum.datetime(2026, 12, 1, tz="Asia/Seoul"),
    catchup=False,
    max_active_runs=1,                                     # duckdb 파일 잠금 충돌 방지
    default_args={"retries": 1, "retry_delay": pendulum.duration(minutes=5)},
    tags=["starbucks", "dbt"],
) as dag:

    fetch_releases = BashOperator(
        task_id="fetch_releases",
        bash_command=f'"{PY}" -I build_data.py',
        **common,
    )

    sync_csv = BashOperator(
        task_id="sync_csv",
        bash_command="cp data/starbucks_quarterly_comps.csv starbucks_quarterly_comps.csv && wc -l starbucks_quarterly_comps.csv",
        **common,
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f'"{DBT}" build --project-dir . --profiles-dir .',
        retries=0,                                         # 테스트 실패는 재시도해도 같으므로 바로 실패
        **common,
    )

    report_latest = BashOperator(
        task_id="report_latest",
        bash_command=(
            f'"{PY}" -c "import duckdb; c = duckdb.connect(\'starbucks_dbt.duckdb\', read_only=True); '
            "print(c.sql('select fiscal_quarter, sales_pct, orders_pct, avg_bill_pct, pct_of_growth_from_orders "
            "from fct_price_volume order by quarter_end desc limit 1'))\""
        ),
        **common,
    )

    fetch_releases >> sync_csv >> dbt_build >> report_latest
