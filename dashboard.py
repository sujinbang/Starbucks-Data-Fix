# Starbucks 기존점 실적 대시보드 (참고이미지.png 레이아웃 참고)
#   왼쪽: 최근 분기 KPI 4개 / 가운데: FY2023 대비 누적 변화 / 오른쪽: 분기별 막대 3개
# 데이터: dbt가 만든 starbucks_dbt.duckdb (먼저 `.venv/bin/dbt build`)
# 실행:   .venv/bin/streamlit run dashboard.py
import base64
import os

import duckdb
import plotly.graph_objects as go
import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "starbucks_dbt.duckdb")
LOGO = os.path.join(HERE, "스벅마크_white.png")   # 스벅마크.png 의 흰 부분만 남긴 투명 PNG

# ── 색 (짙은 초록 배경 위에서 validate_palette.js로 대비·색각 구분 확인) ──────────
SURFACE = "#1e3932"     # 페이지/차트 배경
CARD = "#244a40"        # 카드 배경
INK = "#eef5f1"         # 본문 글자
INK_2 = "#a9c2b6"       # 보조 글자 (축, 설명)
GRID = "#2f5249"        # 눈금선
BASELINE = "#56776d"    # 0 기준선
CONTEXT = "#4f8f70"     # 일반 막대 (차분하게)
HIGHLIGHT = "#46d68e"   # 최신 분기 / 증가 (참고 이미지의 민트 강조)
NEGATIVE = "#e8735a"    # 감소 (FY2023 대비 패널)
FONT = 'system-ui, -apple-system, "Apple SD Gothic Neo", "Segoe UI", sans-serif'

st.set_page_config(page_title="Starbucks 기존점 실적 대시보드", layout="wide")

st.markdown(f"""
<style>
  .block-container {{ padding-top: 2rem; padding-bottom: 1rem; max-width: 1400px; }}
  header[data-testid="stHeader"] {{ background: transparent; }}
  .title {{ font-size: 1.45rem; font-weight: 700; color: {INK}; margin: 0; }}
  .title b {{ color: {HIGHLIGHT}; }}
  .subtitle {{ color: {INK_2}; font-size: .9rem; margin-top: .15rem; }}
  .updated {{ text-align: right; color: {INK_2}; font-size: .85rem; font-weight: 600; padding-top: .4rem; }}
  .kpi {{ display: flex; align-items: center; gap: 1rem; padding: .9rem 0 1.1rem 0; }}
  .kpi-label {{ color: {INK_2}; font-size: .85rem; }}
  .kpi-value {{ color: {INK}; font-size: 1.7rem; font-weight: 700; line-height: 1.2; }}
  .kpi-delta {{ color: {INK_2}; font-size: .78rem; white-space: nowrap; }}
  .panel {{ border: 1px solid rgba(255,255,255,.12); border-radius: 6px; padding: 1rem 1.1rem; }}
  .panel-title {{ color: {INK}; font-size: .95rem; font-weight: 600; margin-bottom: .1rem; }}
  .panel-sub {{ color: {INK_2}; font-size: .8rem; }}
  .note {{ color: {INK}; font-size: .88rem; line-height: 1.55; margin-top: .4rem; }}
  .note b {{ color: {INK}; }}
  .chart-title {{ color: {INK}; font-size: .9rem; font-weight: 600; margin: 0 0 -.4rem 0; }}
</style>
""", unsafe_allow_html=True)


# ── 데이터 ────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=60)
def load():
    # read_only로 열고 바로 닫아서 dbt build와 잠금 충돌이 나지 않게 함
    with duckdb.connect(DB, read_only=True) as con:
        fct = con.sql("select * from fct_price_volume order by quarter_end").df()
        hiding = con.sql("select * from agg_price_hiding_volume").df()
        vs23 = con.sql("select * from agg_vs_fy2023").df()
        released = con.sql("select max(release_date) from stg_sbux_comps").fetchone()[0]
    return fct, hiding, vs23, released


if not os.path.exists(DB):
    st.error("starbucks_dbt.duckdb 가 없습니다. 먼저 `.venv/bin/dbt build` 를 실행하세요.")
    st.stop()

fct, hiding, vs23, released = load()
latest, prev = fct.iloc[-1], fct.iloc[-2]
fct["label"] = [f"FY{str(y)[2:]}<br>Q{q}" for y, q in zip(fct.fiscal_year, fct.quarter)]


# ── 부품 ──────────────────────────────────────────────────────────────────────
def ring(share):
    """비율 KPI 옆 링: 0~100%를 채움."""
    r, c = 26, 2 * 3.14159 * 26
    return (f'<svg width="64" height="64" viewBox="0 0 64 64" aria-hidden="true">'
            f'<circle cx="32" cy="32" r="{r}" fill="none" stroke="{GRID}" stroke-width="6"/>'
            f'<circle cx="32" cy="32" r="{r}" fill="none" stroke="{HIGHLIGHT}" stroke-width="6" '
            f'stroke-linecap="round" stroke-dasharray="{c * share:.1f} {c:.1f}" transform="rotate(-90 32 32)"/></svg>')


