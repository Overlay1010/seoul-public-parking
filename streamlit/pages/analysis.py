"""
analysis.py

[역할]
- 주차장 데이터 통계 분석

[기능]
1. 요금 분석
2. 구별 주차장 분포
3. 리뷰 기반 분석 (카카오 리뷰 vs 우리 서비스 사용자 리뷰 비교, 평점 랭킹)
"""
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd

from database.select_data_test import get_parking_with_score, get_parking_with_all_reviews
from utils import apply_common_style, dark_figure

st.set_page_config(page_title="분석", page_icon="📊", layout="wide")
apply_common_style()

st.markdown(
    """
    <div class="map-header">
        <h1>📊 주차장 데이터 분석</h1>
        <p>요금 · 지역별 분포 · 리뷰 데이터를 기준으로 서울시 공영주차장을 분석합니다.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


def _to_bool(series: pd.Series) -> pd.Series:
    """
    0/1, 'Y'/'N', True/False, NaN 등 다양한 표기를 불리언으로 통일.
    pandas 버전에 따라 문자열 컬럼이 object가 아니라 전용 str dtype으로
    올 수도 있어서, dtype으로 분기하지 않고 문자열로 통일해서 비교한다.
    """
    return series.astype(str).str.strip().str.upper().isin(["Y", "1", "1.0", "TRUE"])


@st.cache_data
def load_score_data() -> pd.DataFrame:
    df = get_parking_with_score()
    df["district"] = df["pk_address"].str.split().str[0]
    return df


@st.cache_data
def load_review_data() -> pd.DataFrame:
    df = get_parking_with_all_reviews()
    df["district"] = df["pk_address"].str.split().str[0]
    return df


df = load_score_data()
review_df = load_review_data()

if df.empty:
    st.info("표시할 주차장 데이터가 없습니다.")
    st.stop()

# =========================================================================
# 📊 전체 통계 카드
# =========================================================================
st.subheader("📊 전체 통계")

total_count = len(df)
paid_df = df[df["fee_type"] == "유료"]
avg_fee = paid_df["basic_fee"].mean()

ev_yes = 0
if "전기차충전소여부" in df.columns:
    ev_yes = int(_to_bool(df["전기차충전소여부"]).sum())

station_yes = None
if "역세권여부" in df.columns:
    station_yes = int(_to_bool(df["역세권여부"]).sum())

stat_cols = st.columns(4)
stat_defs = [
    ("전체 주차장 수", f"{total_count:,}곳", None),
    ("유료 주차장 평균요금", f"{avg_fee:,.0f}원" if pd.notna(avg_fee) else "-", "기본요금 기준"),
    ("전기차충전소 보유", f"{ev_yes:,}곳", f"전체의 {ev_yes/total_count*100:.1f}%" if total_count else None),
    (
        "역세권 주차장",
        f"{station_yes:,}곳" if station_yes is not None else "-",
        f"전체의 {station_yes/total_count*100:.1f}%" if station_yes is not None and total_count else None,
    ),
]
for col, (label, value, sub) in zip(stat_cols, stat_defs):
    sub_html = f'<div class="sub">{sub}</div>' if sub else ""
    col.markdown(
        f"""
        <div class="stat-card">
            <div class="label">{label}</div>
            <div class="value">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

st.divider()

# =========================================================================
# 💰 요금 분석
# =========================================================================
st.subheader("💰 요금 분석")

c1, c2 = st.columns(2)

with c1:
    st.markdown("**유·무료 비율**")
    fee_counts = df["fee_type"].value_counts()
    if len(fee_counts):
        fig, ax = dark_figure((4, 4))
        colors = ["#3b82f6", "#f59e0b", "#22c55e", "#ef4444"]
        ax.pie(
            fee_counts.values,
            labels=fee_counts.index,
            autopct="%1.0f%%",
            colors=colors[: len(fee_counts)],
            textprops={"color": "#e5e7eb"},
        )
        st.pyplot(fig)
    else:
        st.info("요금 유형 데이터가 없습니다.")

with c2:
    st.markdown("**요금대별 유료 주차장 수**")
    paid_fee = paid_df["basic_fee"].dropna()
    if len(paid_fee):
        bins = [0, 500, 1000, 1500, 2000, 3000, 5000, paid_fee.max() + 1]
        labels = ["~500", "500~1000", "1000~1500", "1500~2000", "2000~3000", "3000~5000", "5000+"]
        binned = pd.cut(paid_fee, bins=bins, labels=labels, right=False)
        counts = binned.value_counts().reindex(labels).fillna(0)
        st.bar_chart(counts)
    else:
        st.info("유료 주차장 요금 데이터가 없습니다.")

st.markdown("**구별 평균 기본요금 (상위 15개 구)**")
district_fee = (
    paid_df.groupby("district")["basic_fee"].mean().sort_values(ascending=False).head(15)
)
if len(district_fee):
    st.bar_chart(district_fee)
else:
    st.info("구별 요금 데이터가 없습니다.")

st.divider()

# =========================================================================
# 🗺️ 구별 분포
# =========================================================================
st.subheader("🗺️ 구별 분포")

d1, d2 = st.columns(2)
with d1:
    st.markdown("**구별 주차장 수**")
    district_count = df["district"].value_counts().sort_values(ascending=False)
    st.bar_chart(district_count)
with d2:
    st.markdown("**구별 총 주차 면수**")
    district_space = df.groupby("district")["parking_space"].sum().sort_values(ascending=False)
    st.bar_chart(district_space)

if "전기차충전소여부" in df.columns:
    st.markdown("**구별 전기차충전소 보유율 (상위 15개 구, %)**")
    ev_bool = _to_bool(df["전기차충전소여부"])
    ev_rate = (ev_bool.groupby(df["district"]).mean() * 100).sort_values(ascending=False).head(15)
    st.bar_chart(ev_rate)

st.divider()

# =========================================================================
# 💬 리뷰 분석 (카카오 리뷰 vs 우리 서비스 사용자 리뷰)
# =========================================================================
st.subheader("💬 리뷰 분석")

has_kakao = "카카오별점" in review_df.columns and review_df["카카오별점"].notna().any()
has_user = "사용자평균별점" in review_df.columns and review_df["사용자평균별점"].notna().any()

r1, r2 = st.columns(2)
with r1:
    st.markdown("**카카오 평점 분포**")
    if has_kakao:
        rating_bins = pd.cut(
            review_df["카카오별점"].dropna(),
            bins=[0, 1, 2, 3, 4, 5],
            labels=["0~1점", "1~2점", "2~3점", "3~4점", "4~5점"],
        )
        st.bar_chart(rating_bins.value_counts().sort_index())
    else:
        st.info("카카오 평점 데이터가 없습니다.")

with r2:
    st.markdown("**우리 서비스 사용자 리뷰 현황**")
    if "사용자리뷰수" in review_df.columns:
        has_user_review = review_df["사용자리뷰수"].fillna(0) > 0
        st.metric("사용자 리뷰가 등록된 주차장", f"{int(has_user_review.sum()):,}곳")
        st.metric("등록된 사용자 리뷰 총 건수", f"{int(review_df['사용자리뷰수'].fillna(0).sum()):,}건")
    else:
        st.info("사용자 리뷰 데이터가 없습니다.")

st.markdown("**카카오 평점 Top 10** (리뷰 5건 이상)")
if {"카카오별점", "카카오리뷰수"}.issubset(review_df.columns):
    top10 = (
        review_df[review_df["카카오리뷰수"].fillna(0) >= 5]
        .sort_values("카카오별점", ascending=False)
        .head(10)
    )
    if len(top10):
        show = top10[["pk_name", "district", "카카오별점", "카카오리뷰수"]].rename(
            columns={"pk_name": "주차장명", "district": "구", "카카오별점": "평점", "카카오리뷰수": "리뷰수"}
        )
        st.dataframe(show, use_container_width=True, hide_index=True)
    else:
        st.info("리뷰 5건 이상인 주차장이 아직 없습니다.")
else:
    st.info("카카오 리뷰 데이터가 없습니다.")
