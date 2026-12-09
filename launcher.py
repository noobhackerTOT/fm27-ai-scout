r"""FM27 AI 球探 · 启动器（由 启动FM27球探.bat 用内置 runtime\python.exe 调用）。

- 若本程序已在运行：直接打开浏览器。
- 8765 端口被占用：自动换一个空闲端口。
- 出错时在窗口中显示中文原因并暂停。
只用 Python 标准库。
"""

from __future__ import annotations

import json
import os
import socket
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
HOST = "127.0.0.1"
DEFAULT_PORT = 8765
PORT_RANGE = 50
APP_ID = "fm27-ai-scout"


def _setup_console() -> None:
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.kernel32.SetConsoleOutputCP(65001)  # type: ignore[attr-defined]
            ctypes.windll.kernel32.SetConsoleTitleW("FM27 AI 球探")  # type: ignore[attr-defined]
        except Exception:
            pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except Exception:
            pass


def say(msg: str = "") -> None:
    print(msg, flush=True)


def pause(prompt: str = "按回车键关闭窗口…") -> None:
    try:
        input(prompt)
    except (EOFError, KeyboardInterrupt):
        pass


def health(port: int, timeout: float = 1.0) -> dict | None:
    try:
        req = urllib.request.Request(f"http://{HOST}:{port}/api/health")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        # Windows 上 SO_REUSEADDR 允许抢占已占用端口，所以用 SO_EXCLUSIVEADDRUSE
        if sys.platform == "win32" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)  # type: ignore[attr-defined]
        try:
            s.bind((HOST, port))
            return True
        except OSError:
            return False


def open_browser(url: str) -> None:
    try:
        if sys.platform == "win32":
            os.startfile(url)  # type: ignore[attr-defined]
        else:
            webbrowser.open(url)
    except Exception:
        say(f"未能自动打开浏览器，请手动在浏览器中打开：{url}")


def choose_port() -> tuple[int | None, int | None]:
    """返回 (已在运行的本程序端口, 可用端口)。"""
    running = None
    free = None
    for port in range(DEFAULT_PORT, DEFAULT_PORT + PORT_RANGE):
        if port_free(port):
            if free is None:
                free = port
            continue
        info = health(port)
        if info and info.get("app") == APP_ID:
            running = port
            break
    return running, free


def check_components() -> list[str]:
    problems = []
    for mod, label in (
        ("fmsave", "存档读取组件 fmsave"),
        ("fastapi", "网页服务组件 fastapi"),
        ("uvicorn", "网页服务组件 uvicorn"),
        ("multipart", "文件上传组件 python-multipart"),
        ("pydantic_core", "数据校验组件 pydantic_core"),
        ("backports.zstd", "解压组件 backports.zstd"),
    ):
        try:
            __import__(mod)
        except Exception as e:
            problems.append(f"{label} 无法加载：{e}")
    if not (APP_DIR / "frontend" / "index.html").is_file():
        problems.append(r"找不到界面文件 frontend\index.html")
    if not (APP_DIR / "backend" / "app.py").is_file():
        problems.append("找不到程序文件 backend\app.py")
    return problems


def main() -> int:
    _setup_console()
    os.chdir(APP_DIR)
    if str(APP_DIR) not in sys.path:
        sys.path.insert(0, str(APP_DIR))

    say("========================================")
    say("  FM27 AI 球探")
    say("========================================")
    say()

    running, port = choose_port()
    if running is not None:
        url = f"http://{HOST}:{running}/"
        say(f"程序已经在运行，正在打开浏览器：{url}")
        open_browser(url)
        time.sleep(1.5)
        return 0
    if port is None:
        say(f"[错误] {DEFAULT_PORT}–{DEFAULT_PORT + PORT_RANGE - 1} 端口都被占用，无法启动。")
        say("请关闭占用端口的程序后重试。")
        pause()
        return 1

    problems = check_components()
    if problems:
        say("[错误] 程序文件不完整：")
        for p in problems:
            say("  - " + p)
        say("请重新完整解压压缩包后再双击启动。")
        pause()
        return 1

    try:
        import uvicorn

        from backend.app import app
        from backend.paths import DATA_DIR, DATA_DIR_IS_FALLBACK
    except Exception:
        say("[错误] 程序启动失败，详细信息：")
        say(traceback.format_exc())
        pause()
        return 1

    url = f"http://{HOST}:{port}/"
    if port != DEFAULT_PORT:
        say(f"端口 {DEFAULT_PORT} 已被其他程序占用，改用端口 {port}。")
    say(f"数据保存位置：{DATA_DIR}")
    if DATA_DIR_IS_FALLBACK:
        say("（程序所在文件夹不可写，已改用上面的位置保存数据。）")
    say(f"正在启动… 浏览器将自动打开：{url}")
    say("使用期间请不要关闭本窗口；关闭本窗口即停止程序。")
    say()

    def _open_when_ready() -> None:
        for _ in range(120):
            if health(port, timeout=0.5):
                open_browser(url)
                return
            time.sleep(0.5)

    threading.Thread(target=_open_when_ready, daemon=True).start()

    try:
        uvicorn.run(app, host=HOST, port=port, log_level="warning", access_log=False)
    except KeyboardInterrupt:
        return 0
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 1
        if code:
            say("[错误] 服务未能启动（端口可能刚被其他程序占用），请重新双击启动。")
            pause()
        return code
    except Exception:
        say("[错误] 服务运行出错，详细信息：")
        say(traceback.format_exc())
        pause()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
