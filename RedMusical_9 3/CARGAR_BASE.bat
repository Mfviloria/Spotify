@echo off
if not exist .env copy .env.example .env
for /f "usebackq tokens=1,* delims==" %%a in (".env") do set %%a=%%b
docker run --rm -i --add-host=host.docker.internal:host-gateway -e MYSQL_PWD=%MYSQL_PASSWORD% mysql:8.0 mysql --default-character-set=utf8mb4 -h host.docker.internal -P 3306 -u %MYSQL_USER% < sql\cargar_todo.sql
echo.
echo Base cargada en %MYSQL_DATABASE%
pause
