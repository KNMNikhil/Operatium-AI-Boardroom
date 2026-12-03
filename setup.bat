@echo off
ollama -v >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo Ollama not found. Install it from https://ollama.com and make sure it is running.
    pause
    exit /b 1
)

echo Pulling the qwen2.5:1.5b model...
ollama pull qwen2.5:1.5b

echo Setting up the backend...
cd backend
if not exist venv python -m venv venv
call venv\Scripts\activate
pip install -r requirements.txt
if not exist .env copy .env.example .env
cd ..

echo Setting up the frontend...
cd frontend
call npm install
cd ..

echo.
echo Done. Add your Supabase keys to backend\.env, run backend\schema.sql in Supabase, then run start_dev.ps1
pause
