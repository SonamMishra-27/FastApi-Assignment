"""Builds the evidence pack from REAL execution artefacts:
  * runs Pytest (-v) and saves output + junit xml + PNG renderings of that output
  * renders the MagicMock test source as images
  * renders captured session-cookie network traces (from the Swagger run) as images
  * builds the scenario verification sheet (xlsx + md) from the scenario run results,
    the real application.log lines and the Pytest junit results
Usage: python scripts/generate_evidence.py <submission_dir>
"""
import ast
import html
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SUB = Path(sys.argv[1]).resolve()
PYTEST = SUB / "Pytest_Results"
SESSION_DIR = SUB / "Swagger_Screenshots" / "Session_Demonstration"
run_data = json.loads((SUB / "Logs" / "scenario_run_results.json").read_text())
results = {r["id"]: r for r in run_data["results"]}


# ------------------------------------------------------------------------- helpers
def render(html_body: str, dest: Path, width=1400, title=""):
    doc = f"""<html><body style="margin:0;background:#0d1117"><div style="padding:18px 22px;color:#c9d1d9;
    font:13px/1.45 'DejaVu Sans Mono',monospace;width:{width-44}px">{html_body}</div></body></html>"""
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": 400}, device_scale_factor=1.5)
        pg.set_content(doc)
        pg.screenshot(path=str(dest), full_page=True)
        b.close()


def colourise(line: str) -> str:
    esc = html.escape(line)
    if " PASSED" in line:
        return esc.replace(" PASSED", ' <span style="color:#3fb950">PASSED</span>')
    if " FAILED" in line or " ERROR" in line:
        return f'<span style="color:#f85149">{esc}</span>'
    if re.search(r"\d+ passed", line):
        return f'<b style="color:#3fb950">{esc}</b>'
    if line.startswith(("platform", "rootdir", "collected", "plugins", "configfile")):
        return f'<span style="color:#8b949e">{esc}</span>'
    return esc


def run_pytest(args: list[str], name: str, junit: str | None = None) -> str:
    cmd = [sys.executable, "-m", "pytest", "-v", "--color=no", "-p", "no:cacheprovider", *args]
    if junit:
        cmd += [f"--junitxml={PYTEST / junit}"]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    out = f"$ {' '.join(['pytest', '-v', *args])}\n" + proc.stdout
    (PYTEST / f"{name}.txt").write_text(out, encoding="utf-8")
    body = "<br>".join(colourise(l) for l in out.splitlines())
    render(body, PYTEST / f"{name}.png")
    print(out.splitlines()[-1])
    if proc.returncode != 0:
        print(out[-3000:])
    return out


# ---------------------------------------------------------------------- 1. pytest runs
PYTEST.mkdir(exist_ok=True)
for old in PYTEST.glob("*"):
    old.unlink()
(ROOT / "logs" / "pytest_application.log").unlink(missing_ok=True)
run_pytest(["tests"], "Pytest_Full_Run", junit="junit_results.xml")
run_pytest(["tests/test_mocking.py"], "Pytest_MagicMock_Run")
shutil.copy(ROOT / "logs" / "pytest_application.log", PYTEST / "pytest_application.log")

# ------------------------------------------------- 2. MagicMock implementation screenshots
src_lines = (ROOT / "tests" / "test_mocking.py").read_text().splitlines()
half = 118
for idx, (a, b) in enumerate([(0, half), (half, len(src_lines))], 1):
    body = "<br>".join(
        f'<span style="color:#6e7681">{n:>4}  </span>{html.escape(l) or "&nbsp;"}'
        for n, l in enumerate(src_lines[a:b], a + 1))
    render(body, PYTEST / f"MagicMock_Implementation_{idx}.png", width=1500)

# ----------------------------------------------------- 3. session demonstration screenshots
trace = run_data["session_trace"]


def short(cookie: str) -> str:
    return re.sub(r"(session=)([^;\s]{18})[^;\s]*", r"\1\2...[truncated]", cookie) if cookie else "(none sent / none set)"


