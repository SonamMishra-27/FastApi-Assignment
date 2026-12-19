import html
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "logs" / "application.log"
OUT = ROOT / "Submission" / "Log_Screenshots"
OUT.mkdir(parents=True, exist_ok=True)


def render(title, text, filename, color="#0d1117"):
    escaped = html.escape(text)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1600, "height": 1000})
        page.set_content(
            f"<html><head><style>"
            "body{margin:0;background:{color};color:#e6edf3;font-family:Consolas,monospace}"
            ".bar{{background:#161b22;color:white;padding:14px;font-size:20px;border-bottom:1px solid #30363d}}"
            "pre{{white-space:pre-wrap;font-size:13px;line-height:1.38;padding:18px}}"
            ".INFO{{color:#79c0ff}}.WARNING{{color:#d29922}}.ERROR{{color:#ff7b72}}"
            "</style></head><body>"
            f"<div class='bar'>{html.escape(title)}</div>"
            f"<pre>{escaped}</pre></body></html>".replace("{color}", color)
        )
        page.screenshot(path=str(OUT / filename), full_page=True)
        browser.close()


def main():
    text = LOG.read_text(encoding="utf-8")
    lines = text.splitlines()
    page_size = 120
    for i in range(0, len(lines), page_size):
        page_no = i // page_size + 1
        render(f"Complete application.log - page {page_no}", "\n".join(lines[i:i + page_size]),
               f"Log_Complete_Page_{page_no}.png")
    for level in ("INFO", "WARNING", "ERROR"):
        selected = "\n".join(line for line in lines if f" {level} " in line)
        render(f"{level} log entries", selected or f"No {level} entries found",
               f"Log_{level}.png")
    trace_chunks = []
    for i, line in enumerate(lines):
        if " ERROR " in line:
            trace_chunks.extend(lines[max(0, i - 2):i + 8])
    error_trace = "\n".join(trace_chunks)
    render("ERROR entries and server-side tracebacks", error_trace or "No ERROR entries found",
           "Log_ERROR_Tracebacks.png")
    report = (ROOT / "Submission" / "Logs" / "log_verification_report.md")
    if report.exists():
        render("Log verification report", report.read_text(encoding="utf-8"),
               "Log_Verification_Report.png")
    print(f"PASS: generated log screenshots from {LOG}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
