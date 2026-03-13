import os
import smtplib
import time
from email.message import EmailMessage


class EmailSender:
    def __init__(self):
        self.server = None
        self.smtp_server = os.getenv("SMTP_SERVER")
        self.smtp_port = int(os.getenv("SMTP_PORT", "465"))
        self.username = os.getenv("EMAIL_USERNAME")
        self.password = os.getenv("EMAIL_PASSWORD")
        self.from_email = os.getenv("FROM_EMAIL")
        self.max_retries = int(os.getenv("MAX_RETRIES", "3"))
        self.retry_delay = int(os.getenv("RETRY_DELAY_SECONDS", "5"))
        self.throttle = float(os.getenv("THROTTLE_SECONDS", "1"))

    def connect(self):
        print(f"📡 Connecting to {self.smtp_server}:{self.smtp_port}")
        self.server = smtplib.SMTP_SSL(self.smtp_server, self.smtp_port)
        self.server.login(self.username, self.password)

    def close(self):
        if self.server:
            try:
                self.server.quit()
            except Exception:
                pass

    def _send_once(self, to_email: str, subject: str, body: str):
        msg = EmailMessage()
        msg["From"] = self.from_email
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)
        self.server.send_message(msg)

    def send(self, to_email: str, subject: str, body: str, name: str = "") -> str:
        """Send with retry logic. Returns 'SENT' or 'FAILED: <reason>'."""
        for attempt in range(1, self.max_retries + 1):
            try:
                self._send_once(to_email, subject, body)
                time.sleep(self.throttle)
                return "SENT"
            except smtplib.SMTPServerDisconnected:
                print(f"⚠️  Connection lost, reconnecting...")
                try:
                    self.connect()
                except Exception as e:
                    print(f"⚠️  Reconnect failed: {e}")
            except Exception as e:
                label = f"{name} " if name else ""
                print(f"⚠️  {label}attempt {attempt}/{self.max_retries}: {e}")
                if attempt == self.max_retries:
                    return f"FAILED: {e}"
                time.sleep(self.retry_delay)
        return f"FAILED: max retries exceeded"
