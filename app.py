import os
import sys
import csv
import json
import threading
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for
from dotenv import load_dotenv

load_dotenv()

# Make sure core modules are importable
sys.path.insert(0, str(Path(__file__).parent))

from core.email_sender import EmailSender, validate_email_env
from core.excel_reader import load_customers, get_missing_documents
from core.logger import init_logs, log, LOG_CSV
from core.message_builder import build_missing_docs_message, build_initial_notice_message

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = "data"
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10MB

EXCEL_PATH = Path("data/customers.xlsx")

# ── Send job state (simple in-memory for local use) ──────────────────────────
send_state = {
    "running": False,
    "log": [],
    "sent": 0,
    "skipped": 0,
    "failed": 0,
    "done": False,
}


def reset_state():
    send_state.update(running=False, log=[], sent=0, skipped=0, failed=0, done=False)


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    has_file = EXCEL_PATH.exists()
    customers = []
    load_error = None
    if has_file:
        try:
            df = load_customers(str(EXCEL_PATH))
            for _, row in df.iterrows():
                missing = get_missing_documents(row)
                customers.append({
                    "name": str(row["Name"]).strip(),
                    "email": str(row["Email"]).strip(),
                    "missing": missing,
                    "has_missing": len(missing) > 0,
                })
        except Exception as e:
            load_error = str(e)
    return render_template("index.html",
                           has_file=has_file,
                           customers=customers,
                           load_error=load_error,
                           excel_path=str(EXCEL_PATH))


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400
    f = request.files["file"]
    if not f.filename.endswith((".xlsx", ".xls")):
        return jsonify({"error": "Only .xlsx files are supported"}), 400
    Path(app.config["UPLOAD_FOLDER"]).mkdir(exist_ok=True)
    f.save(str(EXCEL_PATH))
    return jsonify({"ok": True})


@app.route("/preview")
def preview():
    mode = request.args.get("mode", "reminder")
    if not EXCEL_PATH.exists():
        return jsonify({"error": "No Excel file uploaded"}), 400
    try:
        df = load_customers(str(EXCEL_PATH))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    previews = []
    for _, row in df.iterrows():
        name = str(row["Name"]).strip()
        email = str(row["Email"]).strip()
        if not email or email.lower() == "nan":
            continue
        if mode == "reminder":
            missing = get_missing_documents(row)
            if not missing:
                continue
            subject, body, _ = build_missing_docs_message(name, missing)
        else:
            subject, body, _ = build_initial_notice_message(name)
        previews.append({"name": name, "email": email, "subject": subject, "body": body})
    return jsonify(previews)


@app.route("/send", methods=["POST"])
def send():
    if send_state["running"]:
        return jsonify({"error": "A send is already in progress"}), 400

    data = request.json or {}
    mode = data.get("mode", "reminder")
    dry_run = data.get("dry_run", False)

    errors = validate_email_env()
    if errors:
        return jsonify({"error": "Invalid .env config:\n" + "\n".join(errors)}), 400

    if not EXCEL_PATH.exists():
        return jsonify({"error": "No Excel file uploaded"}), 400

    reset_state()
    send_state["running"] = True

    def run_send():
        init_logs()
        try:
            df = load_customers(str(EXCEL_PATH))
        except Exception as e:
            send_state["log"].append({"status": "error", "msg": str(e)})
            send_state["running"] = False
            send_state["done"] = True
            return

        sender = EmailSender()
        if not dry_run:
            try:
                sender.connect()
            except Exception as e:
                send_state["log"].append({"status": "error", "msg": f"SMTP connect failed: {e}"})
                send_state["running"] = False
                send_state["done"] = True
                return

        try:
            for _, row in df.iterrows():
                name = str(row["Name"]).strip()
                email = str(row["Email"]).strip()

                if not email or email.lower() == "nan":
                    send_state["log"].append({"status": "skipped", "name": name, "email": "-", "msg": "No email"})
                    send_state["skipped"] += 1
                    continue

                if mode == "reminder":
                    missing = get_missing_documents(row)
                    if not missing:
                        send_state["skipped"] += 1
                        continue
                    subject, body, html_body = build_missing_docs_message(name, missing)
                else:
                    missing = []
                    subject, body, html_body = build_initial_notice_message(name)

                if dry_run:
                    send_state["log"].append({"status": "dry", "name": name, "email": email, "subject": subject, "body": body})
                    continue

                status = sender.send(email, subject, body, html_body=html_body, name=name)
                log(name, email, mode, missing, status)

                if status == "SENT":
                    send_state["sent"] += 1
                    send_state["log"].append({"status": "sent", "name": name, "email": email})
                else:
                    send_state["failed"] += 1
                    send_state["log"].append({"status": "failed", "name": name, "email": email, "msg": status})
        finally:
            if not dry_run:
                sender.close()
            send_state["running"] = False
            send_state["done"] = True

    threading.Thread(target=run_send, daemon=True).start()
    return jsonify({"ok": True})


@app.route("/status")
def status():
    return jsonify(send_state)


@app.route("/logs")
def logs():
    rows = []
    if LOG_CSV.exists():
        with open(LOG_CSV, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        rows.reverse()  # newest first
    return jsonify(rows)


if __name__ == "__main__":
    Path("data").mkdir(exist_ok=True)
    app.run(debug=True, port=5000)