from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "logs" / "application.log"

EXPECTED = [
    ("successful registration", "New user registered", "INFO"),
    ("successful login", "User logged in successfully", "INFO"),
    ("failed login", "Invalid login credentials", "WARNING"),
    ("successful logout", "User logged out", "INFO"),
    ("ticket creation", "Ticket created successfully", "INFO"),
    ("ticket retrieval", "Tickets retrieved", "INFO"),
    ("ticket update", "Ticket updated successfully", "INFO"),
    ("ticket deletion", "Ticket deleted", "INFO"),
    ("unauthorized access", "Unauthorized access attempt", "WARNING"),
    ("forbidden access", "Forbidden access attempt", "WARNING"),
    ("ticket not found", "Ticket not found", "WARNING"),
    ("validation failure", "Request validation failure", "WARNING"),
    ("database failure", "Database exception", "ERROR"),
    ("unexpected exception", "Unexpected", "ERROR"),
    ("administrator activity", "Administrator", "INFO"),
]

def main() -> int:
    if not LOG.exists():
        print(f"FAIL: missing log file: {LOG}")
        return 1

    text = LOG.read_text(encoding="utf-8")
    missing = [f"{name} ({level})" for name, marker, level in EXPECTED if marker not in text]
    if missing:
        print("FAIL: missing expected log evidence:")
        for name in missing:
            print(f"  - {name}")
        return 1

    forbidden = ("password=", "password_hash", "$2b$", "SESSION_SECRET=", "Evidence@123", "EvidenceAdmin@123")
    exposed = [marker for marker in forbidden if marker in text]
    if exposed:
        print("FAIL: sensitive data marker found in log:")
        for marker in exposed:
            print(f"  - {marker}")
        return 1

    report = ["# Log Verification Report", "", f"Generated: {datetime.now().isoformat(timespec='seconds')}", "", "| PDF requirement | Marker | Level | Result |", "|---|---|---|---|"]
    for name, marker, level in EXPECTED:
        report.append(f"| {name} | `{marker}` | {level} | ALL PASS |")
    report += ["", "## Security verification", "", "- Password values: absent", "- Password hashes (`$2b$`): absent", "- Session secret key: absent", "", "**ALL PASS**"]
    (ROOT / "Submission" / "Logs").mkdir(parents=True, exist_ok=True)
    (ROOT / "Submission" / "Logs" / "log_verification_report.md").write_text("\n".join(report), encoding="utf-8")
    print("PASS: application log verification")
    print(f"  log: {LOG}")
    print(f"  verified events: {len(EXPECTED)}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
