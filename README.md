<div align="center">

# ☕ Starbucks Data Fix

### 매출이 올랐다. 그런데 손님도 늘었을까?

스타벅스 분기 실적발표(SEC 8-K)를 직접 수집해 **매출 = 주문 건수 × 객단가** 로 쪼개 보는<br>
데이터 정제 · 모델링 · 시각화 · 자동화 end-to-end 프로젝트

<br>

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-1.4-FFF000?logo=duckdb&logoColor=black)
![dbt](https://img.shields.io/badge/dbt-1.10-FF694B?logo=dbt&logoColor=white)
![Airflow](https://img.shields.io/badge/Airflow-3.4-017CEE?logo=apacheairflow&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.50-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-7.1-3F4F75?logo=plotly&logoColor=white)
![Tests](https://img.shields.io/badge/dbt%20tests-24%20passing-46d68e)

<br>

<img src="docs/dashboard.png" alt="Starbucks 기존점 실적 대시보드" width="900">

</div>

---

## 💡 한 줄 결론

> **FY2026 매출은 FY2023보다 늘었지만, 주문 건수는 오히려 6% 줄었다.**<br>
> 늘어난 매출은 손님이 아니라 **가격(객단가 +9.9%)** 에서 나왔다.

"매출 성장률 +7.9%"라는 헤드라인만 보면 회복세처럼 보입니다.
하지만 매출을 **주문 건수(volume)** 와 **객단가(price)** 로 분해하고 3년을 누적해 보면 다른 그림이 나옵니다.

| 질문 | 답 | 근거 모델 |
|---|---|---|
| 최근 분기 매출은 어디서 늘었나? | FY2026 Q3 매출 **+7.9%** 중 **53%** 는 주문 증가, 나머지는 객단가 | `fct_price_volume` |
| 손님이 줄었는데 가격이 매출을 가린 적이 있나? | **7개 분기 연속** (FY2024 Q2 ~ FY2025 Q4), 최악은 주문 **−10%** | `agg_price_hiding_volume` |
| 2023년 수준으로 돌아왔나? | FY2023 Q3 대비 매출 **+3.6%**, 주문 **−6.0%**, 객단가 **+9.9%** → **주문은 아직 회복 못 함** | `agg_vs_fy2023` |

<details>
<summary><b>📈 분기별로 보면</b></summary>

| 구간 | 매출 | 주문 | 객단가 | 해석 |
|---|---|---|---|---|
| FY2023 | +7 ~ +12% | +1 ~ +6% | +6 ~ +9% | 성장의 대부분이 **가격 인상** |
| FY2024 Q2 ~ FY2025 Q4 | −6 ~ 0% | **−10 ~ −1%** | +1 ~ +4% | 손님 이탈을 **가격이 가림** |
| FY2026 | +4 ~ +7.9% | +3 ~ +4.3% | +1 ~ +3.6% | 이제야 **주문 증가가 성장을 주도** |

</details>

> 모든 수치는 **미국 직영 기존점(13개월 이상 운영)** 의 **전년 같은 분기 대비 %** 입니다.

---

## 🏗️ 아키텍처

```mermaid
flowchart LR
    SEC[("🏛️ SEC EDGAR<br/>8-K Exhibit 99.1")]
    subgraph AF["⏰ Airflow · starbucks_pipeline (매주 월 09:00 KST)"]
        direction LR
        A["fetch_releases<br/>build_data.py"] --> B["sync_csv"] --> C["dbt_build<br/>모델 + 테스트 24개"] --> D["report_latest"]
    end
    SEC --> A
    C --> DB[("🦆 starbucks_dbt.duckdb")]
    DB --> DASH["📊 Streamlit 대시보드<br/>dashboard.py"]
```

### dbt 모델 계층

```mermaid
flowchart LR
    S[["source<br/>raw.starbucks_quarterly_comps<br/>CSV 직접 읽기"]] --> STG["stg_sbux_comps<br/>view · 타입/컬럼명 정리"]
    STG --> F["fct_price_volume<br/>table · 매출 분해"]
    F --> H["agg_price_hiding_volume<br/>table · 가격이 가린 분기"]
    STG --> V["agg_vs_fy2023<br/>table · 3년 누적 비교"]
```

모든 모델은 **CTE(`WITH` 절)** 스타일로 작성해 단계별로 읽히도록 했습니다.

---

## ✅ 데이터 품질 — "잘 불러왔다"를 증명하기

`dbt build` 한 번에 **모델 4개 + 테스트 24개** 가 함께 돕니다. 하나라도 실패하면 Airflow 파이프라인이 멈추고 대시보드에는 반영되지 않습니다.

| 테스트 | 잡아내는 문제 |
|---|---|
| `assert_sales_equals_orders_plus_bill` | 매출 ≈ 주문 + 객단가 (±1%p 반올림 허용) — **파싱 오류 탐지** |
| `assert_quarters_consecutive` | 분기 간격 84~98일 — **누락된 분기** |
| `assert_row_fields_consistent` | 라벨↔연도·분기 일치, 발표일이 분기 말 이후 90일 이내, 변화율 ±30%p 이내 |
| `assert_row_count_matches_source` | 원본 행 수 = staging 행 수 — **변환 중 유실/중복** |
| `unique` · `not_null` · `accepted_values` | 키 중복, 빈 값, 분기 값(1~4) |

**검증 방법도 검증했습니다.**

- dbt 결과를 Python `csv` 모듈로 따로 읽은 원본과 **225칸 전부 대조 → 불일치 0**
- CSV를 일부러 망가뜨려(행 삭제, 값 −4 → 40) 테스트가 **실제로 실패하는지** 확인

> ⚠️ 알려진 빈 값 1건: FY2025 Q4 `global_ticket_pct`. 실적발표 문구에 글로벌 객단가가 언급되지 않은 분기로, 실패 대신 **WARN** 으로 표시됩니다. 분석은 미국 수치만 사용해 영향이 없습니다.

---

## 🚀 빠른 시작

```bash
# 1) 분석 · 대시보드 환경
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

# 2) 모델 생성 + 테스트
.venv/bin/dbt build                  # → starbucks_dbt.duckdb

# 3) 대시보드
.venv/bin/streamlit run dashboard.py # → http://localhost:8501
```

<details>
<summary><b>⏰ Airflow로 자동화하기</b></summary>

Airflow는 의존성이 많아 **별도 가상환경**에 설치합니다 (Python 3.10 ~ 3.13).

```bash
python3.13 -m venv .venv-airflow
AF=3.4.0
.venv-airflow/bin/python -m pip install "apache-airflow==$AF" \
  --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-$AF/constraints-3.13.txt"

airflow/start.sh db migrate      # 최초 1회
airflow/start.sh                 # 웹 UI http://localhost:8080
```

- 로그인: `admin` / 비밀번호는 `airflow/simple_auth_manager_passwords.json.generated`
- DAG는 **일시정지 상태로 시작**합니다. UI에서 토글을 켜면 매주 월요일 09:00(KST)에 실행
- 터미널에서 한 번 돌려보기: `airflow/start.sh dags test starbucks_pipeline`

</details>

<details>
<summary><b>🔍 dbt 문서 · 리니지 보기</b></summary>

```bash
.venv/bin/dbt docs generate && .venv/bin/dbt docs serve
```

</details>

### 🗓️ 새 분기가 나오면

1. SEC EDGAR에서 새 8-K의 Exhibit 99.1 URL을 찾습니다.
2. `build_data.py` 의 `RELEASES` 에 **한 줄** 추가합니다.
3. 끝. 다음 Airflow 실행 때 **수집 → 테스트 → 대시보드** 까지 자동으로 반영됩니다.

> SEC는 자동 요청에 실제 이름과 이메일이 담긴 User-Agent를 요구합니다. `build_data.py` 의 `UA` 값을 본인 정보로 바꿔 주세요.

---

## 📁 프로젝트 구조

```
Starbucks Data Fix/
├── build_data.py                  # SEC 8-K 실적발표 → 분기별 CSV (표준 라이브러리만 사용)
├── starbucks_quarterly_comps.csv  # 정제된 원천 데이터 (분기당 1행, 15개 컬럼)
├── queries.sql                    # 최초 분석 SQL 4개 (dbt 모델의 원형)
│
├── dbt_project.yml · profiles.yml # dbt 설정 (DuckDB 어댑터)
├── models/
│   ├── sources.yml                # CSV를 source로 등록
│   ├── staging/                   # stg_sbux_comps
│   └── marts/                     # fct_price_volume · agg_price_hiding_volume · agg_vs_fy2023
├── tests/                         # 데이터 품질 singular tests 4개
│
├── airflow/
│   ├── dags/starbucks_pipeline.py # 수집 → 동기화 → dbt build → 리포트
│   └── start.sh                   # AIRFLOW_HOME 등 환경 설정 후 실행
│
├── dashboard.py                   # Streamlit + Plotly 대시보드
├── .streamlit/config.toml         # 다크 그린 테마
└── docs/dashboard.png             # README 스크린샷
```

---

## 📊 대시보드 구성

| 영역 | 내용 |
|---|---|
| **KPI (왼쪽)** | 최신 분기 매출 · 주문 · 객단가 + 최근 8분기 추세선, 성장 중 주문 증가 몫(링) |
| **FY2023 대비 (가운데)** | 분기 선택 → 3년 누적 매출/주문/객단가 (증가는 민트, 감소는 코랄) |
| **분기별 추이 (오른쪽)** | 매출 · 주문 · 객단가 막대 3개, **같은 y축** 으로 크기를 바로 비교, 최신 분기 강조 |
| **데이터 표** | 모든 수치를 표로 확인 (색에 의존하지 않는 보기) |

- 차트 색은 다크 그린 배경 위에서 **대비와 색각이상 구분을 스크립트로 검증**해 골랐습니다.
- DB를 `read_only`로 열고 바로 닫기 때문에, 대시보드를 켜 둔 채 `dbt build` 를 돌려도 잠금 충돌이 없습니다.

---

## 📚 데이터 출처와 한계

- **출처:** Starbucks Corporation (CIK 829224), SEC Form 8-K Exhibit 99.1 분기 실적발표. FY2023 Q1 ~ FY2026 Q3, 15개 분기
- **지표 정의:** 기존점 매출(Comparable Store Sales) ≈ 주문 건수 변화(Transactions) + 객단가 변화(Ticket)
- **누적 비교는 근사치:** FY2023 대비 수치는 매년 전년비를 곱해 쌓은 값(stacked comps)입니다. 원자료가 정수 % 로 반올림돼 있어 "약 −6%"로 읽는 것이 정확합니다.
- 이 저장소는 학습·분석 목적이며, Starbucks와 무관한 개인 프로젝트입니다.

---

<div align="center">
<sub>Built with DuckDB · dbt · Airflow · Streamlit</sub>
</div>
