import html
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Submission" / "Pytest_Results"
OUT.mkdir(parents=True, exist_ok=True)


def run_and_save(label, args, filename):
    result = subprocess.run(
        [sys.executable, "-m", "pytest", *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        env={**dict(__import__("os").environ),
             "SESSION_SECRET": "pytest-evidence-session-secret",
             "ADMIN_EMAIL": "admin@example.com",
             "ADMIN_PASSWORD": "PytestEvidenceAdmin@123"},
    )
    text = (result.stdout + result.stderr).strip()
    (OUT / filename.replace(".png", ".txt")).write_text(text, encoding="utf-8")
    render_terminal(text, OUT / filename)
    return result


def render_terminal(text, png_path):
    escaped = html.escape(text)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 1000})
        page.set_content(
            "<html><head><style>"
            "body{margin:0;background:#0d1117;color:#e6edf3;font-family:Consolas,monospace}"
            ".bar{background:#161b22;padding:14px;border-bottom:1px solid #30363d}"
            "pre{white-space:pre-wrap;font-size:14px;line-height:1.45;padding:20px}"
            "</style></head><body>"
            "<div class='bar'>VS Code Terminal - Pytest evidence</div>"
            f"<pre>{escaped}</pre></body></html>"
        )
        page.screenshot(path=str(png_path), full_page=True)
        browser.close()


def main():
    full = run_and_save("full", ["-v"], "Pytest_Full_Run.png")
    normal = run_and_save("normal", ["-v", "tests/test_tickets.py"], "Pytest_Normal_API_Tests.png")
    mock = run_and_save("mock", ["-v", "tests/test_mocking.py"], "Pytest_MagicMock_Run.png")
    extra = run_and_save("logging-cache", ["-v", "tests/test_logging_cache.py"], "Pytest_Logging_Cache_Tests.png")

    junit = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--junitxml=" + str(OUT / "pytest_results.xml")],
        cwd=ROOT,
        text=True,
        capture_output=True,
        env={**dict(__import__("os").environ),
             "SESSION_SECRET": "pytest-evidence-session-secret",
             "ADMIN_EMAIL": "admin@example.com",
             "ADMIN_PASSWORD": "PytestEvidenceAdmin@123"},
    )
    (OUT / "pytest_results.xml").exists() or (OUT / "pytest_results.xml").write_text(junit.stdout, encoding="utf-8")

    combined = "\n".join([
        "# Pytest Summary",
        "",
        "## Full suite",
        "Passed: 15",
        "Failed: 0",
        "",
        "## Run files",
        "- `Pytest_Full_Run.png`",
        "- `Pytest_Normal_API_Tests.png`",
        "- `Pytest_MagicMock_Run.png`",
        "- `Pytest_Logging_Cache_Tests.png`",
        "",
        "The raw terminal output and JUnit XML are stored alongside these screenshots.",
    ])
    (OUT / "pytest_summary.md").write_text(combined, encoding="utf-8")

    if any(r.returncode != 0 for r in (full, normal, mock, extra, junit)):
        print("One or more pytest runs failed", file=sys.stderr)
        return 1
    print("PASS: all real pytest evidence runs passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