def trace_block(sid, note):
    t = trace[sid]
    return (f'<div style="border:1px solid #30363d;border-radius:6px;padding:10px 14px;margin:10px 0">'
            f'<div><b style="color:#58a6ff">{sid}</b> &nbsp; {html.escape(t["title"])}</div>'
            f'<div>Request: <b>{t["method"]} {t["path"]}</b> &rarr; HTTP <b style="color:'
            f'{"#3fb950" if t["status"] < 300 else "#f0883e"}">{t["status"]}</b></div>'
            f'<div>Request <i>Cookie</i> header: <span style="color:#d2a8ff">{html.escape(short(t["request_cookie"]))}</span></div>'
            f'<div>Response <i>Set-Cookie</i> header: <span style="color:#d2a8ff">{html.escape(short(t["set_cookie"]))}</span></div>'
            f'<div style="color:#8b949e">{html.escape(note)}</div></div>')


hdr = ('<div style="color:#f0f6fc;font-size:15px;font-weight:bold">Session demonstration - real browser traffic captured '
       'while executing the scenarios in Swagger UI (http://127.0.0.1:8000/docs)</div>'
       '<div style="color:#8b949e;margin-bottom:8px">Headers read with Playwright response.all_headers(); the signed cookie '
       'value is truncated. Cookie is HttpOnly, SameSite=lax, Max-Age=3600.</div>')
render(hdr + trace_block("P02", "1. Successful login -> server sets the 'session' cookie (session established).")
       + trace_block("P03", "2. Next request automatically carries the session cookie -> authenticated request works.")
       + trace_block("N07", "3. Same normal-user session cannot reach administrator endpoints (HTTP 403).")
       + trace_block("P10", "4. Logout -> server clears the session cookie.")
       + trace_block("N16", "5. After logout no valid session cookie is sent -> protected endpoint fails with HTTP 401."),
       SESSION_DIR / "S01_UserSession_Login_Use_Logout.png", width=1500)
render(hdr + trace_block("P11", "1. Administrator login -> admin session cookie issued.")
       + trace_block("P12", "2. Admin session cookie grants access to the administrator dashboard (HTTP 200).")
       + trace_block("N07", "3. For contrast: a normal-user session on the same endpoint is rejected (HTTP 403)."),
       SESSION_DIR / "S02_AdminSession_vs_UserSession.png", width=1500)
for f, d in [("P02", "S01"), ("P10", "S01")]:
    pass

# -------------------------------------------------- 4. pytest results -> traceability data
junit = ET.parse(PYTEST / "junit_results.xml").getroot()
outcome = {}
for tc in junit.iter("testcase"):
    key = (tc.get("classname").split(".")[-1], tc.get("name"))
    outcome[key] = "FAILED" if (tc.find("failure") is not None or tc.find("error") is not None) else "PASSED"
suite = junit if junit.tag == "testsuite" else junit.find("testsuite")
total, failures, errors, skipped = (int(suite.get(k, 0)) for k in ("tests", "failures", "errors", "skipped"))

tests = []  # (file, name, scenario ids, docstring fields)
for f in sorted((ROOT / "tests").glob("test_*.py")):
    for node in ast.parse(f.read_text()).body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            doc = ast.get_docstring(node) or ""
            fields = {}
            for ln in doc.splitlines():
                m = re.match(r"(Scenario|Test|Mock|Behaviour|Assert):\s*(.*)", ln)
                if m:
                    fields[m.group(1)] = m.group(2)
            ids = re.findall(r"(?<![A-Za-z0-9])([PNE]\d{2})(?![0-9])", node.name + "_")
            ids = sorted(set(re.findall(r"[PNE]\d{2}", node.name)))
            tests.append((f.stem, node.name, ids, fields))
tests_by_id = {}
for _, name, ids, _ in tests:
    for i in ids:
        tests_by_id.setdefault(i, []).append(name)

# ------------------------------------------------------------------ 5. verification sheet
HEAD = Font(name="Arial", bold=True, color="FFFFFF", size=10)
FILL = PatternFill("solid", fgColor="1F3864")
BODY = Font(name="Arial", size=9)
WRAP = Alignment(wrap_text=True, vertical="top")
GREEN, RED = PatternFill("solid", fgColor="E2F0D9"), PatternFill("solid", fgColor="F8CBAD")


