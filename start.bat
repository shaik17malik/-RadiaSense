@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\activate.bat (echo Run setup.bat first. & exit /b 1)
if not exist .run mkdir .run
call .venv\Scripts\activate.bat
powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {exit 1}" || (echo [ERROR] Port 8000 is already in use. Run stop.bat or close the other program. & exit /b 1)
echo Starting backend...
powershell -NoProfile -Command "$p = Start-Process -PassThru -WindowStyle Minimized -FilePath '.venv\Scripts\python.exe' -ArgumentList '-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000' ; $p.Id | Out-File -Encoding ascii .run\backend.pid"
echo Waiting for backend health check...
set /a n=0
:wait
powershell -NoProfile -Command "try { (Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/health -TimeoutSec 2).StatusCode } catch { exit 1 }" >nul 2>nul && goto up
set /a n+=1
if %n% GEQ 40 (echo [ERROR] Backend did not start. Run: python -m uvicorn backend.main:app  to see the error. & call stop.bat & exit /b 1)
timeout /t 1 >nul
goto wait
:up
echo Backend OK: http://localhost:8000  (API docs: http://localhost:8000/docs)
powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue) {exit 1}" >nul 2>nul
if errorlevel 1 goto frontend_running
echo Starting frontend...
powershell -NoProfile -Command "$p = Start-Process -PassThru -WindowStyle Minimized -WorkingDirectory 'frontend' -FilePath 'cmd.exe' -ArgumentList '/c','npm run dev' ; $p.Id | Out-File -Encoding ascii .run\frontend.pid"
timeout /t 4 >nul
:frontend_running
echo Frontend: http://localhost:5173
start "" http://localhost:5173
echo Use stop.bat to stop RadiaSense.
exit /b 0