def spark(values):
    """변화율 KPI 옆 미니 추세선: 최근 8분기, 0% 기준선, 끝점 강조."""
    w, h, pad = 64, 44, 5
    lo, hi = min(min(values), 0), max(max(values), 0)
    sx = lambda i: pad + i * (w - 2 * pad) / (len(values) - 1)
    sy = lambda v: pad + (hi - v) * (h - 2 * pad) / ((hi - lo) or 1)
    pts = " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(values))
    ex, ey = sx(len(values) - 1), sy(values[-1])
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" aria-hidden="true">'
            f'<line x1="{pad}" x2="{w - pad}" y1="{sy(0):.1f}" y2="{sy(0):.1f}" stroke="{BASELINE}" stroke-width="1"/>'
            f'<polyline points="{pts}" fill="none" stroke="{CONTEXT}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="4" fill="{HIGHLIGHT}" stroke="{SURFACE}" stroke-width="2"/></svg>')


def kpi(label, value, delta, figure):
    st.markdown(f"""
    <div class="kpi"><div style="width:64px;flex:none">{figure}</div>
      <div><div class="kpi-label">{label}</div>
           <div class="kpi-value">{value}</div>
           <div class="kpi-delta">{delta}</div></div>
    </div>""", unsafe_allow_html=True)


def delta_text(col):
    d = latest[col] - prev[col]
    arrow = "▲" if d > 0 else "▼" if d < 0 else "–"
    return f"전 분기({prev[col]:+.1f}%) 대비 {arrow}{abs(d):.1f}%p"


def base_layout(fig, height):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=24, b=8),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=INK_2, size=11), showlegend=False,
        hoverlabel=dict(bgcolor=CARD, bordercolor=BASELINE, font=dict(color=INK, family=FONT)),
    )
    return fig


# 세 막대 차트가 같은 y축 범위를 쓰도록 (서로 크기 비교가 되게)
cols3 = ["sales_pct", "orders_pct", "avg_bill_pct"]
y_lo = min(fct[c].min() for c in cols3) - 3
y_hi = max(fct[c].max() for c in cols3) + 3


def quarter_bars(col, name):
    n = len(fct)
    vals = fct[col]
    # 숫자 라벨은 최신·최고·최저 분기에만 (나머지는 마우스를 올리면 보임)
    keep = {n - 1, int(vals.idxmax()), int(vals.idxmin())}
    text = [f"{v:+.1f}" if i in keep else "" for i, v in enumerate(vals)]
    fig = go.Figure(go.Bar(
        x=fct.label, y=vals, text=text, textposition="outside", cliponaxis=False, constraintext="none",
        textfont=dict(color=INK, size=12),
        marker=dict(color=[HIGHLIGHT if i == n - 1 else CONTEXT for i in range(n)], cornerradius=4),
        customdata=fct.fiscal_quarter,
        hovertemplate="<b>%{customdata}</b><br>" + name + " %{y:+.1f}%<extra></extra>",
    ))
    fig.update_yaxes(range=[y_lo, y_hi], ticksuffix="%", gridcolor=GRID, gridwidth=1,
                     zeroline=True, zerolinecolor=BASELINE, zerolinewidth=1, dtick=5)
    fig.update_xaxes(tickfont=dict(size=10), showgrid=False)
    fig.update_layout(bargap=0.45)
    return base_layout(fig, 215)


def vs_2023_bars(row):
    names = ["매출", "주문 건수", "객단가"]
    vals = [row.sales_vs_2023_pct, row.orders_vs_2023_pct, row.avg_bill_vs_2023_pct]
    lim = max(abs(v) for v in vals) * 1.45
    fig = go.Figure(go.Bar(
        y=names, x=vals, orientation="h", width=0.42,
        marker=dict(color=[HIGHLIGHT if v >= 0 else NEGATIVE for v in vals], cornerradius=4),
        text=[f"{v:+.1f}%" for v in vals], textposition="outside", cliponaxis=False,
        textfont=dict(color=INK, size=13),
        hovertemplate="%{y}: FY2023 대비 %{x:+.1f}%<extra></extra>",
    ))
    fig.update_xaxes(range=[-lim, lim], ticksuffix="%", gridcolor=GRID, zeroline=True,
                     zerolinecolor=BASELINE, zerolinewidth=1)
    fig.update_yaxes(autorange="reversed", tickfont=dict(color=INK, size=13))
    return base_layout(fig, 250)


CFG = {"displayModeBar": False}