def sheet(ws, headers, rows, widths):
    ws.append(headers)
    for c in ws[1]:
        c.font, c.fill, c.alignment = HEAD, FILL, Alignment(wrap_text=True, vertical="center")
    for r in rows:
        ws.append(r)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.font, c.alignment = BODY, WRAP
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions


order = [f"P{i:02d}" for i in range(1, 18)] + [f"N{i:02d}" for i in range(1, 19)] + \
        [f"E{i:02d}" for i in range(1, 7)] + sorted(k for k in results if k.startswith("A"))
category = {"P": "Positive", "N": "Negative", "E": "Exception", "A": "Additional"}
rows, md_rows = [], []
for sid in order:
    r = results.get(sid)
    pyt = ", ".join(tests_by_id.get(sid, [])) or "(Swagger-only additional check)"
    if r is None:
        rows.append([sid, category[sid[0]], "", "", "", "", "No", "", "No", "", "", pyt])
        continue
    lvl = r["log_expect"][0] if r["log_expect"] else ""
    entry = r["log_line"]
    rows.append([sid, category[sid[0]], r["title"], f'{r["method"]} {r["path"]}', r["expected"], r["actual"],
                 "Yes", r["screenshot"], "Yes" if r["log_verified"] else "No", lvl, entry, pyt])
    md_rows.append(f'| {sid} | {r["title"]} | {r["method"]} {r["path"]} | {r["expected"]} / {r["actual"]} | Yes | '
                   f'`{r["screenshot"]}` | {"Yes" if r["log_verified"] else "No"} | {lvl} | '
                   f'`{entry[:150].replace("|", "/")}` | {pyt} |')

wb = Workbook()
ws = wb.active
ws.title = "Scenario Verification"
sheet(ws, ["Scenario ID", "Category", "Scenario", "Endpoint", "Expected HTTP", "Actual HTTP", "Executed (Yes/No)",
           "Screenshot filename", "Log verified (Yes/No)", "Log level", "Log entry (from logs/application.log)",
           "Pytest test(s) covering it"], rows, [10, 11, 42, 26, 9, 9, 10, 46, 10, 9, 90, 46])
last = ws.max_row
for row in range(2, last + 1):
    ok = ws.cell(row, 5).value == ws.cell(row, 6).value and ws.cell(row, 9).value == "Yes"
    ws.cell(row, 9).fill = GREEN if ws.cell(row, 9).value == "Yes" else RED
    ws.cell(row, 7).fill = GREEN if ws.cell(row, 7).value == "Yes" else RED

ws2 = wb.create_sheet("Pytest Traceability")
prow = []
for file, name, ids, fields in tests:
    prow.append([file + ".py", name, ", ".join(ids) or fields.get("Scenario", ""),
                 outcome.get((file, name), "NOT RUN"), fields.get("Test", ""), fields.get("Assert", "")])
sheet(ws2, ["Test file", "Test name (Pytest execution)", "Scenario", "Result", "What is executed", "Assertion evidence"],
      prow, [22, 58, 38, 10, 60, 80])
for row in range(2, ws2.max_row + 1):
    ws2.cell(row, 4).fill = GREEN if ws2.cell(row, 4).value == "PASSED" else RED

ws3 = wb.create_sheet("MagicMock Traceability")
mrows = [[name, fields.get("Scenario", ""), fields.get("Mock", ""), fields.get("Behaviour", ""),
          fields.get("Assert", ""), outcome.get((file, name), "NOT RUN")]
         for file, name, ids, fields in tests if file == "test_mocking"]
sheet(ws3, ["Test", "Scenario", "MagicMock configuration", "Simulated behaviour", "Test assertion", "Result"],
      mrows, [48, 42, 60, 60, 70, 10])
for row in range(2, ws3.max_row + 1):
    ws3.cell(row, 6).fill = GREEN if ws3.cell(row, 6).value == "PASSED" else RED

