"""
home.py

[역할]
- 홈 화면: 첫 진입 시 검색창, 검색 후 통계 + 정보 표시

[구성]
1. 첫 화면: 중앙 검색창 (이름 / 주소 / 최근접역명 통합 검색)
2. 검색 후: 통계 카드 + 데이터 테이블 (컬럼 정렬 지원)
3. 테이블에서 주차장 '이름'을 클릭하면 하단에 해당 주차장 리뷰 작성/조회 섹션 표시
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# =========================
# 📌 라이브러리 import
# =========================
import streamlit as st
import pandas as pd
from st_aggrid import AgGrid, GridOptionsBuilder, GridUpdateMode, DataReturnMode
from streamlit_js_eval import get_geolocation

from database.select_data import get_parking_with_score, get_user_reviews
from database.insert_user_review import insert_user_review
from utils import apply_common_style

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

# =========================
# 📌 세션 상태 초기화
# =========================
if "search_query" not in st.session_state:
    st.session_state.search_query = None
if "analysis_focus_pk_code" not in st.session_state:
    # 분석 페이지로 넘어갈 때, 특정 주차장 하나만 딱 골라서 보여주고 싶을 때 쓰는 값.
    # (이름으로 검색하면 같은 지하철역 근처 다른 주차장까지 같이 걸리기 때문에,
    #  주차장코드로 정확히 하나만 지정해서 넘긴다.)
    st.session_state.analysis_focus_pk_code = None
if "want_geo" not in st.session_state:
    # '내 위치' 버튼을 눌러서 브라우저 위치 권한 요청 중인지 여부
    st.session_state.want_geo = False
if "user_lat" not in st.session_state:
    st.session_state.user_lat = None
if "user_lng" not in st.session_state:
    st.session_state.user_lng = None

# =========================
# 🎨 공통 스타일
# =========================
apply_common_style()

# =========================
# 🎨 AgGrid 커스텀 스타일
# (AgGrid는 iframe 안에서 그려지기 때문에 st.markdown의 CSS가 안 먹는다.
#  반드시 AgGrid(..., custom_css=...)로 iframe 내부에 직접 주입해야 한다.)
# =========================
AGGRID_CUSTOM_CSS = {
    ".ag-root-wrapper": {
        "border-radius": "14px",
        "overflow": "hidden",
        "border": "1px solid #334155",
        "box-shadow": "0 2px 12px rgba(0,0,0,0.25)",
    },
    ".ag-header": {
        "background-color": "#0f172a !important",
        "border-bottom": "2px solid #3b82f6 !important",
    },
    ".ag-header-cell-label": {
        "color": "#94a3b8 !important",
        "font-weight": "700 !important",
        "letter-spacing": "0.02em",
    },
    ".ag-header-cell": {
        "background-color": "#0f172a !important",
    },
    ".ag-row": {
        "background-color": "#1e293b !important",
        "color": "#f1f5f9 !important",
        "cursor": "pointer",
    },
    ".ag-row-odd": {
        "background-color": "#1a2436 !important",
    },
    ".ag-row-hover": {
        "background-color": "rgba(59, 130, 246, 0.15) !important",
    },
    ".ag-row-selected": {
        "background-color": "rgba(59, 130, 246, 0.28) !important",
    },
    ".ag-cell": {
        "color": "#f1f5f9 !important",
        "border-color": "#334155 !important",
    },
    ".ag-paging-panel": {
        "background-color": "#0f172a !important",
        "color": "#94a3b8 !important",
        "border-top": "1px solid #334155 !important",
    },
    ".ag-icon": {
        "color": "#94a3b8 !important",
    },
    ".ag-body-viewport": {
        "background-color": "#1e293b !important",
    },
    ".ag-center-cols-viewport": {
        "background-color": "#1e293b !important",
    },
}

# =========================
# 📌 데이터 로딩 (캐싱 적용)
# =========================
@st.cache_data
def load_data() -> pd.DataFrame:
    """DB에서 parking + parking_score 조인 데이터를 읽어와 화면 표시용으로 다듬는다.
    (컬럼명 latitude/longitude -> lat/lng으로 통일, 좌표 없는 행 제거,
    주소 첫 단어로 자치구(district) 컬럼 추가) @st.cache_data로 캐싱되어
    세션 내에서 반복 호출해도 DB를 다시 조회하지 않는다."""
    df = get_parking_with_score()
    df = df.rename(columns={"latitude": "lat", "longitude": "lng"})
    df = df.dropna(subset=["lat", "lng"])
    df["district"] = df["pk_address"].str.split().str[0]
    return df


df = load_data()


def search_parking(data: pd.DataFrame, query: str) -> pd.DataFrame:
    """
    이름 / 주소 / 최근접역명을 통합해서 검색
    - 역명은 '역' 접미사 유무에 상관없이, 양방향(포함관계)으로 매칭
      예: 검색어 '강남역' ↔ 데이터 '강남'  → 매칭됨
          검색어 '강남'   ↔ 데이터 '강남역' → 매칭됨
    """
    if not query:
        return data

    query = query.strip()
    query_norm = query[:-1] if query.endswith("역") else query  # '강남역' -> '강남'

    mask = pd.Series(False, index=data.index)

    # 이름 / 주소는 기존처럼 단순 포함 검색
    # (pandas 3.0+의 nullable "str" dtype은 astype(str)만으로는 NaN이 "nan" 문자열로
    #  바뀌지 않고 float NaN으로 남는 경우가 있어, fillna로 먼저 문자열을 보장한다.)
    for c in ["pk_name", "pk_address"]:
        if c in data.columns:
            mask |= data[c].fillna("").astype(str).str.contains(query, case=False, na=False)

    # 최근접역명은 '역' 접미사를 떼고 양방향으로 비교 (인접권역 기반 매칭)
    if "최근접역명" in data.columns:
        station = data["최근접역명"].fillna("").astype(str)
        station_norm = station.str.replace("역", "", regex=False)

        mask |= station.str.contains(query, case=False, na=False)
        mask |= station_norm.str.contains(query_norm, case=False, na=False)
        # 데이터 쪽 역명이 검색어보다 짧은 경우(예: 데이터 '강남' vs 검색어 '강남역')도 매칭되도록 반대 방향도 확인
        mask |= station_norm.apply(lambda s: s != "" and s in query_norm)

    return data[mask]


def render_stars(rating):
    """평점(숫자)을 반올림해 채워진 별(⭐)과 빈 별(☆) 5개짜리 문자열로 바꾼다."""
    rating = int(round(rating))
    return "⭐" * rating + "☆" * (5 - rating)


def render_review_section(pk_code, pk_name):
    """선택된 주차장에 대한 리뷰 작성 폼 + 기존 리뷰 목록"""
    st.subheader(f"💬 {pk_name} 리뷰")

    with st.form(key=f"review_form_{pk_code}", clear_on_submit=True):
        col1, col2 = st.columns([1, 3])
        with col1:
            user_name = st.text_input("닉네임", max_chars=20, placeholder="예: 홍길동")
        with col2:
            st.markdown("별점")
            rating_idx = st.feedback("stars", key=f"rating_feedback_{pk_code}")
            rating = (rating_idx + 1) if rating_idx is not None else None

        comment = st.text_area("리뷰 내용", placeholder="주차 편의성, 요금, 접근성 등 자유롭게 남겨주세요.")

        submitted = st.form_submit_button("리뷰 등록")

        if submitted:
            if not user_name.strip():
                st.warning("닉네임을 입력해주세요.")
            elif rating is None:
                st.warning("별을 클릭해서 별점을 선택해주세요.")
            elif not comment.strip():
                st.warning("리뷰 내용을 입력해주세요.")
            else:
                result = insert_user_review(pk_code, user_name.strip(), rating, comment.strip())
                if result["success"]:
                    st.success(result["message"])
                    st.rerun()
                else:
                    st.error(result["message"])

    reviews_df = get_user_reviews(pk_code)

    if reviews_df.empty:
        st.info("아직 등록된 리뷰가 없습니다. 첫 리뷰를 남겨보세요!")
        return

    avg_rating = round(reviews_df["rating"].mean(), 1)
    st.markdown(f"**평균 별점: {render_stars(avg_rating)} ({avg_rating}점 / {len(reviews_df)}개 리뷰)**")

    for _, row in reviews_df.iterrows():
        with st.container(border=True):
            c1, c2 = st.columns([3, 1])
            with c1:
                st.markdown(f"**{row['user_name']}**")
            with c2:
                st.markdown(render_stars(row["rating"]))
            st.write(row["comment"])
            st.caption(str(row["created_at"]))


# =========================================================================
# 🏁 첫 화면: 검색창만 표시
# =========================================================================
if st.session_state.search_query is None:
    st.markdown('<div class="hero-title">어떤 주차장을 찾으세요?</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hero-sub">주차장 이름, 주소, 가까운 지하철역으로 검색해보세요</div>',
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 3, 1])
    with col2:
        # 검색창 오른쪽 위에 작게 '내 위치' 버튼 배치
        loc_spacer, loc_btn_col = st.columns([5, 1.4])
        with loc_btn_col:
            if st.button("📍 내 위치", key="btn_locate_hero"):
                st.session_state.want_geo = True
                st.rerun()

        with st.form("hero_search", clear_on_submit=False):
            query = st.text_input(
                "검색",
                placeholder="예: 마장동, 강남역, 공영주차장 ...",
                label_visibility="collapsed",
            )
            submitted = st.form_submit_button("검색", use_container_width=True)

        st.markdown(
            '<div class="hero-hint">검색어를 비워두고 검색하면 전체 주차장을 볼 수 있어요</div>',
            unsafe_allow_html=True,
        )

        if st.session_state.want_geo:
            loc = get_geolocation()
            if loc and loc.get("coords"):
                st.session_state.user_lat = loc["coords"]["latitude"]
                st.session_state.user_lng = loc["coords"]["longitude"]
                st.session_state.want_geo = False
                st.switch_page("pages/지도.py")
            else:
                st.info("📍 위치 권한 요청 중이에요. 브라우저 팝업에서 '허용'을 눌러주세요.")

    if submitted:
        st.session_state.search_query = query.strip()
        st.session_state.analysis_focus_pk_code = None
        st.rerun()

    st.stop()


# =========================================================================
# 📊 검색 후: 통계 + 정보 화면
# =========================================================================
st.markdown(
    f"""
    <div class="map-header">
        <h1>🚗 서울시 공영주차장 분석 </h1>
        <p>검색어: <b>{st.session_state.search_query or "전체"}</b> </p>
    </div>
    """,
    unsafe_allow_html=True,
)

base_df = search_parking(df, st.session_state.search_query)

# 작은 뒤로가기 버튼 (검색화면으로 복귀)
back_col, _ = st.columns([1, 9])
with back_col:
    st.button("⬅️뒤로", key="btn_back",
              on_click=lambda: st.session_state.update(search_query=None, analysis_focus_pk_code=None))

# =========================================================================
# 🚫 검색 결과 없음: 중앙 카드만 표시하고 이하 내용 중단
# =========================================================================
if len(base_df) == 0:
    st.markdown(
        f"""
        <div style="
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            min-height: 45vh;
        ">
            <div style="
                background: #1e293b;
                border: 1px solid #334155;
                border-radius: 18px;
                padding: 2.5rem 3rem;
                text-align: center;
                box-shadow: 0 2px 12px rgba(0,0,0,0.3);
                max-width: 420px;
                width: 100%;
            ">
                <div style="font-size: 2.5rem; margin-bottom: 0.8rem;">🅿️</div>
                <div style="font-size: 1.2rem; font-weight: 700; color: #f1f5f9; margin-bottom: 0.4rem;">
                    검색 결과가 없습니다.
                </div>
                <div style="font-size: 0.9rem; color: #94a3b8;">
                    <b style="color:#e2e8f0;">'{st.session_state.search_query}'</b>에 해당하는 주차장을 찾지 못했어요.<br>
                    다른 검색어로 다시 시도해보세요.
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# =========================
# 📊 기본 통계 영역
# =========================
st.subheader("📊 전체 통계")

