"""
match_ev_parking.py

[역할]
- 주차장 데이터(parking_raw.csv)와 전기차 충전소 원본 데이터(ev_charge_yn*.csv)를
  이름/주소 유사도 + 좌표 거리 기반 점수로 매칭해 parking_ev_matches.csv를 만든다.
  (api/ev_api.py, preprocessing/ev_charge_match.py와는 별도의, 좀 더 느슨한 기준으로
  매칭 후보를 찾아보는 유틸리티. 다른 EV 관련 파이프라인은 건드리지 않는다.)

[매칭 점수 구성 요약] (find_best_match 참고)
- 주소 유사도(45%) + 주소 키워드 겹침(22%) + 이름 유사도(20%) + 이름 키워드 겹침(8%)
- 같은 구(district)면 +0.05, 이름이 서로 부분 문자열이면 +0.12
- 좌표가 둘 다 있으면 거리에 따라 +0.03~+0.10 가산
- 최종 점수가 임계값(0.50 내외) 이상이면 매칭으로 인정

[출력]
- data/processed/parking_ev_matches.csv

[실행]
python utils/match_ev_parking.py
"""

import csv
import re
from difflib import SequenceMatcher
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PARKING_PATH = ROOT / "data" / "raw" / "parking_raw.csv"
EV_PATHS = [
    ROOT / "data" / "raw" / "ev_charge_yn.csv",
    ROOT / "data" / "raw" / "ev_charge_yn(2).csv",
]
OUTPUT_PATH = ROOT / "data" / "processed" / "parking_ev_matches.csv"

SPACE_RE = re.compile(r"\s+")
PUNCT_RE = re.compile(r"[()\[\],.\-]")
TOKEN_RE = re.compile(r"[\s,()\[\].\-]+")
DISTRICT_RE = re.compile(r"([가-힣]+구)")

COMMON_TOKENS = {
    "서울특별시",
    "서울시",
    "서울",
    "특별시",
    "광역시",
    "주차장",
    "공영주차장",
    "공영",
    "주민센터",
    "센터",
    "앞",
    "건물",
    "구",
    "시",
    "동",
}


def normalize(text: str) -> str:
    """공백/괄호/특수문자를 제거하고 소문자로 통일해 비교하기 쉬운 문자열로 만든다."""
    if not text:
        return ""
    return PUNCT_RE.sub("", SPACE_RE.sub("", text)).lower()


def tokenize(text: str):
    """문자열을 공백/기호 기준으로 쪼갠 뒤, '주차장'/'센터' 같은 흔한 단어(COMMON_TOKENS)는
    제외하고 의미 있는 단어 토큰만 리스트로 반환한다."""
    if not text:
        return []
    return [token for token in TOKEN_RE.split(text) if token and token not in COMMON_TOKENS]


def district(text: str) -> str:
    """주소 문자열에서 '~구' 형태(예: 강서구)를 정규식으로 찾아 반환한다. 없으면 빈 문자열."""
    if not text:
        return ""
    match = DISTRICT_RE.search(text)
    return match.group(1) if match else ""


def similarity(a: str, b: str) -> float:
    """두 문자열을 normalize()한 뒤 SequenceMatcher로 유사도(0~1)를 계산한다."""
    na = normalize(a)
    nb = normalize(b)
    if not na or not nb:
        return 0.0
    return SequenceMatcher(None, na, nb).ratio()


def keyword_overlap(a: str, b: str) -> float:
    """두 문자열을 tokenize()한 뒤, 겹치는 단어 비율(자카드 유사도 방식)을 계산한다."""
    ta = set(tokenize(a))
    tb = set(tokenize(b))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / max(len(ta), len(tb))


