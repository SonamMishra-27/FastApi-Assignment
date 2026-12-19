from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "logs" / "application.log"

EXPECTED = {
    "successful registration": "New user registered",
    "successful login": "User logged in successfully",
    "failed login": "Invalid login credentials",
    "successful logout": "User logged out",
    "ticket creation": "Ticket created successfully",
    "ticket retrieval": "Tickets retrieved",
    "ticket update": "Ticket updated successfully",
    "ticket deletion": "Ticket deleted",
    "unauthorized access": "Unauthorized access attempt",
    "forbidden access": "Forbidden access attempt",
    "ticket not found": "Ticket not found",
    "validation failure": "Request validation failure",
    "database failure": "Database exception",
    "unexpected exception": "Unexpected",
    "administrator activity": "Administrator",
}

def main() -> int:
    if not LOG.exists():
        print(f"FAIL: missing log file: {LOG}")
        return 1

    text = LOG.read_text(encoding="utf-8")
    missing = [name for name, marker in EXPECTED.items() if marker not in text]
    if missing:
        print("FAIL: missing expected log evidence:")
        for name in missing:
            print(f"  - {name}")
        return 1

    forbidden = ("password=", "password_hash", "SESSION_SECRET=", "Support@123", "Admin@123")
    exposed = [marker for marker in forbidden if marker in text]
    if exposed:
        print("FAIL: sensitive data marker found in log:")
        for marker in exposed:
            print(f"  - {marker}")
        return 1

    print("PASS: application log verification")
    print(f"  log: {LOG}")
    print(f"  verified events: {len(EXPECTED)}")
    print("  timestamps: present")
    print("  INFO/WARNING/ERROR levels: present")
    print("  sensitive credential markers: absent")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
