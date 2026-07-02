"""
map_view.py

[역할]
- 카카오맵 기반 주차장 위치 시각화 페이지

[기능]
1. 카카오맵 JS SDK 임베드 (streamlit.components.v1.html)
2. 난이도등급(A~D) 기준 색상 마커 + 클러스터링
3. 구 / 요금 / 등급 필터
4. 마커 클릭 시 인포윈도우(주소, 요금, 면수, 혼잡도 등급, 전기차 충전소 여부, 구글 검색 링크)
5. 메인(app.py) 검색어 연동 → 검색 결과를 지도에 자동 반영
6. home.py에서 특정 주차장을 선택하고 넘어온 경우 → 그 주차장 마커만 표시
7. '내 위치' 기반 검색 → 브라우저 위치를 받아와 가까운 주차장만 표시
"""

import os
import json
import math
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from streamlit_js_eval import get_geolocation
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import apply_common_style
from database.select_data_test import get_parking_with_score

load_dotenv()
apply_common_style()


# =========================
# 🔑 카카오맵 JS 키
# =========================
KAKAO_JS_KEY = os.environ.get("KAKAO_JS_KEY") or st.secrets.get("KAKAO_JS_KEY", "")

GRADE_COLOR = {
    "A": "#22c55e",  # 여유 (초록)
    "B": "#3b82f6",  # 보통 (파랑)
    "C": "#f59e0b",  # 혼잡 (주황)
    "D": "#ef4444",  # 매우혼잡 (빨강)
}
GRADE_LABEL = {
    "A": "여유",
    "B": "보통",
    "C": "혼잡",
    "D": "매우혼잡",
}

NEARBY_RADIUS_KM = 3.0     # 내 위치 기준 우선 탐색 반경
NEARBY_MAX_COUNT = 15      # 내 위치 모드일 때 최대 표시 개수


def haversine_km(lat1, lng1, lat2, lng2) -> float:
    """두 좌표 사이 직선거리(km)"""
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


# =========================
# 📌 데이터 로딩
# =========================
@st.cache_data
def load_data() -> pd.DataFrame:
    df = get_parking_with_score()
    df = df.dropna(subset=["latitude", "longitude"])
    df["district"] = df["pk_address"].str.split().str[0]
    return df


df = load_data()


def search_parking(data: pd.DataFrame, query: str) -> pd.DataFrame:
    """이름 / 주소 / 최근접역명을 통합해서 검색 (app.py와 동일 로직)"""
    if not query:
        return data
    cols = [c for c in ["pk_name", "pk_address", "최근접역명"] if c in data.columns]
    mask = pd.Series(False, index=data.index)
    for c in cols:
        mask |= data[c].astype(str).str.contains(query, case=False, na=False)
    return data[mask]


# =========================
# 📌 세션 상태
# =========================
if "want_geo_map" not in st.session_state:
    st.session_state.want_geo_map = False
if "user_lat" not in st.session_state:
    st.session_state.user_lat = None
if "user_lng" not in st.session_state:
    st.session_state.user_lng = None

# =========================
# 📌 메인 검색어 / 선택된 주차장 연동
# =========================
# app.py(home.py)에서 검색한 키워드를 session_state로 공유받아 자동 필터링
main_query = st.session_state.get("search_query", None)
# home.py 테이블에서 선택한 주차장 코드 (있으면 그 마커만 표시)
selected_pk_code = st.session_state.get("selected_pk_code", None)
# home.py의 '내 위치' 버튼으로 넘어온 경우 or 이 페이지에서 직접 요청한 경우
user_lat = st.session_state.get("user_lat")
user_lng = st.session_state.get("user_lng")

