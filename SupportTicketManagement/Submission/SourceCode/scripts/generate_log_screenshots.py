"""Renders the REAL log files and REAL pytest output into PNG screenshots.
Nothing is typed by hand: the images are drawn from logs/application.log, the log verification
report and fresh `pytest -v` runs.
Usage: python scripts/generate_log_screenshots.py <submission_dir>"""
import html
import re
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SUB = Path(sys.argv[1]).resolve()
LOG_DIR = SUB / "Log_Screenshots"
PYTEST = SUB / "Pytest_Results"
LOG_DIR.mkdir(exist_ok=True)
for old in LOG_DIR.glob("*.png"):
    old.unlink()

LEVEL_COLOUR = {"INFO": "#3fb950", "WARNING": "#d29922", "ERROR": "#f85149"}


def render(lines_html, dest, width=1700, heading=""):
    head = ""
    doc = (f'<html><body style="margin:0;background:#0d1117"><div style="padding:16px 20px;color:#c9d1d9;'
           f"font:13px/1.5 'DejaVu Sans Mono',monospace;width:{width-40}px;white-space:pre-wrap;word-break:break-all\">"
           f"{head}{'<br>'.join(lines_html)}</div></body></html>")
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": 400}, device_scale_factor=1.4)
        pg.set_content(doc)
        pg.screenshot(path=str(dest), full_page=True)
        b.close()


def colour_log_line(line: str) -> str:
    esc = html.escape(line)
    m = re.match(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) \| (INFO|WARNING|ERROR)(\s*) \| (\S+) \| (.*)$", line)
    if not m:
        return f'<span style="color:#8b949e">{esc}</span>'          # traceback continuation
    ts, lvl, pad, name, msg = m.groups()
    return (f'<span style="color:#8b949e">{ts}</span> | <b style="color:{LEVEL_COLOUR[lvl]}">{lvl}</b>{pad} | '
            f'<span style="color:#d2a8ff">{html.escape(name)}</span> | {html.escape(msg)}')


# ------------------------------------------------------------- application.log screenshots
lines = (ROOT / "logs" / "application.log").read_text(encoding="utf-8").splitlines()
is_start = lambda ln: bool(re.match(r"^\d{4}-\d{2}-\d{2} ", ln))
records = [ln for ln in lines if is_start(ln)]
count = {lvl: sum(1 for r in records if f"| {lvl}" in r) for lvl in LEVEL_COLOUR}

# 1) the complete file, in readable pages (tracebacks collapsed to their first line to keep pages compact)
compact = []
for ln in lines:
    if is_start(ln):
        compact.append(ln)
pages = [compact[i:i + 40] for i in range(0, len(compact), 40)]
for n, chunk in enumerate(pages, 1):
    first = compact.index(chunk[0]) + 1
    render([colour_log_line(c) for c in chunk], LOG_DIR / f"Log_01_application_log_page{n}_of_{len(pages)}.png",
           heading=f"logs/application.log - records {first}-{first+len(chunk)-1} of {len(compact)}  "
                   f"(INFO {count['INFO']}, WARNING {count['WARNING']}, ERROR {count['ERROR']})")

# 2) one screenshot per level
for idx, lvl in enumerate(("INFO", "WARNING", "ERROR"), 2):
    subset = [r for r in records if f"| {lvl}" in r]
    for part, i in enumerate(range(0, len(subset), 45), 1):
        suffix = f"_part{part}" if len(subset) > 45 else ""
        render([colour_log_line(c) for c in subset[i:i + 45]], LOG_DIR / f"Log_0{idx}_{lvl}_entries{suffix}.png",
               heading=f"logs/application.log - {lvl} records ({len(subset)} total)")

# 3) the ERROR entries INCLUDING their stack-trace lines (shows exceptions were really logged, server-side only)
err_block, keep = [], False
for ln in lines:
    if is_start(ln):
        keep = "| ERROR" in ln
    if keep:
        err_block.append(ln)
render([colour_log_line(c) for c in err_block[:70]], LOG_DIR / "Log_05_error_entries_with_traceback.png",
       heading="logs/application.log - ERROR entries with server-side traceback (never sent to the client)")

# 4) the log verification report
report = (SUB / "Logs" / "log_verification_report.md").read_text(encoding="utf-8")
rep_lines = []
for ln in report.splitlines():
    esc = html.escape(ln[:230])
    esc = esc.replace("PASS", '<b style="color:#3fb950">PASS</b>').replace("FAIL", '<b style="color:#f85149">FAIL</b>')
    rep_lines.append(esc)
render(rep_lines, LOG_DIR / "Log_06_log_verification_report.png", heading="Logs/log_verification_report.md")


# ----------------------------------------------------------- pytest per-file screenshots
def colour_pytest(line):
    esc = html.escape(line)
    if " PASSED" in line:
        return esc.replace(" PASSED", ' <b style="color:#3fb950">PASSED</b>')
    if " FAILED" in line or " ERROR" in line:
        return f'<b style="color:#f85149">{esc}</b>'
    if re.search(r"\d+ passed", line):
        return f'<b style="color:#3fb950">{esc}</b>'
    return esc


for name, target in [("Pytest_Normal_API_Tests", "tests/test_tickets.py"),
                     ("Pytest_Logging_Cache_Tests", "tests/test_logging_cache.py")]:
    proc = subprocess.run([sys.executable, "-m", "pytest", "-v", "--color=no", "-p", "no:cacheprovider", target],
                          cwd=ROOT, capture_output=True, text=True)
    out = f"$ pytest -v {target}\n" + proc.stdout
    (PYTEST / f"{name}.txt").write_text(out, encoding="utf-8")
    render([colour_pytest(l) for l in out.splitlines()], PYTEST / f"{name}.png", width=1500)
    print(name, "->", out.strip().splitlines()[-1])
    assert proc.returncode == 0, "tests failed"
print("log screenshots:", sorted(p.name for p in LOG_DIR.glob("*.png")))
