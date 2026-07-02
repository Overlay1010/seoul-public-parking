"""
congestion.py

[역할]
- 주차장 혼잡도 분석 페이지

[기능]
1. 혼잡도 점수 시각화 (평일/주말 시간대별 히트맵)
2. 난이도 등급(A~D) 분포 및 등급별 요금/면수 비교
3. 인기(혼잡한) 주차장 / 여유로운 주차장 분석
"""
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import seaborn as sns

from database.select_data_test import get_parking_with_score
from utils import apply_common_style, dark_figure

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
        <h1>🚦 주차장 혼잡도 분석</h1>
        <p>시간대별 혼잡도, 난이도 등급, 혼잡한/여유로운 주차장을 한눈에 확인하세요.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data() -> pd.DataFrame:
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
# 🚦 난이도 등급 분포
# =========================================================================
st.subheader("🚦 난이도 등급 분포")
st.bar_chart(grade_counts.reindex(["A", "B", "C", "D"]).fillna(0))

st.divider()

# =========================================================================
# 🕒 시간대별 평균 혼잡도 (평일 vs 주말 히트맵)
# =========================================================================
st.subheader("🕒 시간대별 평균 혼잡도")

TIME_SLOTS = ["dawn", "morning", "forenoon", "afternoon", "evening", "night"]
TIME_LABELS = ["새벽", "아침", "오전", "오후", "저녁", "밤"]

wd_cols = [f"wd_{t}" for t in TIME_SLOTS]
we_cols = [f"we_{t}" for t in TIME_SLOTS]

if all(c in df.columns for c in wd_cols + we_cols):
    heat_data = pd.DataFrame(
        {
            "평일": [df[c].mean() for c in wd_cols],
            "주말": [df[c].mean() for c in we_cols],
        },
        index=TIME_LABELS,
    ).T

    fig, ax = dark_figure((9, 3))
    sns.heatmap(
        heat_data,
        annot=True,
        fmt=".1f",
        cmap="YlOrRd",
        ax=ax,
        cbar_kws={"label": "평균 혼잡도"},
        linewidths=0.6,
        linecolor="#0f172a",
    )
    ax.tick_params(colors="#e5e7eb")
    ax.set_xlabel("")
    ax.set_ylabel("")
    st.pyplot(fig)
    st.caption("색이 진할수록 해당 시간대의 평균 혼잡도가 높다는 뜻이에요.")
else:
    st.info("시간대별 혼잡도 데이터가 없습니다.")

st.divider()

# =========================================================================
# 📈 등급별 평균 요금 · 면수
# =========================================================================
st.subheader("📈 등급별 평균 요금 · 면수")

grade_stats = (
    df.groupby("난이도등급")
    .agg(평균요금=("basic_fee", "mean"), 평균면수=("parking_space", "mean"))
    .reindex(["A", "B", "C", "D"])
)

gc1, gc2 = st.columns(2)
with gc1:
    st.markdown("**등급별 평균 기본요금(원)**")
    st.bar_chart(grade_stats["평균요금"])
with gc2:
    st.markdown("**등급별 평균 주차면수**")
    st.bar_chart(grade_stats["평균면수"])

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
