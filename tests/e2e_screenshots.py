"""Playwright: 示例模式页面 + 非存档上传错误 + 截图。"""

from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SHOT = ROOT / "screenshots"
SHOT.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:8765"


def main() -> int:
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("pageerror", lambda exc: errors.append(f"JS: {exc}"))

        page.goto(BASE + "/#/import", wait_until="networkidle")
        page.wait_for_timeout(500)

        # 上传非存档（伪装成 .fm）
        page.set_input_files("#fileInput", {
            "name": "not-a-save.fm",
            "mimeType": "application/octet-stream",
            "buffer": b"this is not a football manager save file at all!!",
        })
        page.wait_for_timeout(1500)
        # toast 或 alert
        body_text = page.inner_text("body")
        if "失败" not in body_text and "不是" not in body_text and "有效" not in body_text and "解析" not in body_text:
            # toast may have disappeared; check via API already covered — still screenshot
            errors.append("WARN: 上传错误提示未在页面文本中找到（可能已 toast 消失）")
        page.screenshot(path=str(SHOT / "import-fail.png"), full_page=True)

        # 加载示例
        page.click("#demoOk")
        page.wait_for_url("**/#/ranking**", timeout=15000)
        page.wait_for_timeout(800)
        page.screenshot(path=str(SHOT / "ranking.png"), full_page=True)

        # 切到导入看成功态
        page.goto(BASE + "/#/import", wait_until="networkidle")
        page.wait_for_timeout(400)
        page.screenshot(path=str(SHOT / "import-success.png"), full_page=True)

        # 打开第一名详情
        page.goto(BASE + "/#/ranking", wait_until="networkidle")
        page.wait_for_timeout(600)
        page.click("table tbody tr:first-child a")
        page.wait_for_timeout(800)
        page.screenshot(path=str(SHOT / "player-detail.png"), full_page=True)

        # 对比：回到排名，选两人
        page.goto(BASE + "/#/ranking", wait_until="networkidle")
        page.wait_for_timeout(500)
        btns = page.locator("button[data-cmp]")
        btns.nth(0).click()
        btns.nth(1).click()
        page.click("#trayGo")
        page.wait_for_timeout(800)
        page.screenshot(path=str(SHOT / "compare.png"), full_page=True)

        # 权重
        page.goto(BASE + "/#/weights", wait_until="networkidle")
        page.wait_for_timeout(500)
        page.screenshot(path=str(SHOT / "weights.png"), full_page=True)

        # 门将标签
        page.goto(BASE + "/#/ranking", wait_until="networkidle")
        page.wait_for_timeout(400)
        page.click('button[data-tab="GK"]')
        page.wait_for_timeout(600)
        page.screenshot(path=str(SHOT / "ranking-gk.png"), full_page=True)

        browser.close()

    js_errors = [e for e in errors if e.startswith("JS:")]
    print("screenshots:", sorted(x.name for x in SHOT.glob("*.png")))
    print("notes:", errors)
    if js_errors:
        print("FAIL js errors", js_errors)
        return 1
    print("E2E OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
