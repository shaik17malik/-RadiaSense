@echo off
cd /d "%~dp0"
rem Stops only the process trees started by start.bat (PIDs saved in .run)
for %%F in (backend frontend) do if exist ".run\%%F.pid" (
  for /f "usebackq tokens=*" %%P in (".run\%%F.pid") do taskkill /PID %%P /T /F >nul 2>nul
  del ".run\%%F.pid" >nul 2>nul
)
echo RadiaSense stopped.
