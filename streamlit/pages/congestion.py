"""
congestion.py

[역할]
- 주차장 혼잡도 분석 페이지

[기능]
1. 난이도 등급(A~D) 분포 및 등급별 요금/면수 비교
2. 인기(혼잡한) 주차장 / 여유로운 주차장 분석
"""
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from database.select_data import get_parking_with_score
from utils import apply_common_style

st.set_page_config(page_title="혼잡도", page_icon="🚦", layout="wide")
apply_common_style()

GRADE_COLOR = {
    "A": "#22c55e",  # 여유
    "B": "#3b82f6",  # 보통
    "C": "#f59e0b",  # 혼잡
    "D": "#ef4444",  # 매우혼잡
}
GRADE_LABEL = {
    "A": "여유",
    "B": "보통",
    "C": "혼잡",
    "D": "매우혼잡",
}



st.markdown(
    """
    <div class="map-header">
        <h1>🚦 서울시 주차장 혼잡도 분석</h1>
        <p>난이도 등급, 혼잡한/여유로운 주차장을 한눈에 확인하세요.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data() -> pd.DataFrame:
    """parking + parking_score 조인 데이터를 읽어와 자치구(district) 컬럼을 추가한다.
    (등급별 현황, Top 10 표 등 이 페이지의 모든 통계/차트가 이 데이터를 사용)"""
    df = get_parking_with_score()
    df["district"] = df["pk_address"].str.split().str[0]
    return df


df = load_data()

if df.empty:
    st.info("표시할 주차장 데이터가 없습니다.")
    st.stop()

# =========================================================================
# 📊 전체 현황 (등급 카드)
# =========================================================================
st.subheader("📊 전체 현황")

grade_counts = df["난이도등급"].value_counts() if "난이도등급" in df.columns else pd.Series(dtype=int)

stat_cols = st.columns(4)
for g, col in zip(["A", "B", "C", "D"], stat_cols):
    cnt = int(grade_counts.get(g, 0))
    pct = cnt / len(df) * 100 if len(df) else 0
    col.markdown(
        f"""
        <div class="stat-card">
            <div class="label">{g} · {GRADE_LABEL[g]}</div>
            <div class="value" style="color:{GRADE_COLOR[g]};">{cnt:,}곳</div>
            <div class="sub">전체의 {pct:.1f}%</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.write("")
legend_html = "".join(
    f'<span class="legend-chip" style="background:{GRADE_COLOR[g]}">{g} · {GRADE_LABEL[g]} {int(grade_counts.get(g, 0)):,}곳</span>'
    for g in ["A", "B", "C", "D"]
)
st.markdown(legend_html, unsafe_allow_html=True)

st.divider()

# =========================================================================
# 🚦 등급별 현황 (주차장 수 · 평균 요금 · 평균 면수)
# =========================================================================
st.subheader("🚦 등급별 현황 (주차장 수 · 평균 분당요금 · 평균 면수)")
st.caption("💡 요금은 주차장마다 기본시간(5분/10분 등)이 달라서 단순 비교가 어려워, 분당 요금(원/분)으로 환산해서 비교해요.")

grade_order = ["A", "B", "C", "D"]
grade_series = grade_counts.reindex(grade_order).fillna(0).astype(int)

# ⚠️ basic_fee(기본요금)는 주차장마다 기준 시간(basic_time, 5분/10분 등)이 달라서
# 단순 평균을 내면 요금 비교가 왜곡된다. -> 분당요금(원/분)으로 정규화해서 비교한다.
if "basic_time" in df.columns:
    fee_per_min = df["basic_fee"] / df["basic_time"].replace({0: pd.NA})
else:
    fee_per_min = pd.Series(dtype=float)

df_fee = df.assign(분당요금=fee_per_min)

grade_stats = (
    df_fee.groupby("난이도등급")
    .agg(평균분당요금=("분당요금", "mean"), 평균면수=("parking_space", "mean"))
    .reindex(grade_order)
)
fee_vals = grade_stats["평균분당요금"].fillna(0)
space_vals = grade_stats["평균면수"].fillna(0)

grade_x = [f"{g} · {GRADE_LABEL[g]}" for g in grade_order]

fig_combo = go.Figure()
fig_combo.add_trace(
    go.Scatter(
        x=grade_x,
        y=grade_series.values,
        name="주차장 수(곳)",
        mode="lines+markers+text",
        line=dict(color="#3b82f6", width=3),
        marker=dict(size=10, color="#3b82f6"),
        text=[f"{v:,}곳" for v in grade_series.values],
        textposition="top center",
        textfont=dict(color="#93c5fd", size=12),
        yaxis="y",
        hovertemplate="%{x}<br>주차장 수 %{y:,}곳<extra></extra>",
    )
)
fig_combo.add_trace(
    go.Scatter(
        x=grade_x,
        y=fee_vals.values,
        name="평균 분당요금(원/분)",
        mode="lines+markers+text",
        line=dict(color="#f59e0b", width=3),
        marker=dict(size=10, color="#f59e0b"),
        text=[f"{v:,.0f}원/분" for v in fee_vals.values],
        textposition="top center",
        textfont=dict(color="#fcd34d", size=12),
        yaxis="y2",
        hovertemplate="%{x}<br>평균 분당요금 %{y:,.0f}원/분<extra></extra>",
    )
)
fig_combo.add_trace(
    go.Scatter(
        x=grade_x,
        y=space_vals.values,
        name="평균 면수(면)",
        mode="lines+markers+text",
        line=dict(color="#22c55e", width=3, dash="dot"),
        marker=dict(size=10, color="#22c55e", symbol="diamond"),
        text=[f"{v:,.0f}면" for v in space_vals.values],
        textposition="bottom center",
        textfont=dict(color="#86efac", size=12),
        yaxis="y2",
        hovertemplate="%{x}<br>평균 면수 %{y:,.0f}면<extra></extra>",
    )
)

fig_combo.update_layout(
    height=420,
    margin=dict(l=8, r=8, t=8, b=8),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#e2e8f0", size=13),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(color="#e2e8f0")),
    hoverlabel=dict(bgcolor="#1e293b", font_color="#f1f5f9", bordercolor="#3b82f6"),
    xaxis=dict(gridcolor="#334155", zerolinecolor="#334155", color="#94a3b8", linecolor="#334155"),
    yaxis=dict(
        title="주차장 수(곳)", rangemode="tozero",
        gridcolor="#334155", zerolinecolor="#334155", color="#94a3b8", linecolor="#334155",
    ),
    yaxis2=dict(
        title="분당요금(원/분) / 면수(면)", overlaying="y", side="right", rangemode="tozero",
        gridcolor="#334155", zerolinecolor="#334155", color="#94a3b8", linecolor="#334155", showgrid=False,
    ),
)
st.plotly_chart(fig_combo, use_container_width=True, config={"displayModeBar": False})

st.divider()

# =========================================================================
# 🏆 혼잡한 주차장 / 여유로운 주차장 Top 10
# =========================================================================
st.subheader("🏆 혼잡도 Top 10 / 여유 Top 10")

score_col = "난이도점수"
table_cols = ["pk_name", "district", "난이도등급", score_col, "최근접역명"]
table_cols = [c for c in table_cols if c in df.columns]
rename_map = {
    "pk_name": "주차장명",
    "district": "구",
    "난이도등급": "등급",
    score_col: "점수",
    "최근접역명": "인근역",
}

t1, t2 = st.columns(2)
if score_col in df.columns:
    scored = df.dropna(subset=[score_col])

    with t1:
        st.markdown("**혼잡도가 가장 높은 주차장 Top 10**")
        top_busy = scored.sort_values(score_col, ascending=False).head(10)
        st.dataframe(
            top_busy[table_cols].rename(columns=rename_map),
            use_container_width=True,
            hide_index=True,
        )

    with t2:
        st.markdown("**여유로운 주차장 Top 10**")
        top_free = scored.sort_values(score_col, ascending=True).head(10)
        st.dataframe(
            top_free[table_cols].rename(columns=rename_map),
            use_container_width=True,
            hide_index=True,
        )
else:
    st.info("난이도 점수 데이터가 없습니다.")