stat_cols = st.columns(4)

paid_count = len(base_df[base_df["fee_type"] == "유료"]) if len(base_df) else 0
free_count = len(base_df[base_df["fee_type"] == "무료"]) if len(base_df) else 0
total_count = len(base_df)

stat_defs = [
    ("검색된 주차장 수", f"{total_count:,}곳", None),
    ("유료 주차장", f"{paid_count:,}곳", f"검색결과의 {paid_count / total_count * 100:.0f}%" if total_count else "-"),
    ("무료 주차장", f"{free_count:,}곳", f"검색결과의 {free_count / total_count * 100:.0f}%" if total_count else "-"),
    ("총 주차 면수", f"{int(base_df['parking_space'].fillna(0).sum()):,}면", None),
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

st.write("")

# =========================
# 📋 데이터 테이블 출력 (이름 클릭으로 선택 + 컬럼 정렬)
# =========================
st.subheader("📋 주차장 정보")

if "selected_pk_code" not in st.session_state:
    st.session_state.selected_pk_code = None
if "selected_pk_name" not in st.session_state:
    st.session_state.selected_pk_name = None

show_cols = [
    "pk_code", "pk_name", "pk_address", "fee_type", "basic_fee", "basic_time",
    "daily_max_fee", "monthly_fee",
    "parking_space", "난이도등급", "최근접역명", "전기차충전소여부",
]
show_cols = [c for c in show_cols if c in base_df.columns]

col_rename = {
    "pk_code":         "코드",
    "pk_name":         "주차장명",
    "pk_address":      "주소",
    "fee_type":        "요금유형",
    "basic_fee":       "기본요금",
    "basic_time":      "기본시간",
    "daily_max_fee":   "하루최대요금",
    "monthly_fee":     "월정기주차료",
    "parking_space":   "주차면수",
    "난이도등급":      "난이도",
    "최근접역명":      "인근 지하철역",
    "전기차충전소여부": "전기차충전소여부",
}

table_df = base_df[show_cols].rename(columns=col_rename).reset_index(drop=True)
if "기본요금" in table_df.columns:
    # DB에서 float(예: 400.0)로 내려오는 기본요금을 정수로 변환
    fee_num = pd.to_numeric(table_df["기본요금"], errors="coerce").fillna(0).astype(int)
    if "기본시간" in table_df.columns:
        # 기본요금만 보면 '몇 분당 요금인지' 알 수 없어서 오해의 소지가 있었다.
        # (예: 250원이 5분 단위인 곳도, 10분 단위인 곳도 있음) -> '250원/5분'처럼 합쳐서 표시.
        time_num = pd.to_numeric(table_df["기본시간"], errors="coerce")
        table_df["기본요금"] = [
            f"{fee:,}원/{int(t)}분" if pd.notna(t) and t > 0 else f"{fee:,}원"
            for fee, t in zip(fee_num, time_num)
        ]
        table_df = table_df.drop(columns=["기본시간"])
    else:
        table_df["기본요금"] = fee_num.map(lambda v: f"{v:,}원")
if "하루최대요금" in table_df.columns:
    daily_max_num = pd.to_numeric(table_df["하루최대요금"], errors="coerce")
    table_df["하루최대요금"] = daily_max_num.map(lambda v: f"{int(v):,}원" if pd.notna(v) and v > 0 else "-")

if "월정기주차료" in table_df.columns:
    # ⚠️ DB에 '월정기주차 가능여부'를 나타내는 전용 컬럼이 없어서,
    #    월정기주차료(monthly_fee)가 0이거나 비어있으면 '불가능'으로 간주해서 만든 값입니다.
    #    실제로 전용 컬럼이 있다면 이 부분을 그 컬럼 기준으로 바꿔야 합니다.
    monthly_num = pd.to_numeric(table_df["월정기주차료"], errors="coerce")
    table_df["월정기주차가능여부"] = monthly_num.apply(lambda v: "가능" if pd.notna(v) and v > 0 else "불가능")
    table_df["월정기주차료"] = monthly_num.map(lambda v: f"{int(v):,}원" if pd.notna(v) and v > 0 else "-")

if "전기차충전소여부" in table_df.columns:
    table_df["전기차충전소여부"] = (
        table_df["전기차충전소여부"].fillna("N").astype(str).str.upper().replace({"": "N"})
    )

if st.session_state.selected_pk_code:
    # ---- 선택된 주차장 1건만 표시 ----
    st.caption("선택된 주차장입니다.")

    picked = table_df[table_df["코드"] == st.session_state.selected_pk_code]
    if picked.empty:
        st.warning("선택한 주차장 정보를 찾을 수 없습니다. 선택이 초기화됩니다.")
        st.session_state.selected_pk_code = None
        st.session_state.selected_pk_name = None
        st.rerun()
    else:
        r = picked.iloc[0]
        st.markdown(
            f"""
            <div style="
                background:#1e293b;
                border:1px solid #334155;
                border-left:4px solid #3b82f6;
                border-radius:12px;
                padding:14px 20px;
                box-shadow:0 2px 12px rgba(0,0,0,0.25);
            ">
                <div style="font-weight:700; font-size:1.05rem; color:#f1f5f9; margin-bottom:4px;">
                    🅿️ {r.get('주차장명', '-')}
                </div>
                <div style="color:#94a3b8; font-size:0.88rem; margin-bottom:8px;">
                    {r.get('주소', '-')}
                </div>
                <div style="display:flex; flex-wrap:wrap; gap:14px; font-size:0.88rem; color:#e2e8f0;">
                    <span>💰 {r.get('요금유형', '-')} {r.get('기본요금', '-')}</span>
                    <span>🔺 하루최대 {r.get('하루최대요금', '-')}</span>
                    <span>🅿️ {r.get('주차면수', '-')}면</span>
                    <span>⚠️ 난이도 {r.get('난이도', '-')}</span>
                    <span>🚇 {r.get('인근 지하철역', '-') or '인근역 정보없음'}</span>
                    <span>⚡ 전기차 {r.get('전기차충전소여부', 'N')}</span>
                </div>
                <div style="display:flex; flex-wrap:wrap; gap:14px; font-size:0.88rem; color:#e2e8f0; margin-top:8px;">
                    <span>📅 월정기주차 {r.get('월정기주차가능여부', '-')}</span>
                    <span>💳 월정기요금 {r.get('월정기주차료', '-')}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if st.button("◀ 목록으로 돌아가기", key="btn_back_to_list"):
        st.session_state.selected_pk_code = None
        st.session_state.selected_pk_name = None
        st.rerun()

else:
    st.caption("행을 클릭하면 해당 주차장의 리뷰를 작성/확인할 수 있어요.")

    # =========================
    # 🧮 AgGrid: 컬럼 정렬 + 행 전체 클릭 선택이 가능한 진짜 테이블
    # =========================
    gb = GridOptionsBuilder.from_dataframe(table_df)

    # '코드'는 선택 결과 매칭용으로만 쓰고 화면에는 숨김
    gb.configure_column("코드", hide=True)

    gb.configure_default_column(sortable=True, filter=False, resizable=True, wrapText=False)
    gb.configure_selection(selection_mode="single", use_checkbox=False, pre_selected_rows=[])
    gb.configure_pagination(
        paginationAutoPageSize=False,
        paginationPageSize=min(max(len(table_df), 1), 20),  # 20개 이하면 전체 표시, 넘으면 20개로 고정
    )
    gb.configure_grid_options(domLayout="autoHeight", rowHeight=40, headerHeight=42)

    grid_options = gb.build()

    grid_response = AgGrid(
        table_df,
        gridOptions=grid_options,
        update_mode=GridUpdateMode.SELECTION_CHANGED,
        data_return_mode=DataReturnMode.FILTERED_AND_SORTED,
        fit_columns_on_grid_load=True,
        theme="alpine-dark",
        custom_css=AGGRID_CUSTOM_CSS,
        allow_unsafe_jscode=True,
        key="parking_grid",
    )

    # AgGrid 버전에 따라 selected_rows가 list[dict] 또는 DataFrame으로 옴 -> 둘 다 처리
    selected_rows = grid_response.get("selected_rows")
    selected_row = None
    if selected_rows is not None:
        if isinstance(selected_rows, pd.DataFrame) and len(selected_rows) > 0:
            selected_row = selected_rows.iloc[0].to_dict()
        elif isinstance(selected_rows, list) and len(selected_rows) > 0:
            selected_row = selected_rows[0]

    # 새로 선택된 게 있으면 -> 세션에 반영하고 즉시 rerun해서 '1건만 보기' 화면으로 전환
    if selected_row:
        st.session_state.selected_pk_code = selected_row.get("코드")
        st.session_state.selected_pk_name = selected_row.get("주차장명")
        st.rerun()

st.write("")
btn_col1, btn_col2, btn_col3, btn_col4 = st.columns([2, 1, 1, 1])
with btn_col2:
    if st.button("🗺️ 지도로 보기", use_container_width=True, key="btn_map"):
        st.switch_page("pages/지도.py")
with btn_col3:
    if st.button("📊 분석", use_container_width=True, key="btn_analysis"):
        # 특정 주차장을 선택해둔 상태라면 그 주차장 코드로 정확히 하나만,
        # 선택하지 않았다면 지금 검색 결과(search_query) 그대로 분석 페이지로 넘긴다.
        # (이름으로만 넘기면 같은 지하철역 근처의 다른 주차장까지 같이 걸릴 수 있어
        #  코드를 별도로 넘겨서 정확히 하나만 뜨게 한다.)
        if st.session_state.selected_pk_code:
            st.session_state.search_query = st.session_state.selected_pk_name
            st.session_state.analysis_focus_pk_code = st.session_state.selected_pk_code
        else:
            st.session_state.analysis_focus_pk_code = None
        st.switch_page("pages/analysis.py")
with btn_col4:
    # [완전 초기화] 검색어/분석용 코드뿐 아니라, 선택했던 주차장(selected_pk_code 등)과
    # "내 위치" 정보(user_lat/lng, want_geo)까지 전부 지워서 맨 처음 검색 화면 상태로 되돌린다.
    # search_query를 None으로 만들면 지도.py의 검색창 동기화 로직이 다음 방문 때
    # 자동으로 빈 값으로 맞춰주므로, 지도 쪽 검색창도 함께 초기화된다.
    st.button("🔄 새로 검색", use_container_width=True, key="btn_reset",
              on_click=lambda: st.session_state.update(
                  search_query=None,
                  analysis_focus_pk_code=None,
                  selected_pk_code=None,
                  selected_pk_name=None,
                  want_geo=False,
                  user_lat=None,
                  user_lng=None,
              ))

st.divider()

# =========================
# 💬 선택된 주차장 리뷰 섹션
# =========================
if st.session_state.selected_pk_code:
    render_review_section(st.session_state.selected_pk_code, st.session_state.selected_pk_name)
else:
    st.info("👆 위 목록에서 주차장 이름을 클릭하면 리뷰를 작성하거나 볼 수 있어요.")