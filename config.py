"""
config.py

[역할]
- 프로젝트 설정 관리

[내용]
1. DB 정보
2. API 정보
3. 파일 경로 설정
"""



import os
from dotenv import load_dotenv

load_dotenv()

# DB 설정
# .env에 값이 있으면 그걸 쓰고, 없으면 뒤에 적힌 기본값을 사용한다 (os.getenv(키, 기본값)).
DB_HOST     = os.getenv("DB_HOST",     "localhost")       # MySQL 서버 주소
DB_PORT     = int(os.getenv("DB_PORT", "3306"))            # MySQL 포트 (기본 3306)
DB_USER     = os.getenv("DB_USER",     "root")              # DB 접속 계정
DB_PASSWORD = os.getenv("DB_PASSWORD", "1234")              # DB 접속 비밀번호
DB_NAME     = os.getenv("DB_NAME",     "parking_project")   # 사용할 데이터베이스(스키마) 이름

# API 키
# database/insert_api.py, api/*.py, preprocessing/*.py 등 데이터 수집·적재 스크립트에서 사용
SEOUL_GENERAL_KEY  = os.getenv("SEOUL_GENERAL_KEY",  "")   # 서울시 공공데이터 - 주차장 기본정보(GetParkInfo) 조회용 인증키
SEOUL_REALTIME_KEY = os.getenv("SEOUL_REALTIME_KEY", "")   # 서울시 공공데이터 - 실시간 주차 현황 조회용 인증키
KAKAO_API_KEY      = os.getenv("KAKAO_API_KEY",      "")  # 카카오 로컬/지도 API 키 (주소<->좌표 변환, 카카오맵 표시 등)
EN_CHARGE_YN_KEY   = os.getenv("EN_CHARGE_YN_KEY", "")  # 전기차 충전소 공공데이터 API 인증키 (api/ev_api.py)