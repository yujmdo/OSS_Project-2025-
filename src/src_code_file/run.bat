@echo off
chcp 65001 >nul
cls

echo [Step 1] Check Python installation...
:: 파이썬이 있는지 확인
python --version
if %errorlevel% neq 0 (
    echo [ERROR] Python is NOT installed!
    echo Please install Python first.
    pause
    exit
)
echo Python found!
echo.

echo [Step 2] Install libraries...
:: 설치가 잘 되는지 눈으로 확인하기 위해 로그를 숨기지 않음
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install libraries.
    pause
    exit
)
echo Installation complete!
echo.

echo [Step 3] Run Streamlit App...
:: 실행 명령어
python -m streamlit run app.py

:: 앱이 꺼지거나 에러가 나면 멈춰서 보여줌
if %errorlevel% neq 0 (
    echo [ERROR] App crashed!
)
pause