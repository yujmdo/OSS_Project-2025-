import streamlit as st
import pandas as pd
import requests
import json
import subprocess
import os
import time
import base64 # 인코딩용

# =========================================================
# [설정] 경로 및 API 키 (수정 필수)
# =========================================================
API_KEY = "구글의 API 키를 입력하시오!"
KNIME_EXE = r"C:\Users\user\AppData\Local\Programs\KNIME\knime.exe"
WORKFLOW_PATH = r"C:\Budget_Project\workflow"
DATA_DIR = r"C:\Budget_Project\data"
INPUT_FILE = os.path.join(DATA_DIR, "input.csv")
OUTPUT_FILE = os.path.join(DATA_DIR, "output.csv")

# =========================================================
# [함수] 금액 한글 변환
# =========================================================
def format_korean_currency(amount):
    if amount >= 100000000:
        return f"{amount // 100000000}억 {(amount % 100000000) // 10000}만원"
    elif amount >= 10000:
        return f"{amount // 10000}만 {amount % 10000}원"
    return f"{amount}원"

# =========================================================
# [디자인] 토스 스타일 CSS
# =========================================================
st.set_page_config(page_title="Budget Analysis", layout="wide")

st.markdown("""
<style>
    @import url("https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.8/dist/web/static/pretendard.css");
    html, body, [class*="css"] { font-family: 'Pretendard', sans-serif !important; }
    .stApp { background-color: #F2F4F6; }
    @keyframes fadeInUp { from { opacity: 0; transform: translate3d(0, 30px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
    .block-container { animation: fadeInUp 0.6s cubic-bezier(0.2, 0.8, 0.2, 1) both; padding-top: 3rem; padding-bottom: 3rem; }
    
    h1, h2, h3, p, .stMarkdown { text-align: center !important; }

    div[data-testid="stMetric"], div[data-testid="stExpander"] {
        background-color: #FFFFFF; border: none; border-radius: 24px;
        padding: 24px; box-shadow: 0 4px 20px rgba(0, 0, 0, 0.02);
        text-align: center;
    }
    div[data-testid="stMetricLabel"] { justify-content: center; width: 100%; font-size: 15px; color: #4E5968; }
    div[data-testid="stMetricValue"] { justify-content: center; width: 100%; font-size: 26px; color: #191F28; font-weight: 700; }
    div[data-testid="stMetricDelta"] { justify-content: center; width: 100%; font-size: 15px; color: #3182F6; }

    div[data-testid="stFileUploader"] {
        text-align: center; background-color: #FFFFFF; border-radius: 24px;
        border: 1px dashed #D1D6DB; padding: 20px;
    }
    div.stButton > button {
        width: 100%; height: 56px; border-radius: 16px;
        background-color: #3182F6; color: white; font-size: 17px; font-weight: 700; border: none;
        transition: all 0.2s ease-in-out; margin: 0 auto; display: block;
    }
    div.stButton > button:hover {
        background-color: #1B64DA; transform: scale(1.01);
    }
    .stTabs [data-baseweb="tab-list"] { justify-content: center; }
    .stCaption { color: #8B95A1 !important; font-size: 14px; margin-top: -10px; margin-bottom: 10px; }
</style>
""", unsafe_allow_html=True)

# =========================================================
# [메인 UI]
# =========================================================

st.title("오쓰!")
st.markdown("금융 생활의 시작")
st.markdown("---")

col_left, col_right = st.columns([1, 2], gap="large")

