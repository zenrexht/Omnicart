"""Service d'envoi d'emails avec code à 6 chiffres.

En développement (SMTP_USER non configuré), les codes sont affichés dans les logs.
En production, configurez SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD dans .env.
"""
import asyncio
import logging
import random
import smtplib
import string
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config import settings

logger = logging.getLogger(__name__)

SMTP_HOST: str = getattr(settings, "smtp_host", "smtp.gmail.com")
SMTP_PORT: int = int(getattr(settings, "smtp_port", 587))
SMTP_USER: str = getattr(settings, "smtp_user", "")
SMTP_PASSWORD: str = getattr(settings, "smtp_password", "")
EMAIL_FROM: str = getattr(settings, "email_from", "noreply@omnicart.ht")
APP_NAME: str = "OmniCart"


def generate_6digit_code() -> str:
    return "".join(random.choices(string.digits, k=6))


def _send_sync(to_email: str, subject: str, html_body: str) -> None:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = EMAIL_FROM
    msg["To"] = to_email
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
        server.ehlo()
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.sendmail(EMAIL_FROM, to_email, msg.as_string())


async def send_email(to_email: str, subject: str, html_body: str) -> None:
    if not SMTP_USER or not SMTP_PASSWORD:
        # Mode développement : affiche le code dans les logs
        logger.warning("=" * 60)
        logger.warning(f"[EMAIL DEV] À : {to_email}")
        logger.warning(f"[EMAIL DEV] Sujet : {subject}")
        # Extraire le code du corps HTML pour le log
        import re
        match = re.search(r"<span[^>]*>(\d{6})</span>", html_body)
        if match:
            logger.warning(f"[EMAIL DEV] CODE 6 CHIFFRES : {match.group(1)}")
        logger.warning("=" * 60)
        return

    try:
        await asyncio.to_thread(_send_sync, to_email, subject, html_body)
        logger.info(f"Email envoyé à {to_email}")
    except Exception as exc:
        # Log code if present so admin can retrieve it manually
        import re
        match = re.search(r"<span[^>]*>(\d{6})</span>", html_body)
        if match:
            logger.error(
                f"Échec envoi email à {to_email} : {exc} "
                f"— CODE MANUEL : {match.group(1)}"
            )
        else:
            logger.error(f"Échec envoi email à {to_email} : {exc}")
        raise


def _code_block(code: str) -> str:
    """Rendu HTML du code à 6 chiffres."""
    digits = "".join(
        f'<span style="display:inline-block;width:44px;height:52px;line-height:52px;'
        f'text-align:center;font-size:28px;font-weight:700;color:#1f2937;'
        f'background:#f9fafb;border:2px solid #e5e7eb;border-radius:8px;margin:0 3px">{d}</span>'
        for d in code
    )
    return f'<div style="text-align:center;margin:28px 0">{digits}</div>'


def _email_wrapper(title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="fr">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f3f4f6;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif">
  <table width="100%" cellpadding="0" cellspacing="0" style="padding:40px 16px">
    <tr><td align="center">
      <table width="100%" style="max-width:520px;background:#fff;border-radius:16px;
             border:1px solid #e5e7eb;padding:40px 36px">
        <tr><td>
          <!-- Header -->
          <div style="text-align:center;margin-bottom:32px">
            <div style="display:inline-block;background:#f97316;border-radius:12px;
                        padding:12px 18px;color:#fff;font-size:22px;font-weight:800">
              BuyMore<span style="color:#fde68a">Easy</span>
            </div>
          </div>
          <!-- Title -->
          <h1 style="margin:0 0 8px;font-size:17px;font-weight:700;color:#111827">{title}</h1>
          <!-- Body -->
          {body}
          <!-- Footer -->
          <p style="margin-top:32px;font-size:12px;color:#9ca3af;border-top:1px solid #f3f4f6;
                    padding-top:16px">
            Cet email a été envoyé par {APP_NAME}. Si vous n'êtes pas à l'origine de cette
            demande, ignorez simplement cet email.
          </p>
        </td></tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""


async def send_verification_email(to_email: str, first_name: str, code: str) -> None:
    subject = f"{APP_NAME} – Vérifiez votre adresse email"
    body = f"""
<p style="color:#374151;font-size:15px">Bonjour <strong>{first_name}</strong>,</p>
<p style="color:#374151;font-size:15px">
  Merci de vous être inscrit sur <strong>{APP_NAME}</strong> !<br>
  Entrez le code ci-dessous dans l'application pour valider votre adresse email :
</p>
{_code_block(code)}
<p style="color:#6b7280;font-size:13px;text-align:center">
  Ce code expire dans <strong>15 minutes</strong>.
</p>"""
    await send_email(to_email, subject, _email_wrapper("Confirmez votre email", body))


async def send_password_reset_email(to_email: str, first_name: str, code: str) -> None:
    subject = f"{APP_NAME} – Réinitialisation de mot de passe"
    body = f"""
<p style="color:#374151;font-size:15px">Bonjour <strong>{first_name}</strong>,</p>
<p style="color:#374151;font-size:15px">
  Vous avez demandé à réinitialiser votre mot de passe.<br>
  Utilisez ce code dans l'application :
</p>
{_code_block(code)}
<p style="color:#6b7280;font-size:13px;text-align:center">
  Ce code expire dans <strong>15 minutes</strong>.
</p>"""
    await send_email(to_email, subject, _email_wrapper("Réinitialisation du mot de passe", body))


async def send_tracking_email(
    to_email: str,
    first_name: str,
    order_ref: str,
    tracking_code: str,
    tracking_url: str,
) -> None:
    """Email envoyé au client quand un livreur prend en charge son colis."""
    subject = f"Votre colis est en chemin — {order_ref}"
    body = f"""
<p style="color:#374151;font-size:15px">Bonjour <strong>{first_name}</strong>,</p>
<p style="color:#374151;font-size:15px">
  Bonne nouvelle ! Un livreur a pris en charge votre commande <strong>#{order_ref}</strong>.<br>
  Vous pouvez suivre votre colis en temps réel avec le code ci-dessous :
</p>
<div style="text-align:center;margin:28px 0">
  <div style="display:inline-block;background:#fff7ed;border:2px solid #f97316;
              border-radius:12px;padding:16px 32px">
    <p style="margin:0 0 6px;font-size:12px;color:#9ca3af;text-transform:uppercase;
              letter-spacing:1px">Code de suivi</p>
    <p style="margin:0;font-size:28px;font-weight:800;color:#ea580c;
              letter-spacing:4px;font-family:monospace">{tracking_code}</p>
  </div>
</div>
<div style="text-align:center;margin:20px 0">
  <a href="{tracking_url}"
     style="display:inline-block;background:#f97316;color:#fff;text-decoration:none;
            font-weight:700;font-size:15px;padding:14px 32px;border-radius:50px">
    Suivre mon colis en direct
  </a>
</div>
<p style="color:#6b7280;font-size:13px;text-align:center">
  Vous recevrez une notification dès la livraison effectuée.
</p>"""
    await send_email(to_email, subject, _email_wrapper("Votre colis est en route !", body))
