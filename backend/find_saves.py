"""查找本机常见位置的 .fm 存档（不做全盘扫描）。"""

from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

FM_GAME_DIRS = ("Football Manager 27", "Football Manager 26")
DOC_NAMES = ("Documents", "文档")
DOWNLOAD_NAMES = ("Downloads", "下载")
MAX_RESULTS = 200


def _registry_shell_folder(value_name: str) -> Path | None:
    """读取 Windows「用户 Shell 文件夹」（可识别被移动 / OneDrive 重定向的文档、下载）。"""
    if sys.platform != "win32":
        return None
    try:
        import winreg  # type: ignore[import-not-found]

        with winreg.OpenKey(  # type: ignore[attr-defined]
            winreg.HKEY_CURRENT_USER,  # type: ignore[attr-defined]
            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
        ) as key:
            raw, _ = winreg.QueryValueEx(key, value_name)  # type: ignore[attr-defined]
        expanded = os.path.expandvars(str(raw))
        return Path(expanded) if expanded else None
    except OSError:
        return None


def _dedupe(paths: Iterable[tuple[Path, str]]) -> list[tuple[Path, str]]:
    seen: set[str] = set()
    out: list[tuple[Path, str]] = []
    for p, label in paths:
        try:
            key = os.path.normcase(os.path.abspath(str(p)))
        except OSError:
            continue
        if key in seen:
            continue
        seen.add(key)
        out.append((p, label))
    return out


def candidate_locations() -> list[tuple[Path, str]]:
    """返回 [(要搜索的目录, 位置说明)]。只列常见位置，不递归全盘。"""
    if sys.platform != "win32":
        return []
    home = Path(os.environ.get("USERPROFILE") or Path.home())
    docs: list[Path] = []
    downloads: list[Path] = []

    reg_docs = _registry_shell_folder("Personal")
    if reg_docs:
        docs.append(reg_docs)
    reg_dl = _registry_shell_folder("{374DE290-123F-4565-9164-39C4925E467B}")
    if reg_dl:
        downloads.append(reg_dl)

    onedrives: list[Path] = []
    for var in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        v = os.environ.get(var)
        if v:
            onedrives.append(Path(v))
    onedrives.append(home / "OneDrive")

    for d in DOC_NAMES:
        docs.append(home / d)
        for od in onedrives:
            docs.append(od / d)
    for d in DOWNLOAD_NAMES:
        downloads.append(home / d)
        for od in onedrives:
            downloads.append(od / d)

    locations: list[tuple[Path, str]] = []
    for doc in docs:
        for game in FM_GAME_DIRS:
            locations.append(
                (doc / "Sports Interactive" / game / "games", f"文档 · {game}")
            )
    # OneDrive 根目录下直接放 Sports Interactive 的情况
    for od in onedrives:
        for game in FM_GAME_DIRS:
            locations.append((od / "Sports Interactive" / game / "games", f"OneDrive · {game}"))
    for dl in downloads:
        locations.append((dl, "下载"))
    # 其他磁盘根目录下的 download / downloads / 下载 文件夹（例如 D:\download）
    for root in _fixed_drive_roots():
        for d in DOWNLOAD_NAMES + ("download",):
            locations.append((root / d, f"{root.drive or root} 下载"))
    return _dedupe(locations)


def _fixed_drive_roots() -> list[Path]:
    r"""Windows 上的本地固定磁盘根目录（C:\、D:\ …），跳过光驱和网络盘。"""
    if sys.platform != "win32":
        return []
    roots: list[Path] = []
    try:
        import ctypes

        mask = ctypes.windll.kernel32.GetLogicalDrives()  # type: ignore[attr-defined]
        for i in range(26):
            if not (mask >> i) & 1:
                continue
            root = f"{chr(ord('A') + i)}:\\"
            # DRIVE_FIXED = 3
            if ctypes.windll.kernel32.GetDriveTypeW(root) == 3:  # type: ignore[attr-defined]
                roots.append(Path(root))
    except Exception:
        pass
    return roots


def _iter_fm_files(directory: Path, depth: int) -> Iterable[Path]:
    """列出目录中的 *.fm，向下最多 depth 层子目录。"""
    try:
        if not directory.is_dir():
            return
        entries = list(os.scandir(directory))
    except OSError:
        return
    for e in entries:
        try:
            if e.is_file() and e.name.lower().endswith(".fm"):
                yield Path(e.path)
            elif depth > 0 and e.is_dir(follow_symlinks=False):
                yield from _iter_fm_files(Path(e.path), depth - 1)
        except OSError:
            continue


def _human_size(n: int) -> str:
    if n >= 1024 ** 3:
        return f"{n / 1024 ** 3:.2f} GB"
    if n >= 1024 ** 2:
        return f"{n / 1024 ** 2:.1f} MB"
    if n >= 1024:
        return f"{n / 1024:.0f} KB"
    return f"{n} B"


def find_saves(locations: list[tuple[Path, str]] | None = None) -> dict[str, Any]:
    locs = candidate_locations() if locations is None else locations
    found: dict[str, dict[str, Any]] = {}
    searched: list[dict[str, Any]] = []
    for directory, label in locs:
        exists = False
        try:
            exists = directory.is_dir()
        except OSError:
            exists = False
        searched.append({"path": str(directory), "label": label, "exists": exists})
        if not exists:
            continue
        # 下载文件夹只看本层和一层子目录；games 目录看两层
        depth = 1 if label.endswith("下载") else 2
        for f in _iter_fm_files(directory, depth):
            try:
                st = f.stat()
            except OSError:
                continue
            key = os.path.normcase(os.path.abspath(str(f)))
            if key in found:
                continue
            found[key] = {
                "name": f.name,
                "path": str(f),
                "size": st.st_size,
                "size_label": _human_size(st.st_size),
                "modified": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M"),
                "modified_ts": st.st_mtime,
                "location": label,
            }
    items = sorted(found.values(), key=lambda x: x["modified_ts"], reverse=True)[:MAX_RESULTS]
    return {
        "platform": "windows" if sys.platform == "win32" else sys.platform,
        "supported": sys.platform == "win32",
        "items": items,
        "searched": searched,
    }
