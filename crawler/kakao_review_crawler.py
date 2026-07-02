"""
kakao_review_crawler.py

[역할]
- 서울시 주차장 원본 데이터(coord_src == '카카오'인 행) 중 리뷰가 필요한 항목을
  카카오맵에서 검색해 별점/리뷰수/URL을 수집한다.

[동작 방식]
좌표 검색으로 지도를 해당 위치로 이동 ➡ 지도를 줌인해서 반경을 200~300m로 좁힘
➡ '현 지도 내 장소검색' 옵션을 켠 상태로 이름 검색 ➡ 검색 결과 중 이름 유사도가
가장 높은 항목을 매칭 ➡ 다음 행 검색에 영향 없도록 반경 제한 옵션을 다시 끔.
(카카오맵은 구글맵과 달리 좌표 중심 반경 검색 API가 없어서, 지도를 직접 확대해
반경을 흉내내는 방식을 사용한다.)
"""
import time      ## 1차 카카오API 크롤링
import re
import os
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from difflib import SequenceMatcher


# 좌표 검색 ㅡ 현재 지도 고정 ㅡ 반경 200~300m 줌인 ㅡ 검색 ㅡ 매칭 ㅡ 고정 해제
# 카카오는 구글과 달리 좌표 중심으로 특정 거리 검색이 안돼서 줌인 고정 해야함.



#  경로 설정

file_path   = "data/raw/crawler_parking_raw.csv"
output_path = "data/crawled/kakao_review.csv"

os.makedirs("data/crawled", exist_ok=True)

# =========================
# 1. 원본 파일 읽기
# =========================
print(f"📁 [{file_path}] 파일을 읽어옵니다...")

try:
    df = pd.read_csv(file_path, encoding='utf-8-sig')
except:
    df = pd.read_csv(file_path, encoding='cp949')

# 결과 컬럼 정의
new_cols = ['카카오맵_매칭된_주차장명', '카카오맵_유사도', '카카오맵_별점', '카카오맵_리뷰수', '카카오맵_URL', '카카오맵_후기_URL']
for col in new_cols:
    if col not in df.columns:
        df[col] = ""

print("🌐 브라우저를 실행합니다...")
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service)

print("\n🔍 [정밀 프로토콜 + 300m 반경 + 버스/화물 사전제외 + 본 작업 모드] 크롤링 시작")
print("=" * 80)

processed_count = 0

