import os
import smtplib
import time
from email.message import EmailMessage


def validate_email_env() -> list[str]:
    """
    Validate that all required email env vars are present and correctly typed.
    Returns a list of error strings (empty = all good).
    """
    errors = []
    required = ["SMTP_SERVER", "EMAIL_USERNAME", "EMAIL_PASSWORD", "FROM_EMAIL"]
    for key in required:
        if not os.getenv(key):
            errors.append(f"  • {key} is missing or empty")

    port_raw = os.getenv("SMTP_PORT", "465")
    try:
        port = int(port_raw)
        if not (1 <= port <= 65535):
            errors.append(f"  • SMTP_PORT must be between 1 and 65535 (got {port})")
    except ValueError:
        errors.append(f"  • SMTP_PORT must be a number (got '{port_raw}')")

    retries_raw = os.getenv("MAX_RETRIES", "3")
    try:
        int(retries_raw)
    except ValueError:
        errors.append(f"  • MAX_RETRIES must be a number (got '{retries_raw}')")

    delay_raw = os.getenv("RETRY_DELAY_SECONDS", "5")
    try:
        int(delay_raw)
    except ValueError:
        errors.append(f"  • RETRY_DELAY_SECONDS must be a number (got '{delay_raw}')")

    throttle_raw = os.getenv("THROTTLE_SECONDS", "1")
    try:
        float(throttle_raw)
    except ValueError:
        errors.append(f"  • THROTTLE_SECONDS must be a number (got '{throttle_raw}')")

    return errors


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
        print(f"🔇 Connecting to {self.smtp_server}:{self.smtp_port}")
        self.server = smtplib.SMTP_SSL(self.smtp_server, self.smtp_port)
        self.server.login(self.username, self.password)

    def close(self):
        if self.server:
            try:
                self.server.quit()
            except Exception:
                pass
            finally:
                self.server = None

    def _send_once(self, to_email: str, subject: str, body: str, html_body: str | None = None):
        msg = EmailMessage()
        msg["From"] = self.from_email
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)
        if html_body:
            msg.add_alternative(html_body, subtype="html")
        self.server.send_message(msg)

    def _reconnect(self) -> bool:
        """Attempt to reconnect. Returns True on success, False on failure."""
        print(f"⚠️  Connection lost, reconnecting...")
        try:
            self.close()
            self.connect()
            return True
        except Exception as e:
            print(f"⚠️  Reconnect failed: {e}")
            return False

    def send(self, to_email: str, subject: str, body: str, html_body: str | None = None, name: str = "") -> str:
        """Send with retry logic. Returns 'SENT' or 'FAILED: <reason>'."""
        label = f"{name} " if name else ""

        for attempt in range(1, self.max_retries + 1):
            try:
                self._send_once(to_email, subject, body, html_body)
                time.sleep(self.throttle)
                return "SENT"

            except smtplib.SMTPServerDisconnected:
                # Reconnect and immediately retry in the same attempt slot
                if self._reconnect():
                    try:
                        self._send_once(to_email, subject, body, html_body)
                        time.sleep(self.throttle)
                        return "SENT"
                    except Exception as e:
                        print(f"⚠️  {label}attempt {attempt}/{self.max_retries} after reconnect: {e}")
                else:
                    print(f"⚠️  {label}attempt {attempt}/{self.max_retries}: could not reconnect")

            except smtplib.SMTPRecipientsRefused:
                # No point retrying a refused address
                return f"FAILED: address refused by server ({to_email})"

            except smtplib.SMTPAuthenticationError:
                # Credentials wrong — retrying won't help
                return "FAILED: authentication error — check EMAIL_USERNAME and EMAIL_PASSWORD"

            except Exception as e:
                print(f"⚠️  {label}attempt {attempt}/{self.max_retries}: {e}")

            if attempt < self.max_retries:
                time.sleep(self.retry_delay)

        return "FAILED: max retries exceeded"