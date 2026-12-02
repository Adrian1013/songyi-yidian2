@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 松弛一点正在启动： http://127.0.0.1:8000
where py >nul 2>nul
if %errorlevel%==0 (
  start "松弛一点" /min py -3 server.py
) else (
  start "松弛一点" /min python server.py
)
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:8000
echo 如果浏览器仍然打不开，请确认 Python 已安装，并保持后台服务窗口运行。
pause
