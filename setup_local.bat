@echo off
REM OpenShorts Local Setup for Windows

echo ============================================================
echo OpenShorts Local Setup
echo ============================================================

REM Check if .env exists
if not exist .env (
    echo.
    echo Creating .env from .env.example...
    copy .env.example .env
    echo.
    echo IMPORTANT: Edit .env and add your GEMINI_API_KEY
    echo Get it from: https://aistudio.google.com/apikey
    echo.
    pause
)

REM Check Docker
echo.
echo Checking Docker...
docker --version >nul 2>&1
if errorlevel 1 (
    echo Docker not found. Install Docker Desktop from https://docker.com
    pause
    exit /b 1
)
echo Docker found

REM Skip GPU check - just try to build
echo.
echo Building Docker images...
docker compose build

echo.
echo Starting OpenShorts...
docker compose up -d

echo.
echo ============================================================
echo OpenShorts is starting!
echo ============================================================
echo.
echo Dashboard: http://localhost:5175
echo API:       http://localhost:8000
echo API Docs:  http://localhost:8000/docs
echo.
echo To view logs: docker compose logs -f backend
echo To stop:      docker compose down
echo.
echo Remember to edit .env with your GEMINI_API_KEY if you haven't!
echo.
pause