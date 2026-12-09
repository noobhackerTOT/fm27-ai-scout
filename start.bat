@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ========================================
echo   FM27 AI 球探 · 本地启动
echo ========================================
echo.

where python >nul 2>&1
if errorlevel 1 (
  echo [错误] 未找到 Python。请先安装 Python 3.12 或更高版本：
  echo   https://www.python.org/downloads/
  echo 安装时勾选 "Add python.exe to PATH"。
  pause
  exit /b 1
)

python -c "import sys; raise SystemExit(0 if sys.version_info >= (3,12) else 1)"
if errorlevel 1 (
  echo [错误] 需要 Python 3.12+（fmsave 要求）。当前版本：
  python --version
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo [1/3] 创建虚拟环境 .venv ...
  python -m venv .venv
  if errorlevel 1 (
    echo [错误] 创建虚拟环境失败。
    pause
    exit /b 1
  )
)

echo [2/3] 安装 / 更新依赖（fmsave、fastapi、uvicorn）...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo [错误] 依赖安装失败。请检查网络后重试。
  pause
  exit /b 1
)

echo [3/3] 启动本地服务 http://127.0.0.1:8765 ...
echo 浏览器将自动打开；关闭本窗口即停止服务。
echo.
start "" http://127.0.0.1:8765/
".venv\Scripts\python.exe" -m uvicorn backend.app:app --host 127.0.0.1 --port 8765
pause
