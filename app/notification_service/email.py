"""
Email utility — sends emails via SMTP (async).
Configure SMTP credentials in .env file.
"""
import aiosmtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.common.logging_config import get_logger
from app.config import settings

logger = get_logger(__name__)


async def send_email(
    to_email: str,
    subject: str,
    body_html: str,
    body_text: str | None = None,
) -> bool:
    """
    Send an email via SMTP (async).
    Returns True on success, False on failure.
    SMTP credentials are loaded from settings (SMTP_HOST, SMTP_PORT, etc.).
    """
    if not settings.smtp_username or not settings.smtp_password:
        logger.warning("SMTP not configured — skipping email send", to=to_email, subject=subject)
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{settings.email_from_name} <{settings.email_from}>"
        msg["To"] = to_email

        if body_text:
            msg.attach(MIMEText(body_text, "plain"))
        msg.attach(MIMEText(body_html, "html"))

        await aiosmtplib.send(
            msg,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_username,
            password=settings.smtp_password,
            start_tls=True,
        )

        logger.info("Email sent successfully", to=to_email, subject=subject)
        return True

    except Exception as exc:
        logger.error("Failed to send email", to=to_email, subject=subject, error=str(exc))
        return False


def build_task_assignment_email(assignee_name: str, task_title: str, project_name: str) -> tuple[str, str]:
    """Build HTML + plain text email for task assignment notification."""
    subject = f"[STWAS] New Task Assigned: {task_title}"
    html = f"""
    <html><body style="font-family: Arial, sans-serif; color: #333;">
      <h2 style="color:#4F46E5;">You have a new task!</h2>
      <p>Hi <strong>{assignee_name}</strong>,</p>
      <p>You have been assigned a new task in project <strong>{project_name}</strong>:</p>
      <div style="background:#f5f5f5;padding:12px;border-left:4px solid #4F46E5;margin:16px 0;">
        <strong>{task_title}</strong>
      </div>
      <p>Please log in to <a href="#">STWAS</a> to view full details.</p>
      <hr/>
      <small style="color:#888;">This is an automated notification from STWAS.</small>
    </body></html>
    """
    text = f"Hi {assignee_name},\n\nYou have been assigned task: '{task_title}' in project '{project_name}'.\n\nLogin to STWAS to view details."
    return subject, html


def build_due_date_reminder_email(assignee_name: str, task_title: str, due_date: str) -> tuple[str, str]:
    """Build email for due date reminder."""
    subject = f"[STWAS] Task Due Soon: {task_title}"
    html = f"""
    <html><body style="font-family: Arial, sans-serif; color: #333;">
      <h2 style="color:#DC2626;">Task Due Soon!</h2>
      <p>Hi <strong>{assignee_name}</strong>,</p>
      <p>This is a reminder that the following task is due on <strong>{due_date}</strong>:</p>
      <div style="background:#fff3cd;padding:12px;border-left:4px solid #DC2626;margin:16px 0;">
        <strong>{task_title}</strong>
      </div>
      <p>Please ensure it's completed on time.</p>
      <hr/>
      <small style="color:#888;">This is an automated notification from STWAS.</small>
    </body></html>
    """
    text = f"Hi {assignee_name},\n\nTask '{task_title}' is due on {due_date}. Please complete it on time."
    return subject, html
