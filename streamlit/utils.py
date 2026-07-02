"""
utils.py

[역할]
- 전 페이지 공통으로 사용하는 유틸 함수 모음
- 공통 CSS 스타일 적용 함수(apply_common_style) 포함:
  각 페이지 상단에서 apply_common_style() 한 줄만 호출하면 폰트/색상/버튼/카드 등
  전체 테마가 일괄 적용된다.
- 사이드바 상단 '내 차 확인하기'(차량 5부제 조회) 위젯도 이 파일에서 렌더링한다.
- 사이드바 네비게이션(페이지 목록)은 app.py의 st.navigation()이 담당한다.
"""
import streamlit as st
import datetime
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

# =========================================================================
# 🎨 컬러 팔레트
# (기존 슬레이트/블루 톤을 유지하되, 배경을 한 톤 더 깊게 + 포인트 컬러를
#  인디고~하늘색 그라데이션으로 바꿔서 화면 전체에 좀 더 세련된 느낌을 줬다)
# =========================================================================
DARK_BG = "#0a0e1a"
DARK_CARD = "#141b2d"
DARK_GRID = "#243044"
DARK_TEXT = "#e5e7eb"
ACCENT = "#6366f1"       # 인디고 (기존 #3b82f6 블루보다 살짝 더 화사함)
ACCENT_SOFT = "#818cf8"
ACCENT_GRADIENT = "linear-gradient(135deg, #4f46e5 0%, #0ea5e9 100%)"


def _set_korean_font():
    """
    matplotlib 기본 폰트(DejaVu Sans)는 한글 글리프가 없어서
    구별 이름, 요일 라벨 등이 네모(□)로 깨져 보인다.
    OS별로 흔히 깔려 있는 한글 폰트를 찾아서 적용한다.
    (Windows: 맑은 고딕 / Mac: AppleGothic / Linux: 나눔고딕)
    아무것도 못 찾으면 기본값을 그대로 둔다 (경고만 나올 뿐 에러는 아님).
    """
    candidates = ["Malgun Gothic", "AppleGothic", "NanumGothic", "NanumBarunGothic", "Noto Sans CJK KR"]
    try:
        available = {f.name for f in fm.fontManager.ttflist}
    except Exception:
        available = set()
    for name in candidates:
        if name in available:
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["axes.unicode_minus"] = False


_set_korean_font()


def dark_figure(figsize=(6, 4)):
    """
    다크 테마(.streamlit/config.toml)에 맞춘 matplotlib Figure/Axes 생성
    - 분석/혼잡도 페이지 등에서 파이차트, 히트맵처럼
      st.bar_chart로 표현하기 어려운 그래프에 사용
    """
    fig, ax = plt.subplots(figsize=figsize)
    fig.patch.set_facecolor(DARK_BG)
    ax.set_facecolor(DARK_CARD)
    ax.tick_params(colors=DARK_TEXT, labelsize=9)
    ax.xaxis.label.set_color(DARK_TEXT)
    ax.yaxis.label.set_color(DARK_TEXT)
    ax.title.set_color(DARK_TEXT)
    for spine in ax.spines.values():
        spine.set_color(DARK_GRID)
    ax.grid(color=DARK_GRID, alpha=0.3, linewidth=0.5)
    return fig, ax


