
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
import threading
from typing import List, Optional
from dotenv import load_dotenv

load_dotenv()

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
FROM_EMAIL = os.getenv("FROM_EMAIL", SMTP_USER)

def send_email_background(to_email: str, subject: str, html_content: str):
    """
    Envoie un email en arrière-plan sans bloquer le thread principal.
    """
    thread = threading.Thread(target=_send_email_sync, args=(to_email, subject, html_content))
    thread.start()

def _send_email_sync(to_email: str, subject: str, html_content: str):
    try:
        if not SMTP_USER or not SMTP_PASSWORD:
            print(f"⚠️ SMTP non configuré. Email vers {to_email} non envoyé.")
            return

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = FROM_EMAIL
        msg["To"] = to_email

        # Version HTML
        part2 = MIMEText(html_content, "html")
        msg.attach(part2)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(FROM_EMAIL, to_email, msg.as_string())
            
        print(f"✅ Email envoyé à {to_email}")

    except Exception as e:
        print(f"❌ Erreur envoi email à {to_email}: {e}")

def send_booking_confirmation(to_email: str, order_data: dict):
    # TODO: Appel template
    pass