ws4 = wb.create_sheet("Summary")
ws4.append(["Metric", "Value"])
summary = [
    ("Positive scenarios executed (P01-P17)", '=COUNTIFS(\'Scenario Verification\'!B:B,"Positive",\'Scenario Verification\'!G:G,"Yes")'),
    ("Negative scenarios executed (N01-N18)", '=COUNTIFS(\'Scenario Verification\'!B:B,"Negative",\'Scenario Verification\'!G:G,"Yes")'),
    ("Exception scenarios executed (E01-E06)", '=COUNTIFS(\'Scenario Verification\'!B:B,"Exception",\'Scenario Verification\'!G:G,"Yes")'),
    ("Additional scenarios executed", '=COUNTIFS(\'Scenario Verification\'!B:B,"Additional",\'Scenario Verification\'!G:G,"Yes")'),
    ("Scenarios with log entry verified", '=COUNTIF(\'Scenario Verification\'!I:I,"Yes")'),
    ("Scenarios where actual HTTP = expected HTTP", "=SUMPRODUCT(--('Scenario Verification'!E2:E%d='Scenario Verification'!F2:F%d))" % (last, last)),
    ("Pytest tests PASSED", "=COUNTIF('Pytest Traceability'!D:D,\"PASSED\")"),
    ("Pytest tests FAILED", "=COUNTIF('Pytest Traceability'!D:D,\"FAILED\")"),
]
for label, formula in summary:
    ws4.append([label, formula])
ws4.append([])
ws4.append(["Note", "Screenshots/log lines/Pytest results are produced by running scripts/run_swagger_scenarios.py "
                   "and scripts/generate_evidence.py; nothing in this sheet was typed in by hand."])
for c in ws4[1]:
    c.font, c.fill = HEAD, FILL
for row in ws4.iter_rows(min_row=2):
    for c in row:
        c.font = BODY
ws4.column_dimensions["A"].width = 50
ws4.column_dimensions["B"].width = 100
wb.save(SUB / "Scenario_Verification_Sheet.xlsx")

md = ["# Scenario Verification Sheet\n",
      "Traceability: **Scenario execution -> Swagger screenshot -> application.log entry**; for automated tests: "
      "**Pytest execution -> test result -> assertion evidence**; for mocks: **MagicMock configuration -> simulated behaviour -> assertion**.\n",
      "Screenshot paths are relative to `Swagger_Screenshots/`. Log entries are copied from `Logs/application.log` "
      "by the run script. Scenarios `A01+` are additional checks beyond the mandatory list.\n",
      "| ID | Scenario | Endpoint | Expected / Actual HTTP | Executed | Screenshot | Log verified | Level | Log entry | Pytest test(s) |",
      "|---|---|---|---|---|---|---|---|---|---|", *md_rows,
      "\n## Pytest execution -> result -> assertion evidence\n",
      "| Test file | Test | Scenario | Result | Assertion evidence |", "|---|---|---|---|---|"]
md += [f"| {r[0]} | `{r[1]}` | {r[2]} | {r[3]} | {r[5]} |" for r in prow]
md += ["\n## MagicMock configuration -> simulated behaviour -> assertion\n",
       "| Test | MagicMock configuration | Simulated behaviour | Assertion | Result |", "|---|---|---|---|---|"]
md += [f"| `{r[0]}` | {r[2]} | {r[3]} | {r[4]} | {r[5]} |" for r in mrows]
(SUB / "Scenario_Verification_Sheet.md").write_text("\n".join(md) + "\n", encoding="utf-8")

(PYTEST / "pytest_summary.md").write_text(
    f"# Pytest Test Summary\n\nCommand: `pytest -v`\n\n| Metric | Count |\n|---|---|\n| Tests run | {total} |\n"
    f"| Passed | {total - failures - errors - skipped} |\n| Failed | {failures + errors} |\n| Skipped | {skipped} |\n\n"
    + "| File | Tests | Passed |\n|---|---|---|\n"
    + "\n".join(f"| {f}.py | {sum(1 for k in outcome if k[0]==f)} | {sum(1 for k,v in outcome.items() if k[0]==f and v=='PASSED')} |"
                for f in sorted({k[0] for k in outcome})) + "\n", encoding="utf-8")
print("verification sheet rows:", len(rows), "| pytest:", total, "tests,", failures + errors, "failed")
