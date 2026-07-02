"""
analysis.py

[역할]
- 주차장 데이터 통계 분석

[기능]
1. 구별 주차장 분포
2. 리뷰 기반 분석 (카카오 리뷰 vs 우리 서비스 사용자 리뷰 비교, 평점 랭킹)
"""
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd

from database.select_data_test import get_parking_with_score, get_parking_with_all_reviews
from utils import apply_common_style

st.set_page_config(page_title="분석", page_icon="📊", layout="wide")
apply_common_style()

st.markdown(
    """
    <div class="map-header">
        <h1>📊 주차장 데이터 분석</h1>
        <p>지역별 분포 · 리뷰 데이터를 기준으로 서울시 공영주차장을 분석합니다.</p>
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

stat_cols = st.columns(3)
stat_defs = [
    ("전체 주차장 수", f"{total_count:,}곳", None),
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

def search_parking(data: pd.DataFrame, query: str) -> pd.DataFrame:
    """
    이름 / 주소 / 최근접역명을 통합해서 검색 (home.py의 search_parking과 동일한 로직)
    - 역명은 '역' 접미사 유무에 상관없이, 양방향(포함관계)으로 매칭
    """
    if not query:
        return data
    query = query.strip()
    query_norm = query[:-1] if query.endswith("역") else query
    mask = pd.Series(False, index=data.index)
    for c in ["pk_name", "pk_address"]:
        if c in data.columns:
            # pandas 3.0+의 nullable "str" dtype에서는 astype(str)이 NaN을 "nan" 문자열로
            # 바꿔주지 않고 그대로 float NaN으로 남겨두는 경우가 있어, fillna를 먼저 해서
            # 문자열임을 보장한다 (안 그러면 아래 'in' 비교에서 TypeError 발생).
            mask |= data[c].fillna("").astype(str).str.contains(query, case=False, na=False)
    if "최근접역명" in data.columns:
        station = data["최근접역명"].fillna("").astype(str)
        station_norm = station.str.replace("역", "", regex=False)
        mask |= station.str.contains(query, case=False, na=False)
        mask |= station_norm.str.contains(query_norm, case=False, na=False)
        mask |= station_norm.apply(lambda s: s != "" and s in query_norm)
    return data[mask]


search_query = st.session_state.get("search_query", None)
focus_pk_code = st.session_state.get("analysis_focus_pk_code", None)

if focus_pk_code:
    st.markdown(f"**카카오 평점 - '{search_query}'**")
elif search_query:
    st.markdown(f"**카카오 평점 - '{search_query}' 검색 결과**")
else:
    st.markdown("**카카오 평점 - 전체 주차장**")
    st.caption("홈 화면에서 주차장을 검색하면 그 결과가 여기에 표시됩니다.")

if {"카카오별점", "카카오리뷰수"}.issubset(review_df.columns):
    if focus_pk_code:
        # 홈에서 특정 주차장 하나를 선택하고 넘어온 경우: 이름 검색이 아니라
        # 주차장코드로 정확히 하나만 매칭한다 (이름 검색은 같은 역 근처의
        # 다른 주차장까지 함께 걸릴 수 있어서 여기서는 쓰지 않는다).
        top10 = review_df[review_df["pk_code"] == focus_pk_code].reset_index(drop=True)
    else:
        top10 = (
            search_parking(review_df, search_query)
            .sort_values("카카오별점", ascending=False, na_position="last")
            .reset_index(drop=True)
        )

    if len(top10):
        if "selected_kakao_pk_code" not in st.session_state:
            st.session_state.selected_kakao_pk_code = None

        # 검색어/선택한 주차장이 바뀌면 페이지를 1페이지로 초기화
        current_sig = (search_query, focus_pk_code)
        if st.session_state.get("kakao_table_page_sig") != current_sig:
            st.session_state.kakao_table_page = 1
            st.session_state.kakao_table_page_sig = current_sig
        if "kakao_table_page" not in st.session_state:
            st.session_state.kakao_table_page = 1

        TOP10_COL_WIDTHS = [1, 3, 2, 1, 1]
        TOP10_HEADERS = ["", "주차장명", "구", "평점", "리뷰수"]

        def render_top10_header():
            header_cols = st.columns(TOP10_COL_WIDTHS)
            for hc, h in zip(header_cols, TOP10_HEADERS):
                if h:
                    hc.markdown(f'<div class="table-header-box">{h}</div>', unsafe_allow_html=True)
                else:
                    hc.markdown("&nbsp;", unsafe_allow_html=True)

        def render_top10_row(row, key_suffix):
            row_cols = st.columns(TOP10_COL_WIDTHS)
            is_selected = st.session_state.selected_kakao_pk_code == row["pk_code"]
            btn_label = "✅" if is_selected else "선택"
            if row_cols[0].button(btn_label, key=f"kakao_top10_select_{row['pk_code']}_{key_suffix}", use_container_width=True):
                st.session_state.selected_kakao_pk_code = None if is_selected else row["pk_code"]
                st.rerun()

            row_cols[1].write(row.get("pk_name", "-"))
            row_cols[2].write(row.get("district", "-"))
            row_cols[3].write(row.get("카카오별점", "-"))
            리뷰수_val = row.get("카카오리뷰수")
            row_cols[4].write(int(리뷰수_val) if pd.notna(리뷰수_val) else "-")

        if st.session_state.selected_kakao_pk_code:
            # ---- 선택된 주차장 1건만 표시 (home.py 주차장 정보 표와 동일한 방식) ----
            st.caption("선택된 주차장입니다. 다시 누르면 선택이 해제돼요.")

            sel_match = top10[top10["pk_code"] == st.session_state.selected_kakao_pk_code]
            if sel_match.empty:
                st.warning("선택한 주차장 정보를 찾을 수 없습니다. 선택이 초기화됩니다.")
                st.session_state.selected_kakao_pk_code = None
                st.rerun()
            else:
                render_top10_header()
                render_top10_row(sel_match.iloc[0], key_suffix="selected")
        else:
            # ---- 전체 목록 (10개씩 페이지네이션) ----
            KAKAO_PAGE_SIZE = 10
            total_rows = len(top10)
            total_pages = max(1, (total_rows - 1) // KAKAO_PAGE_SIZE + 1)
            st.session_state.kakao_table_page = min(st.session_state.kakao_table_page, total_pages)

            page = st.session_state.kakao_table_page
            start_idx = (page - 1) * KAKAO_PAGE_SIZE
            end_idx = start_idx + KAKAO_PAGE_SIZE
            page_df = top10.iloc[start_idx:end_idx]

            render_top10_header()

            for idx, row in page_df.iterrows():
                render_top10_row(row, key_suffix=idx)

            if total_pages > 1:
                st.write("")
                pcol1, pcol2, pcol3 = st.columns([1, 2, 1])
                with pcol1:
                    if st.button("◀ 이전", disabled=(page <= 1), use_container_width=True, key="kakao_page_prev"):
                        st.session_state.kakao_table_page -= 1
                        st.rerun()
                with pcol2:
                    st.markdown(
                        f"<div style='text-align:center;'>{page} / {total_pages} 페이지 (전체 {total_rows}곳)</div>",
                        unsafe_allow_html=True,
                    )
                with pcol3:
                    if st.button("다음 ▶", disabled=(page >= total_pages), use_container_width=True, key="kakao_page_next"):
                        st.session_state.kakao_table_page += 1
                        st.rerun()

        # ── 선택된 주차장의 카카오 리뷰 URL + 평점 표시 (기존 그대로 유지) ──
        if st.session_state.selected_kakao_pk_code:
            sel_match = top10[top10["pk_code"] == st.session_state.selected_kakao_pk_code]
            if sel_match.empty:
                st.session_state.selected_kakao_pk_code = None
            else:
                sel = sel_match.iloc[0]
                # NaN은 파이썬에서 '참'으로 취급되기 때문에 `or`로 폴백하면
                # 첫 값이 NaN이어도 그대로 NaN이 선택되는 버그가 생긴다 (pd.isna로 명시적 체크).
                kakao_url = sel.get("카카오리뷰URL")
                if pd.isna(kakao_url) or not str(kakao_url).strip():
                    kakao_url = sel.get("카카오URL")
                kakao_url = str(kakao_url).strip() if pd.notna(kakao_url) else ""

                st.write("")
                st.markdown(
                    f"""
                    <div class="stat-card">
                        <div class="label">{sel.get('pk_name', '-')} · 카카오 리뷰</div>
                        <div class="value">⭐ {sel.get('카카오별점', '-')}점</div>
                        <div class="sub">리뷰 {int(sel['카카오리뷰수']) if pd.notna(sel.get('카카오리뷰수')) else 0}건</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if kakao_url and kakao_url.lower() != "nan":
                    st.link_button("🔗 카카오 리뷰 페이지로 이동", kakao_url, use_container_width=True)
                else:
                    st.caption("등록된 카카오 리뷰 URL이 없습니다.")

        # ── 지도로 보기 / 새로 검색 (home.py 주차장 정보 표와 동일한 버튼) ──
        st.write("")
        btn_col1, btn_col2, btn_col3 = st.columns([2, 1, 1])
        with btn_col2:
            if st.button("🗺️ 지도로 보기", use_container_width=True, key="btn_analysis_map"):
                # 홈페이지와 동일한 방식: search_query에 선택한 주차장명을 넣어두면
                # 지도.py가 이를 읽어서(main_query) 그 주차장만 필터링해서 보여준다.
                sel_code = st.session_state.selected_kakao_pk_code
                sel_row = top10[top10["pk_code"] == sel_code] if sel_code else top10.iloc[0:0]
                st.session_state.search_query = sel_row.iloc[0]["pk_name"] if not sel_row.empty else None
                st.switch_page("pages/지도.py")
        with btn_col3:
            if st.button("🔄 새로 검색", use_container_width=True, key="btn_analysis_reset_search"):
                st.session_state.search_query = None
                st.session_state.analysis_focus_pk_code = None
                st.switch_page("home.py")
    else:
        if focus_pk_code:
            st.info(f"'{search_query}' 주차장 정보를 찾을 수 없습니다.")
        elif search_query:
            st.info(f"'{search_query}'에 해당하는 주차장이 없습니다.")
        else:
            st.info("표시할 주차장이 없습니다.")
else:
    st.info("카카오 리뷰 데이터가 없습니다.")
