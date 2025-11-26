import streamlit as st
import pandas as pd
import requests
import json
import subprocess
import os
import time

# =========================================================
# [설정 구역] 본인 컴퓨터 환경에 맞게 수정 필수!
# =========================================================

# 1. API 키 (Gemini)
API_KEY = "구글의 API키를 입력하시오"

# 2. KNIME 실행 파일 경로 (.exe)
# 보통 C:\Program Files\KNIME\knime.exe 에 있습니다. 확인해보세요!
KNIME_EXE = r"C:\Users\user\AppData\Local\Programs\KNIME\knime.exe"

# 3. KNIME 워크플로우 경로
WORKFLOW_PATH = r"C:\Budget_Project\workflow"

# 4. 데이터 교환소 (Input/Output)
DATA_DIR = r"C:\Budget_Project\data"
INPUT_FILE = os.path.join(DATA_DIR, "input.csv")
OUTPUT_FILE = os.path.join(DATA_DIR, "output.csv")

# =========================================================
# [메인 코드]
# =========================================================
st.set_page_config(page_title="Data Pipeline Architecture", page_icon="🏭", layout="wide")

st.title("🏭 Automated Data Pipeline")
st.markdown("""
**System Architecture:**
1. 📂 **Upload** (Streamlit) → 2. 💾 **Save** (Local) → 3. ⚙️ **ETL** (KNIME Batch) → 4. 🤖 **AI Analysis** (Gemini)
""")
st.divider()

col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("1️⃣ 데이터 업로드")
    st.info("CSV 파일을 업로드하면 파이프라인이 시작됩니다.")
    uploaded_file = st.file_uploader("가계부 CSV 파일", type="csv")
    
    # 예산 입력
    salary = st.number_input("이번 달 예산 (원)", value=500000, step=10000)

with col2:
    st.subheader("2️⃣ 파이프라인 모니터링")
    
    if uploaded_file:
        # ---------------------------------------------------------
        # Step 1: Python이 파일을 input.csv로 저장
        # ---------------------------------------------------------
        if not os.path.exists(DATA_DIR):
            os.makedirs(DATA_DIR)
            
        with open(INPUT_FILE, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        st.success(f"✅ [Python] 파일 저장 완료: {INPUT_FILE}")
        
        # ---------------------------------------------------------
        # Step 2: KNIME 배치 모드 실행
        # ---------------------------------------------------------
       # ---------------------------------------------------------
        # Step 2: KNIME 배치 모드 실행 (무적 버전)
        # ---------------------------------------------------------
        if st.button("⚙️ KNIME ETL 엔진 가동 (전처리)", type="primary"):
            
            progress_text = st.empty()
            progress_bar = st.progress(0)
            
            progress_text.text("⏳ KNIME 엔진 가동 중... (로그 해석 없이 강제 실행)")
            progress_bar.progress(10)
            
            cmd = [
                KNIME_EXE,
                "-nosplash",
                "-application", "org.knime.product.KNIME_BATCH_APPLICATION",
                "-reset",
                f"-workflowDir={WORKFLOW_PATH}"
            ]
            
            start_time = time.time()
            
            try:
                # [핵심 변경] text=True, encoding 다 뺐습니다.
                # capture_output=False로 하면 로그를 아예 안 읽습니다. (에러 원천 봉쇄)
                result = subprocess.run(cmd, capture_output=False, shell=True)
                
                end_time = time.time()
                duration = round(end_time - start_time, 2)
                progress_bar.progress(100)
                
                # returncode가 0이면 성공, 아니면 실패
                if result.returncode == 0:
                    progress_text.success(f"✅ [KNIME] 전처리 완료! ({duration}초 소요)")
                    
                    # ---------------------------------------------------------
                    # Step 3: 결과물(output.csv) 읽기 및 AI 분석
                    # ---------------------------------------------------------
                    if os.path.exists(OUTPUT_FILE):
                        # CSV 읽을 때도 utf-8 안 되면 cp949로 읽게 안전장치 추가
                        try:
                            processed_df = pd.read_csv(OUTPUT_FILE, encoding='utf-8')
                        except:
                            processed_df = pd.read_csv(OUTPUT_FILE, encoding='cp949')
                        
                        st.write("▼ KNIME이 처리한 데이터")
                        st.dataframe(processed_df, use_container_width=True)
                        
                        st.divider()
                        st.subheader("3️⃣ Gemini AI 분석")
                        
                        with st.spinner("Gemini가 데이터 분석 중..."):
                            expenses_list = processed_df.to_dict(orient="records")
                            api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"
                            
                            prompt = f"""
                            [데이터]
                            예산: {salary}원
                            지출내역: {json.dumps(expenses_list, ensure_ascii=False)}
                            
                            [요청]
                            위 데이터를 분석해서 마크다운 보고서를 써줘.
                            1. 📊 요약 (총지출, 잔액)
                            2. 🍰 소비 패턴 분석
                            3. 💡 조언 및 추천 예산
                            """
                            
                            payload = {"contents": [{"parts": [{"text": prompt}]}]}
                            headers = {"Content-Type": "application/json"}
                            
                            res = requests.post(api_url, headers=headers, data=json.dumps(payload))
                            
                            if res.status_code == 200:
                                st.markdown(res.json()['candidates'][0]['content']['parts'][0]['text'])
                            else:
                                st.error(f"API Error: {res.status_code}")
                    else:
                        st.error("❌ 오류: KNIME이 output.csv를 만들지 못했습니다. 경로를 확인하세요.")
                        
                else:
                    st.error(f"❌ KNIME 실행 실패! (코드: {result.returncode})")
                    st.write("KNIME 워크플로우 경로가 정확한지 다시 확인해주세요.")
                        
            except Exception as e:
                st.error(f"시스템 오류: {e}")