# =========================
# 🎨 헤더
# =========================
st.markdown(
    """
    <style>
    .map-header {
        padding: 1.2rem 1.6rem;
        border-radius: 14px;
        background: linear-gradient(135deg, #1d4ed8 0%, #1e3a8a 100%);
        color: white;
        margin-bottom: 1rem;
    }
    .map-header h1 { margin: 0; font-size: 1.6rem; }
    .map-header p { margin: 0.3rem 0 0 0; opacity: 0.85; font-size: 0.92rem; }
    .legend-chip {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
        color: white;
        margin-right: 6px;
    }
    </style>
    <div class="map-header">
        <h1>🗺️ 주차장 위치 지도 (카카오맵)</h1>
        <p>난이도등급(주차 난이도) 기준으로 마커 색상이 표시됩니다. 마커를 클릭하면 상세 정보를 볼 수 있어요.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if not KAKAO_JS_KEY:
    st.warning(
        "카카오맵 JavaScript 키가 설정되지 않았습니다. "
        "환경변수 `KAKAO_JS_KEY` 또는 `.streamlit/secrets.toml`의 `KAKAO_JS_KEY` 값을 채워주세요.",
        icon="⚠️",
    )

# =========================================================================
# 📍 '내 위치에서 찾기' 버튼 (이 페이지에서 직접 위치를 요청하고 싶을 때)
# =========================================================================
loc_col1, loc_col2 = st.columns([4, 1])
with loc_col1:
    st.caption("📍 내 위치를 기준으로 가까운 주차장만 모아서 볼 수 있어요.")
with loc_col2:
    if st.button("📍 내 위치에서 찾기", use_container_width=True, key="btn_locate_map"):
        st.session_state.want_geo_map = True
        st.rerun()

if st.session_state.want_geo_map:
    loc = get_geolocation()
    if loc and loc.get("coords"):
        st.session_state.user_lat = loc["coords"]["latitude"]
        st.session_state.user_lng = loc["coords"]["longitude"]
        st.session_state.want_geo_map = False
        st.rerun()
    else:
        st.info("📍 위치 권한 요청 중이에요. 브라우저 팝업에서 '허용'을 눌러주세요.")

# =========================================================================
# 📍 선택된 주차장이 있는 경우: 그 마커만 표시 (필터 UI 스킵)
# =========================================================================
user_marker = None  # 지도에 '내 위치' 마커를 추가로 그릴 때 사용

if selected_pk_code:
    filtered = df[df["pk_code"] == selected_pk_code]

    if filtered.empty:
        st.warning("선택한 주차장 정보를 찾을 수 없습니다. 전체 주차장을 표시합니다.")
        selected_pk_code = None
    else:
        pk_name = filtered.iloc[0].get("pk_name", "선택한 주차장")
        col1, col2 = st.columns([4, 1])
        with col1:
            st.info(f"📍 **{pk_name}** 주차장만 지도에 표시하고 있어요.", icon="📌")
        with col2:
            if st.button("전체 보기", use_container_width=True, key="btn_show_all"):
                st.session_state.selected_pk_code = None
                st.session_state.selected_pk_name = None
                st.rerun()

# =========================================================================
# 📍 '내 위치' 모드: 위경도가 있으면 가까운 주차장만 추림 (선택 마커 모드보다 우선순위 낮음)
# =========================================================================
elif user_lat is not None and user_lng is not None:
    dist_df = df.copy()
    dist_df["distance_km"] = dist_df.apply(
        lambda r: haversine_km(user_lat, user_lng, r["latitude"], r["longitude"]), axis=1
    )
    dist_df = dist_df.sort_values("distance_km")

    within_radius = dist_df[dist_df["distance_km"] <= NEARBY_RADIUS_KM]
    if within_radius.empty:
        filtered = dist_df.head(5)
        st.warning(f"반경 {NEARBY_RADIUS_KM:.0f}km 안에 주차장이 없어서, 가장 가까운 5곳을 대신 보여드려요.")
    else:
        filtered = within_radius.head(NEARBY_MAX_COUNT)

    col1, col2 = st.columns([4, 1])
    with col1:
        st.info(f"📍 내 위치에서 가까운 주차장 **{len(filtered)}곳**을 표시하고 있어요.", icon="📌")
    with col2:
        if st.button("전체 보기", use_container_width=True, key="btn_show_all_from_location"):
            st.session_state.user_lat = None
            st.session_state.user_lng = None
            st.rerun()

    user_marker = {"lat": user_lat, "lng": user_lng}

# =========================================================================
# 🔍 선택된 주차장도, 내 위치도 없는 경우: 기존 검색/필터 로직 사용
# =========================================================================
else:
    # 메인에서 검색어를 갖고 온 경우 배너 표시
    if main_query:
        st.info(f"🔍 메인에서 검색한 **'{main_query}'** 결과를 지도에 표시합니다. 아래 필터로 추가 조회할 수 있어요.", icon="🔗")

    # =========================
    # 🔍 필터 영역
    # =========================
    filt_col1, filt_col2, filt_col3, filt_col4 = st.columns([1.2, 1, 1, 1])

    with filt_col1:
        districts = ["전체"] + sorted(df["district"].dropna().unique().tolist())
        selected_district = st.selectbox("구 선택", districts)

    with filt_col2:
        fee_types = ["전체"] + sorted(df["fee_type"].dropna().unique().tolist())
        selected_fee = st.selectbox("요금 유형", fee_types)

    with filt_col3:
        grades = ["전체", "A", "B", "C", "D"]
        selected_grade = st.selectbox("난이도 등급", grades)

    with filt_col4:
        # 홈 검색어(search_query)가 바뀌면 이 입력창도 그 값으로 맞춰준다 (홈 -> 지도 동기화).
        # (map_keyword_input에 값을 대입하는 건 위젯이 생성되기 전에만 가능하므로 여기서 먼저 처리)
        if st.session_state.get("map_keyword_synced_query") != main_query:
            st.session_state["map_keyword_input"] = main_query or ""
            st.session_state["map_keyword_synced_query"] = main_query

        def _sync_map_keyword_to_home():
            # 지도 검색창에 입력한 값을 홈 검색어(search_query)에도 반영한다 (지도 -> 홈 동기화).
            new_val = st.session_state.get("map_keyword_input", "").strip()
            st.session_state.search_query = new_val if new_val else None
            st.session_state["map_keyword_synced_query"] = st.session_state.search_query

        keyword = st.text_input(
            "주차장 이름 검색",
            placeholder="예: 마장동",
            key="map_keyword_input",
            on_change=_sync_map_keyword_to_home,
        )

    # =========================
    # 📌 필터 적용
    # =========================
    # 검색어(main_query)와 지도 검색창이 위에서 서로 동기화되므로 main_query 기준으로 필터링한다.
    filtered = search_parking(df, main_query)

    if selected_district != "전체":
        filtered = filtered[filtered["district"] == selected_district]
    if selected_fee != "전체":
        filtered = filtered[filtered["fee_type"] == selected_fee]
    if selected_grade != "전체":
        filtered = filtered[filtered["난이도등급"] == selected_grade]

st.caption(f"표시 중인 주차장: **{len(filtered)}곳** / 전체 {len(df)}곳")

# 범례
legend_html = "".join(
    f'<span class="legend-chip" style="background:{GRADE_COLOR[g]}">{g} · {GRADE_LABEL[g]}</span>'
    for g in ["A", "B", "C", "D"]
)
st.markdown(legend_html, unsafe_allow_html=True)
st.write("")

# =========================
# 📦 마커 데이터 준비
# =========================
def _safe(v, default=""):
    """NaN/None을 JSON에 안전한 값으로 변환"""
    if v is None:
        return default
    try:
        if pd.isna(v):
            return default
    except (TypeError, ValueError):
        pass
    return v


markers = []
for _, row in filtered.iterrows():
    grade = row.get("난이도등급", "B")
    if pd.isna(grade) or grade not in GRADE_COLOR:
        grade = "B"
    marker = {
        "name": _safe(row.get("pk_name"), "이름 없음"),
        "address": _safe(row.get("pk_address")),
        "lat": float(row["latitude"]),
        "lng": float(row["longitude"]),
        "fee_type": _safe(row.get("fee_type")),
        "basic_fee": _safe(row.get("basic_fee")),
        "space": _safe(row.get("parking_space")),
        "grade": grade,
        "grade_label": GRADE_LABEL.get(grade, ""),
        "color": GRADE_COLOR.get(grade, "#3b82f6"),
        "station": _safe(row.get("최근접역명")),
        "ev_charge": str(_safe(row.get("전기차충전소여부"), "N")).strip().upper() or "N",
    }
    if "distance_km" in row and pd.notna(row.get("distance_km")):
        marker["distance"] = round(float(row["distance_km"]), 2)
    markers.append(marker)

markers_json = json.dumps(markers, ensure_ascii=False)
user_marker_json = json.dumps(user_marker, ensure_ascii=False) if user_marker else "null"
# 마커가 1개(선택 모드)일 때는 클러스터링/자동 bounds 대신 해당 지점에 확대해서 보여줌
single_marker_mode = "true" if len(markers) == 1 else "false"

# =========================
# 🗺️ 카카오맵 HTML
# =========================
kakao_map_html = f"""
<div id="map" style="width:100%; height:640px; border-radius:14px; overflow:hidden;"></div>
<script src="https://dapi.kakao.com/v2/maps/sdk.js?appkey={KAKAO_JS_KEY}&libraries=clusterer&autoload=false"></script>
<script>
  kakao.maps.load(function () {{
    var container = document.getElementById('map');
    var options = {{
      center: new kakao.maps.LatLng(37.5665, 126.9780),
      level: 7,
    }};
    var map = new kakao.maps.Map(container, options);
    map.addControl(new kakao.maps.ZoomControl(), kakao.maps.ControlPosition.RIGHT);

    var data = {markers_json};
    var userLoc = {user_marker_json};
    var singleMode = {single_marker_mode};
    var bounds = new kakao.maps.LatLngBounds();
    var clusterMarkers = [];

    function svgMarkerImage(color) {{
      var svg = '<svg xmlns="http://www.w3.org/2000/svg" width="30" height="38" viewBox="0 0 30 38">' +
        '<path d="M15 0C6.7 0 0 6.7 0 15c0 11 15 23 15 23s15-12 15-23C30 6.7 23.3 0 15 0z" fill="' + color + '"/>' +
        '<circle cx="15" cy="15" r="6" fill="white"/>' +
        '</svg>';
      var url = 'data:image/svg+xml;charset=UTF-8,' + encodeURIComponent(svg);
      return new kakao.maps.MarkerImage(url, new kakao.maps.Size(30, 38), {{ offset: new kakao.maps.Point(15, 38) }});
    }}

    function userMarkerImage() {{
      // 파란 점 + 흰 테두리 + 은은한 원(내 위치 표시용, 핀 모양이 아닌 dot 스타일)
      var svg = '<svg xmlns="http://www.w3.org/2000/svg" width="34" height="34" viewBox="0 0 34 34">' +
        '<circle cx="17" cy="17" r="15" fill="#3b82f6" fill-opacity="0.18"/>' +
        '<circle cx="17" cy="17" r="8" fill="#3b82f6" stroke="white" stroke-width="3"/>' +
        '</svg>';
      var url = 'data:image/svg+xml;charset=UTF-8,' + encodeURIComponent(svg);
      return new kakao.maps.MarkerImage(url, new kakao.maps.Size(34, 34), {{ offset: new kakao.maps.Point(17, 17) }});
    }}

    var infowindow = new kakao.maps.InfoWindow({{ zIndex: 10 }});

    // 내 위치 마커 (있으면)
    if (userLoc) {{
      var userPos = new kakao.maps.LatLng(userLoc.lat, userLoc.lng);
      var uMarker = new kakao.maps.Marker({{
        position: userPos,
        image: userMarkerImage(),
        zIndex: 20,
      }});
      uMarker.setMap(map);
      bounds.extend(userPos);

      kakao.maps.event.addListener(uMarker, 'click', function () {{
        infowindow.setContent('<div style="padding:8px 10px; font-size:13px; font-weight:700;">📍 내 위치</div>');
        infowindow.open(map, uMarker);
      }});
    }}

    data.forEach(function (p) {{
      var pos = new kakao.maps.LatLng(p.lat, p.lng);
      var marker = new kakao.maps.Marker({{
        position: pos,
        image: svgMarkerImage(p.color),
      }});
      marker.setMap(map);
      bounds.extend(pos);
      clusterMarkers.push(marker);

      var content = '<div style="padding:10px 12px; font-size:13px; line-height:1.5; max-width:230px;">' +
        '<div style="font-weight:700; margin-bottom:4px;">' + p.name + '</div>' +
        '<div style="color:#555;">' + p.address + '</div>' +
        (p.distance !== undefined ? '<div style="margin-top:4px; color:#1d4ed8; font-weight:600;">📍 내 위치에서 ' + p.distance + 'km</div>' : '') +
        '<div style="margin-top:6px;">요금: ' + (p.fee_type || '-') + (p.basic_fee ? ' (기본 ' + p.basic_fee + '원)' : '') + '</div>' +
        '<div>면수: ' + (p.space || '-') + '면</div>' +
        '<div>혼잡도: <b style="color:' + p.color + '">' + p.grade + ' · ' + p.grade_label + '</b></div>' +
        (p.station ? '<div>인근역: ' + p.station + '</div>' : '') +
        '<div>전기차 충전소 여부: <b>' + p.ev_charge + '</b></div>' +
        '<div style="margin-top:10px;">' +
        '<a href="https://www.google.com/search?q=' + encodeURIComponent(p.name + ' 후기') + '" target="_blank" ' +
        'style="text-decoration:none; display:block; padding:6px; background:#4285F4; color:white; border-radius:4px; text-align:center; font-size:12px;">' +
        '🤖 구글 AI 검색하기</a>' +
        '</div>' +
        '</div>';

      kakao.maps.event.addListener(marker, 'click', function () {{
        infowindow.setContent(content);
        infowindow.open(map, marker);
      }});

      // 선택 모드(마커 1개)일 때는 처음부터 인포윈도우를 열어둠
      if (singleMode && !userLoc) {{
        infowindow.setContent(content);
        infowindow.open(map, marker);
      }}
    }});

    if (singleMode && data.length === 1 && !userLoc) {{
      // 선택된 주차장 1곳: 해당 위치로 확대 이동
      map.setCenter(new kakao.maps.LatLng(data[0].lat, data[0].lng));
      map.setLevel(3);
    }} else if (userLoc) {{
      // 내 위치 모드: 내 위치 + 가까운 주차장들이 모두 보이도록 범위 조정
      map.setBounds(bounds);
    }} else if (data.length > 0) {{
      map.setBounds(bounds);
    }}

    if (!singleMode && !userLoc && typeof kakao.maps.MarkerClusterer !== 'undefined') {{
      var clusterer = new kakao.maps.MarkerClusterer({{
        map: map,
        averageCenter: true,
        minLevel: 6,
      }});
      clusterer.addMarkers(clusterMarkers);
    }}
  }});
</script>
"""

components.html(kakao_map_html, height=660, scrolling=False)

st.divider()

# =========================
# 📋 선택 결과 테이블
# =========================
with st.expander("📋 필터링 결과 표로 보기"):
    show_cols = [
        "pk_name", "pk_address", "fee_type", "basic_fee",
        "parking_space", "난이도등급", "최근접역명", "전기차충전소여부",
    ]
    if "distance_km" in filtered.columns:
        show_cols = ["distance_km"] + show_cols
    show_cols = [c for c in show_cols if c in filtered.columns]
    display_df = filtered[show_cols].rename(columns={"distance_km": "거리(km)"})
    if "거리(km)" in display_df.columns:
        display_df["거리(km)"] = display_df["거리(km)"].round(2)
    st.dataframe(display_df, use_container_width=True)