@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"

echo ========================================
echo   FM27 AI 球探 · 本地启动
echo ========================================
echo.

where python >nul 2>&1
if errorlevel 1 (
  echo [错误] 未找到 Python。请先安装 Python 3.12 或更高版本：
  echo   https://www.python.org/downloads/
  echo 安装时勾选 "Add python.exe to PATH"。
  echo 也可以改用免安装成品，双击「启动FM27球探.bat」，不需要安装 Python。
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

echo [2/3] 检查依赖...
".venv\Scripts\python.exe" -c "import fmsave, fastapi, uvicorn, multipart" >nul 2>&1
if not errorlevel 1 goto deps_ok

if exist "vendor\wheels\" (
  echo 使用程序自带的依赖包，不联网安装。
  ".venv\Scripts\python.exe" -m pip install --no-index --find-links "vendor\wheels" -r requirements.txt
  if not errorlevel 1 goto deps_ok
  echo 自带依赖包未能装上，改为尝试官方源。
)

echo 正在从官方源安装依赖...
".venv\Scripts\python.exe" -m pip install -i https://pypi.org/simple -r requirements.txt
if errorlevel 1 (
  echo [错误] 依赖安装失败。
  echo 当前 pip 如果指向清华镜像，那个镜像可能返回 403。
  echo 可改用免安装成品，里面已经带好运行环境，不用联网安装依赖。
  pause
  exit /b 1
)

:deps_ok
echo [3/3] 启动本地服务 http://127.0.0.1:8765 ...
echo 浏览器将自动打开；关闭本窗口即停止服务。
echo.
start "" http://127.0.0.1:8765/
".venv\Scripts\python.exe" -m uvicorn backend.app:app --host 127.0.0.1 --port 8765
pause
