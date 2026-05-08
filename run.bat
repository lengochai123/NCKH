@echo off
echo ==========================================
echo   He Thong Gia Su Toan Multi-Agent
echo ==========================================

cd /d %~dp0

echo [1/3] Kiem tra thu muc...
if not exist "backend\" (
    echo Khong tim thay thu muc backend!
    pause
    exit /b 1
)

echo [2/3] Cai dat thu vien Python...
cd backend
pip install -r requirements.txt --quiet

echo [3/3] Khoi dong server...
echo.
echo Server se chay tai: http://localhost:8000
echo Nhan Ctrl+C de dung server
echo.
python main.py
pause
