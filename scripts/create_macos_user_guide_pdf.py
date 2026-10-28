import asyncio
import os
import shutil
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]


async def main():
    async with async_playwright() as playwright:
        executable = os.environ.get("PAT_GUIDE_BROWSER") or shutil.which("chromium")
        browser = await playwright.chromium.launch(
            executable_path=executable,
            headless=True,
            args=["--no-sandbox"],
        )
        page = await browser.new_page()
        await page.set_content(
            (ROOT / "docs" / "PAT-User-Guide-Mac.html").read_text(encoding="utf-8")
        )
        await page.evaluate("document.fonts.ready")
        await page.pdf(
            path=str(ROOT / "docs" / "PAT-User-Guide-Mac.pdf"),
            format="A4",
            print_background=True,
            margin={"top": "15mm", "bottom": "15mm", "left": "15mm", "right": "15mm"},
        )
        await browser.close()


asyncio.run(main())