def load_rows(path: Path):
    """CSV 파일 하나를 읽어 딕셔너리 리스트(csv.DictReader 결과)로 반환한다."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_ev_rows():
    """EV_PATHS에 정의된 전기차 충전소 CSV 파일들을 존재하는 것만 모두 읽어 하나로 합친다."""
    rows = []
    for path in EV_PATHS:
        if path.exists():
            rows.extend(load_rows(path))
    return rows


def dedupe_ev_rows(rows):
    """충전소 이름+주소를 정규화한 값을 키로 삼아 중복 행을 제거한다."""
    seen = set()
    unique = []
    for row in rows:
        name = row.get("statNm") or row.get("충전소") or ""
        addr = row.get("addr") or row.get("주소") or ""
        key = (normalize(name), normalize(addr))
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)
    return unique


def find_best_match(parking_row, ev_rows):
    """주차장 한 행(parking_row)에 대해 모든 충전소(ev_rows) 중 가장 점수가 높은
    후보를 찾는다. 점수는 주소/이름 유사도, 키워드 겹침, 같은 구 여부, 이름 부분일치,
    좌표 거리를 가중합해서 계산하며, 임계값을 넘는 최고 점수 후보만 매칭으로 인정한다.
    반환값: (매칭된 충전소 행 또는 None, 점수, 매칭 근거 문자열)"""
    p_name = parking_row.get("pk_name", "")
    p_addr = parking_row.get("pk_address", "")
    p_lat = parking_row.get("latitude", "")
    p_lng = parking_row.get("longitude", "")
    p_district = district(p_addr)

    best_row = None
    best_score = 0.0
    best_reason = ""

    for ev in ev_rows:
        e_name = ev.get("statNm") or ev.get("충전소") or ""
        e_addr = ev.get("addr") or ev.get("주소") or ""
        e_lat = ev.get("lat") or ev.get("latitude") or ""
        e_lng = ev.get("lng") or ev.get("longitude") or ""
        e_district = district(e_addr)

        name_sim = similarity(p_name, e_name)
        addr_sim = similarity(p_addr, e_addr)
        name_kw = keyword_overlap(p_name, e_name)
        addr_kw = keyword_overlap(p_addr, e_addr)

        # More permissive than the previous pass, but still favors address agreement.
        score = (
            addr_sim * 0.45
            + addr_kw * 0.22
            + name_sim * 0.20
            + name_kw * 0.08
        )

        if p_district and p_district == e_district:
            score += 0.05

        p_norm = normalize(p_name)
        e_norm = normalize(e_name)
        if p_norm and e_norm and (p_norm in e_norm or e_norm in p_norm):
            score += 0.12

        if p_lat and p_lng and e_lat and e_lng:
            try:
                lat_diff = abs(float(p_lat) - float(e_lat))
                lng_diff = abs(float(p_lng) - float(e_lng))
                geo_gap = (lat_diff ** 2 + lng_diff ** 2) ** 0.5
                if geo_gap < 0.01:
                    score += 0.10
                elif geo_gap < 0.03:
                    score += 0.06
                elif geo_gap < 0.05:
                    score += 0.03
            except ValueError:
                pass

        if score > best_score:
            best_score = score
            best_row = ev
            if p_norm and e_norm and (p_norm in e_norm or e_norm in p_norm):
                best_reason = "substring"
            elif addr_sim >= 0.55:
                best_reason = "address_similarity"
            else:
                best_reason = "similarity"

    # Loose threshold to capture more likely matches.
    if best_row and (
        best_score >= 0.50
        or (best_reason == "substring" and best_score >= 0.45)
        or (best_reason == "address_similarity" and best_score >= 0.48)
    ):
        return best_row, round(best_score, 3), best_reason

    return None, 0.0, ""


def find_matches():
    """전체 흐름을 실행한다: 주차장/충전소 CSV를 읽고, 충전소는 중복 제거한 뒤
    주차장 행마다 find_best_match()로 가장 유력한 충전소를 찾아 매칭 결과를 만들고,
    parking_ev_matches.csv로 저장한다."""
    parking_rows = load_rows(PARKING_PATH)
    ev_rows = dedupe_ev_rows(load_ev_rows())

    matches = []
    for parking in parking_rows:
        ev, score, reason = find_best_match(parking, ev_rows)
        if not ev:
            continue

        matches.append(
            {
                "주차장명": parking.get("pk_name", ""),
                "충전소": ev.get("statNm") or ev.get("충전소") or "",
                "매칭점수": score,
                "매칭방식": reason,
                "주차장주소": parking.get("pk_address", ""),
                "충전소주소": ev.get("addr") or ev.get("주소") or "",
                "데이터": "EV충전소",
            }
        )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "주차장명",
                "충전소",
                "매칭점수",
                "매칭방식",
                "주차장주소",
                "충전소주소",
                "데이터",
            ],
        )
        writer.writeheader()
        writer.writerows(matches)

    return matches


if __name__ == "__main__":
    matches = find_matches()
    print(f"매칭 개수: {len(matches)}")
    for row in matches[:20]:
        print(row)
    print(f"저장 위치: {OUTPUT_PATH}")
