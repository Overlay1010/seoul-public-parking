"""
connection.py

[역할]
- MySQL(DB) 연결 설정

[기능]
1. DB 연결 생성
2. cursor 관리
3. 재사용 가능한 connection 객체 제공
"""
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mysql.connector

def get_connection():
    """MySQL 커넥션을 새로 만들어 반환한다. (database/*.py, streamlit/* 여러 곳에서
    공통으로 사용하는 DB 접속 함수. 호출한 쪽에서 사용 후 close()를 책임진다.)"""
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="1234",
        database="parking_project"
    )