# [메인 루프] df의 각 행마다:
#   - coord_src가 '카카오'가 아니거나 버스/화물 전용 주차장이면 건너뛰기
#   - 1단계: 위경도로 카카오맵 검색 -> 해당 좌표로 지도 이동
#   - 지도 확대(줌인)로 검색 반경을 200~300m 수준으로 제한
#   - 2단계: '현 지도 내 장소검색' 옵션을 켜서 확대된 반경 안에서만 검색되게 함
#   - 3단계: 정제된 주차장 이름으로 실제 검색 실행
#   - 4단계: 검색 결과 중 이름 유사도가 가장 높은 항목을 골라 별점/리뷰수/URL을 df에 기록
#   - 5단계: 다음 행 검색에 영향 주지 않도록 '현 지도 내 장소검색' 옵션을 다시 끔
for index, row in df.iterrows():
    # Y열이 '카카오'인 항목만 타겟팅
    if str(row.get('coord_src', '')).strip() != '카카오':
        continue

    raw_name = str(row['pk_name'])
    
    # 🌟 버스 및 화물 전용 주차장 사전 제외
    if "버스" in raw_name or "화물" in raw_name:
        print(f"\n[⏭️ 제외] {raw_name} ➡️ 버스/화물 전용 주차장으로 판단되어 조건 제외 처리합니다.")
        df.at[index, '카카오맵_별점'] = "조건 불일치 제외"
        continue

    lat = str(row['latitude']).strip()
    lng = str(row['longitude']).strip()
    
    clean_name = re.sub(r'\(.*?\)', '', raw_name).replace(" ", "")
    if "주차" not in clean_name:
        clean_name += "주차장"
        
    print(f"\n[진행률: {processed_count + 1}번째 검색] 원본: {raw_name} ➡️ 타겟명: {clean_name}")

    try:
        driver.get("https://map.kakao.com/")
        
        search_box = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "search.keyword.query"))
        )
        driver.execute_script("arguments[0].click();", search_box)
        
        # ➡️ 1단계: 위경도 검색 (지도 이동)
        search_box.send_keys(Keys.CONTROL + "a")
        search_box.send_keys(Keys.BACKSPACE)
        search_box.send_keys(f"{lat}, {lng}")
        search_box.send_keys(Keys.RETURN)
        print(f"   📍 [1단계] 위경도 좌표 검색 완료 (지도 이동)")
        time.sleep(2.5) 
        
        # 🔥 300m 반경 줌인
        try:
            zoom_success = False
            zoom_selectors = [
                "button[title='확대']", 
                ".btn_zoom_in", 
                ".zoom_in", 
                "div.zoomControl button:nth-child(1)",
                ".ico_plus"
            ]
            
            for selector in zoom_selectors:
                btns = driver.find_elements(By.CSS_SELECTOR, selector)
                if btns and btns[0].is_displayed():
                    driver.execute_script("arguments[0].click();", btns[0])
                    time.sleep(0.5)
                    driver.execute_script("arguments[0].click();", btns[0])
                    print(f"   🔍 [반경 제한] 버튼({selector}) 클릭으로 지도를 확대했습니다.")
                    zoom_success = True
                    break
            
            if not zoom_success:
                print("   🔍 [반경 제한] 마우스 휠로 지도를 강제 확대합니다.")
                for _ in range(2):
                    driver.execute_script("""
                        var mapLayer = document.querySelector('.view_map') || document.body;
                        var wheelEvent = new WheelEvent('wheel', {
                            deltaY: -500, 
                            clientX: window.innerWidth / 2,
                            clientY: window.innerHeight / 2,
                            bubbles: true
                        });
                        mapLayer.dispatchEvent(wheelEvent);
                    """)
                    time.sleep(0.5)
                    
        except Exception as zoom_err:
            print(f"   ⚠️ [반경 제한 우회] 줌인 에러 패스: {zoom_err}")

        # ➡️ 2단계: '현 지도 내 장소검색' 활성화
        try:
            bound_label = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.XPATH, "//label[contains(text(), '현 지도 내 장소검색')]"))
            )
            checkbox_id = bound_label.get_attribute("for")
            bound_checkbox = driver.find_element(By.ID, checkbox_id)
            
            if not bound_checkbox.is_selected():
                driver.execute_script("arguments[0].click();", bound_label)
                print("   📍 [2단계] '현 지도 내 장소검색' 활성화 완료")
                time.sleep(1)
        except:
            print("   📍 [2단계] 장소검색 버튼 활성화 패스 (이미 켜져있음)")

        # ➡️ 3단계: 주차장 이름 최종 검색
        search_box = driver.find_element(By.ID, "search.keyword.query")
        driver.execute_script("arguments[0].click();", search_box)
        search_box.send_keys(Keys.CONTROL + "a")
        search_box.send_keys(Keys.BACKSPACE)
        search_box.send_keys(clean_name)
        search_box.send_keys(Keys.RETURN)
        print("   📍 [3단계] 정제된 이름으로 검색 실행 (300m 필터링 적용 중)")
        time.sleep(2.5) 
        
        # ➡️ 4단계: 매칭 및 데이터 추출
        search_results = driver.find_elements(By.CSS_SELECTOR, "li.PlaceItem.clickArea")
        
        if not search_results:
            print("   ❌ [검색 실패] 현재 300m 지도 반경 내에 해당 주차장이 없습니다.")
            df.at[index, '카카오맵_별점'] = "조건 불일치 제외"
        else:
            best_element = None
            best_title = ""
            max_ratio = 0.0

            for item in search_results:
                try:
                    title = item.find_element(By.CSS_SELECTOR, "a.link_name").text.strip()
                    compare_title = title.replace(" ", "")
                    ratio = SequenceMatcher(None, clean_name, compare_title).ratio()
                    
                    if ratio > max_ratio:
                        max_ratio = ratio
                        best_element = item
                        best_title = title
                except:
                    continue

            if not best_element or "주차" not in best_title:
                print(f"   ❌ [매칭 실패] 300m 이내 결과 중 주차 키워드 없음 (이름: {best_title})")
                df.at[index, '카카오맵_별점'] = "조건 불일치 제외"
            else:
                try:
                    k_star = best_element.find_element(By.CSS_SELECTOR, "em.num").text.strip()
                    if not k_star or k_star == "0.0": k_star = "평가 없음"
                except: k_star = "평가 없음"
                    
                k_star_count = "0"
                try:
                    rating_zone = best_element.find_element(By.CSS_SELECTOR, ".rating").text
                    match_star_count = re.search(r'([0-9,]+)건', rating_zone)
                    if match_star_count:
                        k_star_count = match_star_count.group(1).replace(',', '')
                except: k_star_count = "0"
                            
                try:
                    k_url = best_element.find_element(By.CSS_SELECTOR, "a.moreview").get_attribute("href")
                    k_review_url = "" if k_star_count in ("0", "") else k_url + "#review"
                except: 
                    k_url = "없음"
                    k_review_url = ""
                    
                sim_pct = f"{max_ratio * 100:.1f}%"
                print(f"   🟢 [매칭 성공] {best_title} ({sim_pct}) | 별점: {k_star} | 리뷰수: {k_star_count}개")
                
                df.at[index, '카카오맵_매칭된_주차장명'] = best_title
                df.at[index, '카카오맵_유사도'] = sim_pct
                df.at[index, '카카오맵_별점'] = k_star
                df.at[index, '카카오맵_리뷰수'] = k_star_count
                df.at[index, '카카오맵_URL'] = k_url
                df.at[index, '카카오맵_후기_URL'] = k_review_url

        # ➡️ 5단계: 검색 초기화
        try:
            bound_label = driver.find_element(By.XPATH, "//label[contains(text(), '현 지도 내 장소검색')]")
            checkbox_id = bound_label.get_attribute("for")
            bound_checkbox = driver.find_element(By.ID, checkbox_id)
            if bound_checkbox.is_selected():
                driver.execute_script("arguments[0].click();", bound_label)
                time.sleep(0.5)
        except: pass

    except Exception as e:
        print(f"   ❌ [시스템 오류] 에러 발생 (사유: {e})")
        df.at[index, '카카오맵_별점'] = "조건 불일치 제외"
        
    processed_count += 1

print("=" * 80)
print(f"✅ 크롤링 완료! 총 {processed_count}개 처리")
driver.quit()

# =========================
# 5. 최종 결과 저장
# =========================
df.to_csv(output_path, index=False, encoding='utf-8-sig')
print(f"\n🎉 완료! [{output_path}] 파일로 저장되었습니다.")