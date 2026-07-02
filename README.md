# 🛻 서울시 스마트 공영주차장 정보 시스템 1차 프로젝트

🔗 [![GitHub](https://img.shields.io/badge/GitHub-Repository-black?logo=github)](https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN34-1st-6Team)

<br>
<br>

## 🙂팀 소개 (필수)


<table>
<tr>
    <th width="100">이름</th>
    <th width="320">담당</th>
    <th width="180">GitHub</th>
</tr>

<tr>
    <td>최성욱</td>
    <td>
        🟢 Streamlit<br>
        🔵 API<br>
        🟠 DB<br>
        🟣 Preprocessing<br>
        🟤 ReadMe
    </td>
    <td align="center">
    <a href="https://github.com/Overlay1010">
        <img src="https://img.shields.io/badge/Overlay1010-181717?style=for-the-badge&logo=github&logoColor=white"/>
    </a>
    </td>
</tr>

<tr>
    <td>임형준</td>
    <td>
        🟢 Streamlit<br>
        🔵 API<br>
        🟠 DB<br>
        🟣 Preprocessing<br>
        🟤 ReadMe
    </td>
    <td align="center">
    <a href="https://github.com/HyeongJjun">
        <img src="https://img.shields.io/badge/HyeongJjun-181717?style=for-the-badge&logo=github&logoColor=white"/>
    </a>
    </td>
</tr>

<tr>
    <td>최인영</td>
    <td>
        🔵 API<br>
        🟠 DB<br>
        🟣 Preprocessing<br>
        🟤 ReadMe
    </td>
    <td align="center">
    <a href="https://github.com/inyoung9629">
        <img src="https://img.shields.io/badge/inyoung9629-181717?style=for-the-badge&logo=github&logoColor=white"/>
    </a>
    </td>
</tr>

<tr>
    <td>홍지윤</td>
    <td>
        🔵 API<br>
        🟠 DB<br>
        🟣 Preprocessing<br>
        🟤 ReadMe
    </td>
    <td align="center">
    <a href="https://github.com/JiYoon241111">
        <img src="https://img.shields.io/badge/JiYoon241111-181717?style=for-the-badge&logo=github&logoColor=white"/>
    </a>
    </td>
</tr>

</table>

<br>
<br>


## 📄프로젝트 개요

> ### 🆔 **프로젝트 명**
  > 서울시 공영·사영 주차장 통합 정보 서비스


  >### 🖐🏻 **프로젝트 소개**
 >**공공데이터 API**와 **지도 리뷰 데이터**를 활용하여  
 >서울시 **사영·공영 주차장 정보**, **리뷰**, **혼잡도**,  
 >**전기차 충전 여부** 등을 제공하는 웹 서비스입니다.


  >### 📝 **프로젝트 필요성(배경)**
>서울시 주차장 정보는 여러 사이트에 분산되어 있어
>사용자가 요금, 혼잡도, 리뷰 등을 한 번에 비교하기 어렵습니다.



  >### **🎯프로젝트 목표**
  >주차장 검색부터 요금, 혼잡도, 리뷰, 전기차 충전 여부까지
>한 화면에서 확인할 수 있는 통합 주차 정보 서비스를 제공합니다.

<br>
<br>



## ✨ 주요 기능
- 검색
- 지도
- 리뷰 분석
- 혼잡도 분석
<br>
<br>

## ⚒️ 사용 기술

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Requests](https://img.shields.io/badge/Requests-2C5BB4?style=for-the-badge)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![Selenium](https://img.shields.io/badge/Selenium-43B02A?style=for-the-badge&logo=selenium&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)


<br>
<br>

## 🌳 프로젝트 구조

```text
📁 database/
├── connection.py                # DB 연결
├── create_table.py              # 테이블 생성
├── create_review_table.py       # 리뷰 테이블 생성
├── create_user_review_table.py  # 사용자 리뷰 테이블 생성
├── insert_api.py                # API 데이터 저장
├── insert_review.py             # 크롤링 리뷰 저장
├── insert_user_review.py        # 사용자 리뷰 저장
├── select_data.py               # 주차장 조회
├── select_data_test.py          # 테스트 조회
└── select_review.py             # 리뷰 조회
```

</details>
<br>
<br>

## 📅 WBS (Work Breakdown Structure)

| 기간 | 작업 내용 | 담당 | 상태 |
|------|----------|------|------|
| 06/16 ~ 06/18 | 프로젝트 기획 및 주제 선정 | 전원 | ✅ |
| 06/19 ~ 06/21 | 공공데이터 API 분석 | API | ✅ |
| 06/20 ~ 06/22 | DB 설계 및 테이블 생성 | DB | ✅ |
| 06/22 ~ 06/24 | 리뷰 크롤링 및 전처리 | Preprocessing | ✅ |
| 06/24 ~ 06/27 | Streamlit 화면 구현 | Streamlit | ✅ |
| 06/27 ~ 06/29 | 리뷰 분석 기능 구현 | Streamlit / API | ✅ |
| 06/29 ~ 07/01 | UI 개선 및 기능 통합 | 전원 | ✅ |
| 07/01 ~ 07/02 | 테스트 및 README 작성 | 전원 | ✅ |

<br>
<br>

## 📋 요구사항 명세서

| ID | 기능 | 설명 | 우선순위 | 구현 |
|----|------|------|:------:|:----:|
| FR-01 | 주차장 검색 | 이름, 주소, 지하철역으로 검색 | ⭐⭐⭐ | ✅ |
| FR-02 | 주차장 목록 조회 | 검색 결과 목록 표시 | ⭐⭐⭐ | ✅ |
| FR-03 | 지도 표시 | 검색 결과를 지도에 표시 | ⭐⭐⭐ | ✅ |
| FR-04 | 상세 정보 조회 | 요금, 주차면수, 운영시간 조회 | ⭐⭐⭐ | ✅ |
| FR-05 | 리뷰 조회 | 카카오맵 리뷰 페이지 연결 | ⭐⭐⭐ | ✅ |
| FR-06 | 리뷰 분석 | 평점, 리뷰수, 요약 표시 | ⭐⭐⭐ | ✅ |
| FR-07 | 전기차 충전 여부 | 충전기 설치 여부 표시 | ⭐⭐ | ✅ |
| FR-08 | 혼잡도 분석 | 리뷰 기반 혼잡도 제공 | ⭐⭐ | ✅ |
| FR-09 | 차량 제한 조회 | 차량번호 끝자리 조회 | ⭐ | ✅ |


<br>
<br>


## 🖇️ERD

<img width="1180" height="832" alt="erd" src="https://github.com/user-attachments/assets/7c3b5507-5401-4371-864c-72782b12852b" />

![ERD](image/erd.png)

<br>
<br>



## 📋 주요 프로시저

```mermaid
flowchart TD

A[검색어 입력] --> B[주차장 검색]

B --> C[MySQL 조회]

C --> D[검색 결과 출력]

D --> E[지도 보기]

D --> F[주차장 선택]

F --> G[리뷰 정보 조회]

G --> H[평점 / 리뷰수 조회]

H --> I[리뷰 분석 페이지]
```





<br>
<br>

## 🚀 실행 순서

```text
git clone
  ↓
가상환경 생성
  ↓
가상환경 실행
  ↓
requirements.txt 설치
  ↓
.env 설정
  ↓
DB 생성
  ↓
공공데이터 수집
  ↓
리뷰 크롤링
  ↓
전처리
  ↓
Streamlit 실행
```
<br>
<br>



## 📸 실행 화면

<img width="1906" height="897" alt="project_screenshot" src="https://github.com/user-attachments/assets/5ca19c58-9fca-4321-a4a1-0a1014a51d23" />

![홈화면](project_screenshot.png)
<br>
<br>

## 수행결과(테스트 및 시연 페이지, 캡처본)

<img width="1906" height="897" alt="project_screenshot" src="https://github.com/user-attachments/assets/5ca19c58-9fca-4321-a4a1-0a1014a51d23" />

![홈화면](project_screenshot.png)
실행 gif 넣을 예정
<br><br>

## 💭 프로젝트 회고

> "기능 구현보다 팀원들과 협업하며 Git과 프로젝트 구조를 함께 맞춰가는 과정이 가장 큰 배움이었습니다."



====================================================================================================


# :red_car: 서울시 스마트 공영주차장 정보 시스템

# :technologist: 팀원 소개

---
| <img src="이미지주소1" width="100"> | <img src="이미지주소2" width="100"> | <img src="이미지주소3" width="100"> | <img src="이미지주소4" width="100"> |
| :---: | :---: | :---: | :---: |
| 이름1 | 이름2 | 이름3 | 이름4 |
| **이름1** | **이름2** | **이름3** | **이름4** |
| 역할 | 역할 | 역할 | 역할 |
---

# :pushpin: 프로젝트 개요


---

---

# :pushpin: 프로젝트 내용

---

---

# 📂 프로젝트 구조

---
## :tools: 사용 기술

- <img src="https://github.com/inyoung9629/inyoung9629/blob/main/%7B5416267B-5710-4875-BD4D-1DF19AE94CBF%7D.png?raw=true" width="60"> Python
- <img src="https://github.com/inyoung9629/inyoung9629/blob/main/%7BBD7E32A6-C7C0-40CD-BC43-B2C07017FEE1%7D.png?raw=true" width="60"> Requests
- <img src="https://github.com/inyoung9629/inyoung9629/blob/main/%7B088FD27D-479E-45C4-8554-240C8764482C%7D.png?raw=true" width="60">  Pandas
- <img src="https://github.com/inyoung9629/inyoung9629/blob/main/%7B56203A47-0A7F-4F5F-8F92-4040553B7056%7D.png?raw=true" width="60"> Selenium
- <img src="https://github.com/inyoung9629/inyoung9629/blob/main/%7BF7C80DFD-0EF7-4FA1-8376-3B2E4F4584BE%7D.png?raw=true" width="60"> MySQL
- <img src="https://github.com/inyoung9629/inyoung9629/blob/main/%7B408B77D5-4947-4038-A829-3034E68929ED%7D.png?raw=true" width="60"> SQLAlchemy
- <img src="https://github.com/inyoung9629/inyoung9629/blob/main/%7B75129C7A-A1B2-4FDF-85DB-385EE01D79A8%7D.png?raw=true" width="60"> Streamlit
- <img src="https://github.com/inyoung9629/inyoung9629/blob/main/%7B9CD83580-AB95-4175-A43C-5D991866B26C%7D.png?raw=true" width="60"> Javascripts

## 데이터베이스(ERD)

## 프로젝트 설계
---

# 수행 결과
---
---

# 팀원 회고
---
```
---
```
