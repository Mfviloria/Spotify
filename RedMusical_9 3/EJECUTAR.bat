@echo off
if not exist .env copy .env.example .env
docker compose up -d --build
echo.
echo Red Musical -> http://localhost:5001
start http://localhost:5001
pause
