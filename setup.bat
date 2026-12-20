@echo off
setlocal
cd /d "%~dp0"
echo === RadiaSense setup ===
where python >nul 2>nul || (echo [ERROR] Python 3.10-3.12 not found. Install from python.org and tick "Add to PATH". & exit /b 1)
where node >nul 2>nul || (echo [ERROR] Node.js 18+ not found. Install the LTS version from nodejs.org. & exit /b 1)
if not exist .venv (echo Creating virtual environment... & python -m venv .venv || exit /b 1)
call .venv\Scripts\activate.bat
if not exist .venv\.deps_ok (
  echo Installing Python packages - PyTorch is large, this can take several minutes...
  python -m pip install --upgrade pip
  python -m pip install -r requirements.txt || (echo [ERROR] pip install failed. & exit /b 1)
  echo ok> .venv\.deps_ok
) else (echo Python packages already installed - skipping. Delete .venv\.deps_ok to force reinstall.)
if not exist frontend\.env copy frontend\.env.example frontend\.env >nul
if not exist frontend\node_modules (
  echo Installing frontend packages...
  pushd frontend & call npm install --no-audit --no-fund & popd
)
python scripts\initialize_database.py
echo.
python scripts\verify_setup.py
echo.
echo Setup finished. Run start.bat to launch. Missing models/datasets are listed above - see README.md.
