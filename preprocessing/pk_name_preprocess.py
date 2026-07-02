"""
preprocessing/pk_name_preprocess.py

[역할]
- parking 테이블의 pk_name 값을 파이썬으로 정제
  1) 괄호와 괄호 안 내용 제거   예: '마장동(건물) 공영주차장(구)' -> '마장동 공영주차장'
  2) 연속 공백을 한 칸으로 정리
  3) 끝에 '주차장'이 없으면 붙여줌   예: '압구정 428' -> '압구정 428 주차장'

[실행]
python preprocessing/pk_name_preprocess.py
"""

import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import re
import pymysql
from config import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME

BATCH = 500  # UPDATE 쿼리를 한 번에 몇 건씩 묶어서 실행할지


def get_connection():
    """config.py에 설정된 DB 접속 정보로 MySQL 커넥션을 만들어 반환한다."""
    return pymysql.connect(
        host=DB_HOST, port=DB_PORT,
        user=DB_USER, password=DB_PASSWORD,
        db=DB_NAME, charset="utf8mb4",
        autocommit=False,
    )


def clean_name(name: str) -> str:
    """괄호 제거 + 공백 정리 + '주차장' 없으면 붙이기"""
    if not name:
        return name

    # 1) 괄호와 그 안 내용 제거
    cleaned = re.sub(r"\([^)]*\)", "", name)

    # 2) 연속 공백 -> 한 칸, 앞뒤 공백 제거
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # 3) '주차장'으로 안 끝나면 붙이기
    if cleaned and not cleaned.endswith("주차장"):
        cleaned = f"{cleaned} 주차장"

    return cleaned


def main():
    print("=" * 55)
    print("parking.pk_name 정제 (괄호 제거 + 주차장 접미사)")
    print("=" * 55)

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT pk_code, pk_name FROM parking")
            rows = cur.fetchall()

        print(f"전체 대상: {len(rows):,}건")

        updates = []
        for pk_code, pk_name in rows:
            new_name = clean_name(pk_name)
            if new_name != pk_name:
                updates.append({"pk_code": pk_code, "pk_name": new_name})

        print(f"변경이 필요한 행: {len(updates):,}건")

        if not updates:
            print("변경할 데이터가 없습니다.")
            return

        # 변경 예시 몇 개 미리 보여주기
        print("\n--- 변경 예시 (최대 10건) ---")
        for u in updates[:10]:
            print(f"  {u['pk_code']}: {u['pk_name']}")

        sql = "UPDATE parking SET pk_name = %(pk_name)s WHERE pk_code = %(pk_code)s"

        with conn.cursor() as cur:
            total = len(updates)
            for i in range(0, total, BATCH):
                batch = updates[i:i + BATCH]
                cur.executemany(sql, batch)
                conn.commit()
                done = min(i + BATCH, total)
                print(f"\r  진행 {done:,}/{total:,}", end="", flush=True)

        print(f"\n✅ 완료: {len(updates):,}건 업데이트")

    except Exception as e:
        conn.rollback()
        print(f"\n❌ 오류: {e}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()