# ── 헤더 ──────────────────────────────────────────────────────────────────────
h1, h2 = st.columns([3, 2])
h1.markdown('<p class="title">Starbucks <b>기존점 실적</b></p>'
            '<div class="subtitle">가격 vs 주문량 · 미국 직영 기존점, 전년 같은 분기 대비 %</div>',
            unsafe_allow_html=True)
h2.markdown(f'<div class="updated">최신 분기 {latest.fiscal_quarter} · 실적 발표 {released:%Y-%m-%d}</div>',
            unsafe_allow_html=True)
st.write("")

left, mid, right = st.columns([1.05, 1.6, 2.35], gap="large")

# ── 왼쪽: KPI ─────────────────────────────────────────────────────────────────
with left:
    last8 = fct.tail(8)
    kpi(f"매출 성장률 · {latest.fiscal_quarter}", f"{latest.sales_pct:+.1f}%", delta_text("sales_pct"), spark(list(last8.sales_pct)))
    kpi("주문 건수 변화율", f"{latest.orders_pct:+.1f}%", delta_text("orders_pct"), spark(list(last8.orders_pct)))
    kpi("객단가 변화율", f"{latest.avg_bill_pct:+.1f}%", delta_text("avg_bill_pct"), spark(list(last8.avg_bill_pct)))
    share = latest.pct_of_growth_from_orders
    kpi("성장 중 주문 증가 몫", f"{share:.0f}%", f"나머지 {100 - share:.0f}%는 객단가", ring(share / 100))

# ── 가운데: FY2023 대비 ───────────────────────────────────────────────────────
with mid:
    st.markdown('<div class="panel-title">FY2023 같은 분기 대비 누적 변화</div>'
                '<div class="panel-sub">전년비를 곱해 쌓은 근사치 (stacked comps)</div>',
                unsafe_allow_html=True)
    options = list(vs23.latest)
    pick = st.radio("분기", options, index=len(options) - 1, horizontal=True, label_visibility="collapsed")
    row = vs23[vs23.latest == pick].iloc[0]
    st.plotly_chart(vs_2023_bars(row), use_container_width=True, config=CFG)
    st.markdown(f"""
    <div class="note">
      {row.compared_with} → {row.latest}: 매출은 <b>{row.sales_vs_2023_pct:+.1f}%</b>지만
      주문 건수는 <b>{row.orders_vs_2023_pct:+.1f}%</b>. 늘어난 매출은
      객단가 <b>{row.avg_bill_vs_2023_pct:+.1f}%</b>에서 나왔습니다.
    </div>
    <div class="note" style="color:{INK_2}">
      주문은 줄고 객단가는 오른 분기: <b style="color:{INK}">{int(hiding.quarters[0])}개</b>
      ({hiding.first_quarter[0]} ~ {hiding.last_quarter[0]}, 최악 주문 {hiding.worst_orders_pct[0]:+.0f}%)
    </div>""", unsafe_allow_html=True)
    if os.path.exists(LOGO):
        b64 = base64.b64encode(open(LOGO, "rb").read()).decode()
        st.markdown(f'<div style="text-align:center;margin-top:1.6rem">'
                    f'<img src="data:image/png;base64,{b64}" alt="Starbucks 로고" '
                    f'style="width:170px;opacity:.95"></div>',
                    unsafe_allow_html=True)

# ── 오른쪽: 분기별 막대 ───────────────────────────────────────────────────────
with right:
    for col, name, title in [("sales_pct", "매출", "매출 성장률 by 분기"),
                             ("orders_pct", "주문 건수", "주문 건수 변화율 by 분기"),
                             ("avg_bill_pct", "객단가", "객단가 변화율 by 분기")]:
        st.markdown(f'<p class="chart-title">{title}</p>', unsafe_allow_html=True)
        st.plotly_chart(quarter_bars(col, name), use_container_width=True, config=CFG)

# ── 표 보기 (색 없이도 모든 값 확인 가능) ────────────────────────────────────
with st.expander("데이터 표 보기"):
    st.dataframe(
        fct[["fiscal_quarter", "quarter_end", "sales_pct", "orders_pct", "avg_bill_pct",
             "pct_of_growth_from_orders", "is_price_hiding_volume"]].rename(columns={
            "fiscal_quarter": "분기", "quarter_end": "분기 말일", "sales_pct": "매출 %",
            "orders_pct": "주문 건수 %", "avg_bill_pct": "객단가 %",
            "pct_of_growth_from_orders": "성장 중 주문 몫 %", "is_price_hiding_volume": "주문↓ 객단가↑"}),
        hide_index=True, use_container_width=True)
st.caption("출처: Starbucks 분기 실적발표 (SEC 8-K Exhibit 99.1) → build_data.py → dbt (starbucks_dbt.duckdb)")
