@echo off
echo ========================================
echo   RAG Platform - Setup Script
echo ========================================
echo.

echo [1/4] Setting up Python backend...
cd backend
if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate
pip install -r requirements.txt
if not exist .env copy .env.example .env
cd ..

echo.
echo [2/4] Setting up React frontend...
cd frontend
call npm install
cd ..

echo.
echo [3/4] Setup complete!
echo.
echo [4/4] To start the platform:
echo   Terminal 1: cd backend ^&^& venv\Scripts\activate ^&^& uvicorn app.main:app --reload --port 8000
echo   Terminal 2: cd frontend ^&^& npm run dev
echo.
echo   Then open http://localhost:5173
echo ========================================
