import re
import sys
import argparse
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from core.email_sender import EmailSender, validate_email_env
from core.logger import init_logs, log
from core.message_builder import build_missing_docs_message, build_initial_notice_message
from core.excel_reader import load_customers, get_missing_documents

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Email notifier for missing accounting documents"
    )
    parser.add_argument(
        "--mode",
        choices=["initial", "reminder"],
        required=True,
        help=(
            "'initial' — sends onboarding notice to all customers\n"
            "'reminder' — sends missing document reminders only to customers with gaps"
        ),
    )
    parser.add_argument(
        "--file",
        default="data/customers.xlsx",
        help="Path to the customers Excel file (default: data/customers.xlsx)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print emails without actually sending them",
    )
    return parser.parse_args()


def validate_env():
    errors = validate_email_env()
    if errors:
        print("❌ Configuration errors in .env:")
        for e in errors:
            print(e)
        print("\n   Copy .env.example to .env and fill in your credentials.")
        sys.exit(1)


def run(args):
    validate_env()
    init_logs()

    df = load_customers(args.file)
    sender = EmailSender()

    if not args.dry_run:
        try:
            sender.connect()
        except Exception as e:
            print(f"❌ Could not connect to SMTP server: {e}")
            print(f"   Check SMTP_SERVER ({sender.smtp_server}) and SMTP_PORT ({sender.smtp_port}) in .env")
            sys.exit(1)

    sent_count = 0
    skipped_count = 0
    failed_count = 0

    try:
        for _, row in df.iterrows():
            name = str(row["Name"]).strip()
            email = str(row["Email"]).strip()

            # Skip missing or invalid emails
            if not email or email.lower() == "nan":
                print(f"⚠️  Skipped (no email): {name}")
                skipped_count += 1
                continue

            if not EMAIL_RE.match(email):
                print(f"⚠️  Skipped (invalid email '{email}'): {name}")
                skipped_count += 1
                continue

            if args.mode == "initial":
                subject, body, html_body = build_initial_notice_message(name)
                missing = []

            elif args.mode == "reminder":
                missing = get_missing_documents(row)
                if not missing:
                    print(f"✔  No missing docs, skipping: {name}")
                    skipped_count += 1
                    continue
                subject, body, html_body = build_missing_docs_message(name, missing)

            # Dry run — just print
            if args.dry_run:
                print(f"\n{'─'*50}")
                print(f"TO:      {email}")
                print(f"SUBJECT: {subject}")
                print(f"BODY:\n{body}")
                continue

            # Actually send
            status = sender.send(email, subject, body, html_body=html_body, name=name)
            log(name, email, args.mode, missing, status)

            icon = "✔" if status == "SENT" else "✗"
            print(f"{icon}  {status}: {name} <{email}>")

            if status == "SENT":
                sent_count += 1
            else:
                failed_count += 1

    finally:
        if not args.dry_run:
            sender.close()

    if args.dry_run:
        print(f"\n✅ Dry run complete — no emails sent.")
    else:
        print(f"\n✅ Done. Sent: {sent_count} | Skipped: {skipped_count} | Failed: {failed_count}")
        if failed_count:
            print(f"   Check logs/notification_log.csv for details on failed sends.")


if __name__ == "__main__":
    args = parse_args()
    run(args)