def apply_common_style():
    """전 페이지 공통 CSS를 <style> 태그로 한 번에 주입한다.
    (폰트, 배경 그라데이션, 스크롤바, 사이드바, 헤더 박스, 통계 카드, 버튼,
    page_link, 첫 화면 검색 히어로, 사이드바 내 차 확인 위젯 등)
    각 페이지 스크립트 맨 위에서 한 번만 호출하면 된다.
    참고: st_aggrid(AgGrid) 표는 별도 iframe이라 이 CSS가 적용되지 않으므로,
    표 스타일은 각 페이지의 AGGRID_CUSTOM_CSS로 따로 지정한다."""
    st.markdown(
        """
        <style>
        /* ---- 폰트: Pretendard (한글 가독성이 좋은 모던 폰트) ---- */
        @import url("https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.css");

        html, body, [class*="css"], .stApp, [data-testid="stAppViewContainer"] {
            font-family: 'Pretendard Variable', Pretendard, -apple-system, BlinkMacSystemFont,
                         'Malgun Gothic', 'Apple SD Gothic Neo', sans-serif !important;
        }

        #MainMenu, footer { visibility: hidden; }

        .stApp {
            background: radial-gradient(circle at 15% 0%, rgba(99,102,241,0.08) 0%, transparent 40%),
                        radial-gradient(circle at 85% 100%, rgba(14,165,233,0.06) 0%, transparent 45%),
                        #0a0e1a;
        }

        /* ---- 스크롤바 ---- */
        ::-webkit-scrollbar { width: 10px; height: 10px; }
        ::-webkit-scrollbar-track { background: #0a0e1a; }
        ::-webkit-scrollbar-thumb {
            background: #243044;
            border-radius: 10px;
            border: 2px solid #0a0e1a;
        }
        ::-webkit-scrollbar-thumb:hover { background: #334155; }

        /* ---- 사이드바 ---- */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0a0e1a 0%, #0d1220 100%);
            border-right: 1px solid #1e293b;
        }
        section[data-testid="stSidebar"] * {
            color: #e5e7eb;
        }

        /* ---- 공통 헤더 박스 ---- */
        .map-header {
            padding: 1.3rem 1.7rem;
            border-radius: 18px;
            background: linear-gradient(135deg, #151b30 0%, #0d1120 100%);
            border: 1px solid #262f47;
            border-left: 4px solid #6366f1;
            color: #f1f5f9;
            margin-bottom: 1rem;
            box-shadow: 0 4px 16px rgba(0,0,0,0.35);
            position: relative;
            overflow: hidden;
        }
        .map-header::after {
            content: "";
            position: absolute;
            top: -50%; right: -8%;
            width: 200px; height: 200px;
            background: radial-gradient(circle, rgba(99,102,241,0.10) 0%, transparent 70%);
            pointer-events: none;
        }
        .map-header h1 { margin: 0; font-size: 1.6rem; font-weight: 800; letter-spacing: -0.01em; color: #f1f5f9; }
        .map-header p  { margin: 0.35rem 0 0 0; color: #94a3b8; font-size: 0.92rem; }

        /* ---- 통계 카드 ---- */
        .stat-card {
            background: linear-gradient(180deg, #151d31 0%, #121828 100%);
            border: 1px solid #243044;
            border-radius: 16px;
            padding: 1.15rem 1.35rem;
            box-shadow: 0 2px 10px rgba(0,0,0,0.28);
            transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
        }
        .stat-card:hover {
            transform: translateY(-2px);
            border-color: #6366f1;
            box-shadow: 0 8px 20px rgba(99,102,241,0.18);
        }
        .stat-card .label { font-size: 0.85rem; color: #94a3b8; margin-bottom: 4px; font-weight: 500; }
        .stat-card .value {
            font-size: 1.75rem; font-weight: 800; color: #f1f5f9; letter-spacing: -0.01em;
        }
        .stat-card .sub   { font-size: 0.78rem; color: #64748b; margin-top: 3px; }

        /* ---- 등급 뱃지 ---- */
        .legend-chip {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 700;
            color: white;
            margin-right: 6px;
            margin-bottom: 4px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.25);
        }

        /* ---- 표 헤더를 박스(칩) 모양으로 ---- */
        .table-header-box {
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 2.6rem;
            width: 100%;
            border-radius: 10px;
            border: 1px solid #243044;
            background: #141b2d;
            color: #f1f5f9 !important;
            font-weight: 700 !important;
            font-size: 0.85rem !important;
            text-align: center;
            box-sizing: border-box;
            padding: 0.3rem 0.5rem;
            line-height: 1.25;
        }

        /* ---- 버튼 공통 ---- */
        .stButton button {
            height: 2.7rem;
            width: 100%;
            border-radius: 12px;
            border: 1px solid #243044;
            background: #141b2d;
            color: #f1f5f9 !important;
            font-weight: 600 !important;
            font-size: 0.9rem !important;
            padding: 0 1rem;
            box-sizing: border-box;
            line-height: 1 !important;
            transition: all 0.16s ease;
        }
        .stButton button:hover {
            border-color: #6366f1;
            color: #a5b4fc !important;
            background: #1a1f36;
            transform: translateY(-1px);
            box-shadow: 0 4px 14px rgba(99,102,241,0.22);
        }
        .stButton button:active { transform: translateY(0); }

        /* 기본(primary) 버튼은 그라데이션으로 한 번 더 강조 */
        .stButton button[kind="primary"],
        .stButton button[data-testid="baseButton-primary"] {
            background: linear-gradient(135deg, #4f46e5 0%, #0ea5e9 100%);
            border: none;
            color: white !important;
        }
        .stButton button[kind="primary"]:hover,
        .stButton button[data-testid="baseButton-primary"]:hover {
            filter: brightness(1.08);
            color: white !important;
            box-shadow: 0 6px 18px rgba(79,70,229,0.35);
        }

        /* ---- page_link를 버튼과 동일한 모양으로 ---- */
        div[data-testid="stPageLink"] {
            height: 2.7rem;
            width: 100%;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 12px;
            border: 1px solid #243044;
            background: #141b2d;
            box-sizing: border-box;
            padding: 0;
            transition: all 0.16s ease;
        }
        div[data-testid="stPageLink"]:hover {
            border-color: #6366f1;
            transform: translateY(-1px);
            box-shadow: 0 4px 14px rgba(99,102,241,0.22);
        }
        div[data-testid="stPageLink"] a {
            width: 100%;
            height: 100%;
            display: flex;
            align-items: center;
            justify-content: center;
            text-decoration: none !important;
            font-weight: 600 !important;
            font-size: 0.9rem !important;
            line-height: 1 !important;
            color: #f1f5f9 !important;
        }
        div[data-testid="stPageLink"] a *,
        div[data-testid="stPageLink"] a span,
        div[data-testid="stPageLink"] a p {
            font-size: 0.9rem !important;
            font-weight: 600 !important;
            line-height: 1 !important;
            margin: 0 !important;
            padding: 0 !important;
        }
        div[data-testid="stPageLink"]:hover a,
        div[data-testid="stPageLink"]:hover a * { color: #a5b4fc !important; }
        div[data-testid="stPageLink"] svg { display: none; }

        /* ---- 첫 화면 검색창 ---- */
        .hero-wrap {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            min-height: 58vh;
        }
        .hero-title {
            font-size: 2rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            background: linear-gradient(135deg, #ffffff 0%, #c7d2fe 100%);
            -webkit-background-clip: text;
            background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.3rem;
            text-align: center;
        }
        .hero-sub {
            font-size: 0.95rem;
            color: #94a3b8;
            margin-bottom: 1.8rem;
            text-align: center;
        }
        div[data-testid="stForm"] {
            border: 1px solid #243044;
            border-radius: 20px;
            padding: 0.5rem 0.6rem;
            background: linear-gradient(180deg, #151d31 0%, #121828 100%);
            box-shadow: 0 8px 24px rgba(0,0,0,0.35);
            transition: border-color 0.2s ease;
        }
        div[data-testid="stForm"]:focus-within {
            border-color: #6366f1;
        }
        div[data-testid="stForm"] input {
            border: none !important;
            box-shadow: none !important;
            font-size: 1.02rem;
            background: transparent !important;
            color: #f1f5f9 !important;
        }
        div[data-testid="stForm"] input:focus {
            outline: none !important;
            box-shadow: none !important;
        }
        .hero-hint {
            margin-top: 1rem;
            font-size: 0.82rem;
            color: #64748b;
            text-align: center;
        }

        /* ---- 사이드바: 내 차 확인하기 ---- */
        .car-check-box {
            background: linear-gradient(180deg, #151d31 0%, #121828 100%);
            border: 1px solid #243044;
            border-radius: 16px;
            padding: 1rem 1.1rem;
            margin-bottom: 0.9rem;
        }
        .car-check-title {
            font-size: 1rem;
            font-weight: 700;
            color: #f1f5f9 !important;
            margin-bottom: 0.2rem;
        }
        .car-check-sub {
            font-size: 0.76rem;
            color: #94a3b8 !important;
            margin-bottom: 0.2rem;
            line-height: 1.4;
        }
        .car-result-ok, .car-result-bad {
            margin-top: 0.7rem;
            padding: 0.6rem 0.75rem;
            border-radius: 12px;
            font-size: 0.82rem;
            font-weight: 700;
        }
        .car-result-ok {
            background: rgba(34,197,94,0.14);
            border: 1px solid rgba(34,197,94,0.4);
            color: #4ade80 !important;
        }
        .car-result-bad {
            background: rgba(244,63,94,0.14);
            border: 1px solid rgba(244,63,94,0.4);
            color: #fb7185 !important;
        }
        .week-row { display: flex; gap: 4px; margin-top: 0.6rem; }
        .day-chip {
            flex: 1;
            text-align: center;
            border-radius: 12px;
            padding: 0.4rem 0.1rem;
            background: #0d1220;
            border: 1px solid #243044;
            transition: border-color 0.15s ease;
        }
        .day-chip.today { border-color: #6366f1; background: linear-gradient(180deg, #1e2348 0%, #171b36 100%); }
        .day-chip .dow { font-size: 0.7rem; color: #94a3b8 !important; }
        .day-chip .dom { font-size: 0.9rem; font-weight: 700; color: #f1f5f9 !important; margin: 1px 0; }
        .day-chip .stat { font-size: 0.66rem; font-weight: 700; }
        .day-chip .stat.ok { color: #4ade80 !important; }
        .day-chip .stat.no { color: #fb7185 !important; }

        /* ---- 제외 대상 차량 ---- */
        .exempt-title {
            font-size: 0.88rem;
            font-weight: 700;
            color: #f1f5f9 !important;
            margin-bottom: 0.55rem;
        }
        .exempt-chip {
            display: inline-block;
            padding: 4px 11px;
            border-radius: 999px;
            background: #0d1220;
            border: 1px solid #243044;
            color: #a5b4fc !important;
            font-size: 0.76rem;
            font-weight: 600;
            margin: 0 4px 6px 0;
            transition: border-color 0.15s ease;
        }
        .exempt-chip:hover { border-color: #6366f1; }
        .exempt-note {
            font-size: 0.74rem;
            color: #94a3b8 !important;
            margin-top: 0.3rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# =========================================================================
# 🚗 사이드바 - 내 차 확인하기 (차량 5부제 조회)
# =========================================================================
WEEKDAY_KOR = ["월", "화", "수", "목", "금", "토", "일"]


def _buje_group(n: int) -> int:
    """차량 5부제 그룹 번호 계산 (끝자리 0·5 / 1·6 / 2·7 / 3·8 / 4·9)"""
    return n % 5


def render_car_restriction_sidebar():
    """
    사이드바 상단에 '내 차 확인하기' 위젯을 렌더링한다.

    - 위: 차량번호 끝자리 입력/조회
    - 아래: 이번 주(월~금) 차량 5부제 제한 현황
      (날짜 끝자리와 차량번호 끝자리가 같은 그룹이면 해당 요일 운행 제한)
    """
    with st.sidebar:
        st.markdown(
            """
            <div class="car-check-box">
                <div class="car-check-title">🚗 내 차 확인하기</div>
                <div class="car-check-sub">번호판 끝 4자리를 입력하면<br>차량 5부제 제한 여부를 확인해요.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        car_number = st.text_input(
            "번호판 끝 4자리",
            max_chars=4,
            placeholder="예: 1234",
            label_visibility="collapsed",
            key="car_last4_input",
        )

        digits = "".join(ch for ch in (car_number or "") if ch.isdigit())

        if digits and len(digits) != 4:
            # 아무것도 입력하지 않았을 땐(빈칸) 아무 메시지도 보여주지 않고,
            # 1~3자리만 입력된 상태에서만 입력창 바로 아래에 팝업처럼 안내를 띄운다.
            st.markdown(
                '<div class="car-result-bad" style="margin-top:0.4rem;">4자리를 입력해주세요</div>',
                unsafe_allow_html=True,
            )

        st.button("🔍 조회", use_container_width=True, key="car_check_btn")

        if len(digits) == 4:
            last_digit = int(digits[-1])
            group = _buje_group(last_digit)

            today = datetime.date.today()
            monday = today - datetime.timedelta(days=today.weekday())
            week_days = [monday + datetime.timedelta(days=i) for i in range(5)]  # 월~금

            chips_html = ""
            for d in week_days:
                restricted = _buje_group(d.day) == group
                cls = "day-chip today" if d == today else "day-chip"
                stat_cls = "no" if restricted else "ok"
                stat_txt = "제한" if restricted else "가능"
                chips_html += f"""
                <div class="{cls}">
                    <div class="dow">{WEEKDAY_KOR[d.weekday()]}</div>
                    <div class="dom">{d.day}</div>
                    <div class="stat {stat_cls}">{stat_txt}</div>
                </div>
                """

            if today.weekday() >= 5:
                result_html = f'<div class="car-result-ok">끝번호 {last_digit} — 오늘은 주말이라 제한이 없어요 🙆</div>'
            elif _buje_group(today.day) == group:
                result_html = f'<div class="car-result-bad">끝번호 {last_digit} — 오늘은 5부제 제한일이에요 🚫</div>'
            else:
                result_html = f'<div class="car-result-ok">끝번호 {last_digit} — 오늘 이용 가능해요 ✅</div>'

            st.markdown(
                f"""
                <div class="car-check-box">
                    <div class="car-check-title" style="font-size:0.88rem;">이번 주 제한 현황</div>
                    <div class="car-check-sub">끝번호 {last_digit} 기준</div>
                    <div class="week-row">{chips_html}</div>
                    {result_html}
                </div>
                """,
                unsafe_allow_html=True,
            )

        # ── 3) 제외 대상 차량 안내 (항상 표시) ──────────────
        exempt_vehicles = ["장애인 차량", "전기차", "수소차", "긴급 차량", "임산부 차량", "영유아 차량"]
        exempt_chips_html = "".join(f'<span class="exempt-chip">{v}</span>' for v in exempt_vehicles)

        st.markdown(
            f"""
            <div class="car-check-box">
                <div class="exempt-title">제외 대상 차량</div>
                <div>{exempt_chips_html}</div>
                <div class="exempt-note">위 차량은 요일에 관계없이 이용 가능합니다.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )