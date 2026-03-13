import csv
from datetime import datetime
from pathlib import Path

LOG_DIR = Path("logs")
LOG_TXT = LOG_DIR / "notification_log.txt"
LOG_CSV = LOG_DIR / "notification_log.csv"


def init_logs():
    LOG_DIR.mkdir(exist_ok=True)
    if not LOG_CSV.exists():
        with open(LOG_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "name", "email", "mode", "missing", "status"])


def log(name: str, email: str, mode: str, missing: list, status: str):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    missing_str = "; ".join(missing) if missing else "-"

    with open(LOG_TXT, "a", encoding="utf-8") as f:
        f.write(f"{timestamp} | {name} | {email} | {mode} | {missing_str} | {status}\n")

    with open(LOG_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([timestamp, name, email, mode, missing_str, status])
