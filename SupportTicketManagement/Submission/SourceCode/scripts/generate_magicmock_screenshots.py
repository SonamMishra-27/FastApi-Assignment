import html
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tests" / "test_mocking.py"
OUT = ROOT / "Submission" / "Pytest_Results"


def main():
    text = SOURCE.read_text(encoding="utf-8")
    chunks = [
        ("MagicMock_Get_Success_Source.png", 16, 37),
        ("MagicMock_Get_NotFound_Source.png", 39, 47),
        ("MagicMock_Post_Success_Source.png", 49, 63),
        ("MagicMock_Exception_Source.png", 65, 105),
    ]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        lines = text.splitlines()
        for filename, start, end in chunks:
            selected = "\n".join(f"{i+1}: {html.escape(lines[i])}" for i in range(start - 1, min(end, len(lines))))
            page = browser.new_page(viewport={"width": 1600, "height": 1000})
            page.set_content(
                "<html><head><style>"
                "body{margin:0;background:#0d1117;color:#e6edf3;font-family:Consolas,monospace}"
                ".bar{background:#161b22;padding:14px;font-size:20px}"
                "pre{font-size:15px;line-height:1.45;padding:20px;white-space:pre-wrap}</style></head>"
                "<body><div class='bar'>Real MagicMock source evidence - tests/test_mocking.py</div>"
                f"<pre>{selected}</pre></body></html>"
            )
            page.screenshot(path=str(OUT / filename), full_page=True)
            page.close()
        browser.close()
    print("PASS: real MagicMock source screenshots generated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
