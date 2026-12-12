# SEOUL METRO INSIGHT
서울시 지하철호선별 역별 승하차 인원 데이터(2026-09~11)를 분석하는 Streamlit 앱.

## 실행 (Windows / macOS)
프로젝트 폴더에서 터미널을 열고:
```
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## 배포
GitHub 새 저장소에 app.py, analysis_core.py, requirements.txt, README.md, data 폴더를 업로드한 후 https://share.streamlit.io/ 에서 GitHub 저장소와 main 브랜치, app.py를 지정하여 배포.

## 분석 범위
역 단위는 원본 노선+역명. 9호선 구간은 노선 집계에서 합산. 1~9호선 옵션은 원본 분류만 포함. 주말=토·일. 실제 혼잡도가 아니라 승하차 집계 및 상대적 집중도. 예측은 최근 4주 동일 요일 평균, 과거 각 날짜에 대해 이전 관측만 사용하여 오차 산출.

출처: https://data.seoul.go.kr/dataList/OA-12914/F/1/datasetView.do