# ---------------------------------------------------------
# [왼쪽] 예산 설정 (PDF 다운로드 추가)
# ---------------------------------------------------------
with col_left:
    st.subheader("예산 계획")
    
    with st.container():
        # 1. 총 수입
        income_str = st.text_input("💰 이번 달 총 수입", value="500,000")
        try: income = int(income_str.replace(",", ""))
        except: income = 0
        if income > 0: st.caption(f"👉 {format_korean_currency(income)}")
        
        # 2. 저축 목표
        savings_str = st.text_input("🏦 저축 목표 금액", value="100,000")
        try: savings = int(savings_str.replace(",", ""))
        except: savings = 0
        if savings > 0: st.caption(f"👉 {format_korean_currency(savings)}")
        
        # 3. 고정 지출
        fixed_str = st.text_input("📉 고정 지출 (월세, 통신비 등)", value="50,000")
        try: fixed = int(fixed_str.replace(",", ""))
        except: fixed = 0
        if fixed > 0: st.caption(f"👉 {format_korean_currency(fixed)}")
        
        # 계산 로직
        real_budget = income - savings - fixed
        
        st.markdown("---")
        
        # 결과 보여주기
        if real_budget > 0:
            korean_unit = format_korean_currency(real_budget)
            st.metric(label="실질 가용 예산 (쓸 수 있는 돈)", value=f"{real_budget:,}", delta=korean_unit)
        else:
            st.metric(label="실질 가용 예산", value="0", delta="잔고 부족 ㅠㅠ")
    
    # [NEW] PDF 다운로드 구역 (세션 상태에 결과가 있을 때만 표시)
    if 'ai_result' in st.session_state and st.session_state.ai_result:
        st.markdown("<br>", unsafe_allow_html=True) # 여백
        
        # HTML 보고서 생성
        report_html = f"""
        <div style="font-family: 'Pretendard', sans-serif; padding: 40px; background-color: #fff; border-radius: 20px; border: 1px solid #ddd;">
            <h1 style="color: #3182F6; text-align: center;">💳 AI 자산 관리 리포트</h1>
            <hr style="border: 0; border-top: 1px solid #eee; margin: 20px 0;">
            <div style="background: #f9f9f9; padding: 20px; border-radius: 10px; margin-bottom: 30px;">
                <p><strong>💰 총 수입:</strong> {income:,}원</p>
                <p><strong>🏦 저축 목표:</strong> {savings:,}원</p>
                <p><strong>📉 고정 지출:</strong> {fixed:,}원</p>
                <h3 style="color: #333;">👉 실질 가용 예산: {real_budget:,}원</h3>
            </div>
            <div style="line-height: 1.6; color: #333;">
                {st.session_state.ai_result.replace('\n', '<br>')}
            </div>
            <hr style="margin-top: 40px;">
            <p style="text-align: center; color: #888; font-size: 12px;">Generated by 오쓰! (Oss)</p>
        </div>
        """
        # 다운로드 버튼 생성 (HTML 파일로 다운)
        b64 = base64.b64encode(report_html.encode('utf-8')).decode()
        href = f'<a href="data:file/html;base64,{b64}" download="AI_Report.html" style="text-decoration:none;">' \
               f'<button style="width:100%; height:50px; background:#4E5968; color:white; border:none; border-radius:12px; font-weight:700; cursor:pointer;">' \
               f'📄 분석 결과 저장하기 (HTML)</button></a>'
        st.markdown(href, unsafe_allow_html=True)
        st.caption("클릭하면 분석 보고서가 파일로 저장됩니다.")

# ---------------------------------------------------------
# [오른쪽] 데이터 처리
# ---------------------------------------------------------
with col_right:
    st.subheader("지출 내역")
    uploaded_file = st.file_uploader("CSV 파일을 업로드해주세요", type=['csv'])

    if uploaded_file:
        if not os.path.exists(DATA_DIR):
            os.makedirs(DATA_DIR)
        with open(INPUT_FILE, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        st.success("파일 업로드 완료")
        
        if st.button("분석 시작하기", type="primary"):
            
            # 초기화
            if os.path.exists(OUTPUT_FILE):
                try: os.remove(OUTPUT_FILE)
                except: pass 
            if 'ai_result' in st.session_state:
                del st.session_state['ai_result']

            status = st.empty()
            prog = st.progress(0)
            
            # KNIME 실행
            status.info("데이터를 정리하고 있어요...")
            prog.progress(25)
            cmd = [KNIME_EXE, "-nosplash", "-application", "org.knime.product.KNIME_BATCH_APPLICATION", "-reset", f"-workflowDir={WORKFLOW_PATH}"]
            
            try:
                subprocess.run(cmd, capture_output=False, shell=True)
                prog.progress(60)
                
                if os.path.exists(OUTPUT_FILE):
                    try:
                        df = pd.read_csv(OUTPUT_FILE, encoding='utf-8')
                    except:
                        df = pd.read_csv(OUTPUT_FILE, encoding='cp949')
                    
                    status.info("AI가 소비 내역을 분석 중이에요...")
                    prog.progress(80)
                    
                    expenses_list = df.to_dict(orient="records")
                    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"
                    
                    prompt = f"""
                    [상황] 총 수입: {income}원 / 가용 예산: {real_budget}원.
                    [데이터] {json.dumps(expenses_list, ensure_ascii=False)}
                    [요청] 한국어로 마크다운 보고서 작성: 요약, 패턴, 조언 (친근하게).
                    """
                    
                    payload = {"contents": [{"parts": [{"text": prompt}]}]}
                    headers = {"Content-Type": "application/json"}
                    
                    res = requests.post(api_url, headers=headers, data=json.dumps(payload))
                    
                    prog.progress(100)
                    status.empty()
                    
                    if res.status_code == 200:
                        result_text = res.json()['candidates'][0]['content']['parts'][0]['text']
                        # [핵심] 결과를 세션에 저장 (그래야 왼쪽 버튼이 생김)
                        st.session_state.ai_result = result_text
                        st.rerun() # 화면 새로고침해서 버튼 띄우기
                    else:
                        st.error(f"API Error: {res.status_code}")
                else:
                    st.error("분석 결과를 가져오지 못했어요.")
            except Exception as e:
                st.error(f"오류가 발생했어요: {e}")

    # 결과가 있으면 화면에 표시 (새로고침 후 실행됨)
    if 'ai_result' in st.session_state:
        st.divider()
        tab1, tab2 = st.tabs(["분석 리포트", "내역 상세"])
        with tab1:
            st.markdown(st.session_state.ai_result)
        with tab2:
            if os.path.exists(OUTPUT_FILE):
                try: df = pd.read_csv(OUTPUT_FILE, encoding='utf-8')
                except: df = pd.read_csv(OUTPUT_FILE, encoding='cp949')
                st.dataframe(df, use_container_width=True)