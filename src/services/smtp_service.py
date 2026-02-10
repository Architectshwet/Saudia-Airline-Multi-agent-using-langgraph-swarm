"""
SMTP Email Service - Handles sending emails via SMTP
"""

import smtplib
import traceback
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List

from src.config.settings import (
    SMTP_FROM_EMAIL,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_USERNAME,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SMTPService:
    """Service class for sending emails via SMTP."""

    def __init__(self):
        """Initialize the SMTP service."""
        self.logger = logger
        self.smtp_host = SMTP_HOST
        self.smtp_port = SMTP_PORT
        self.smtp_username = SMTP_USERNAME
        self.smtp_password = SMTP_PASSWORD
        self.smtp_from_email = SMTP_FROM_EMAIL

    def send_email(
        self,
        to_emails: List[str],
        subject: str,
        html_body: str,
        cc_emails: List[str] = None,
    ) -> dict:
        """
        Send an email via SMTP.

        Args:
            to_emails: List of recipient email addresses
            subject: Email subject
            html_body: HTML email body
            cc_emails: List of CC email addresses (optional)

        Returns:
            dict: {"success": bool, "message": str}
        """
        try:
            # Validate SMTP configuration
            if not self.smtp_username or not self.smtp_password:
                self.logger.error("[send_email] SMTP credentials not configured")
                return {
                    "success": False,
                    "message": "SMTP credentials not configured. Please set SMTP_USERNAME and SMTP_PASSWORD in environment variables.",
                }

            if not self.smtp_from_email:
                self.logger.error("[send_email] SMTP from email not configured")
                return {
                    "success": False,
                    "message": "SMTP from email not configured. Please set SMTP_FROM_EMAIL in environment variables.",
                }

            # Create message
            msg = MIMEMultipart("alternative")
            msg["From"] = self.smtp_from_email
            msg["To"] = ", ".join(to_emails)
            msg["Subject"] = subject

            if cc_emails:
                msg["Cc"] = ", ".join(cc_emails)

            # Attach HTML body
            html_part = MIMEText(html_body, "html", "utf-8")
            msg.attach(html_part)

            # Combine recipients
            all_recipients = to_emails.copy()
            if cc_emails:
                all_recipients.extend(cc_emails)

            self.logger.info(f"[send_email] Sending email to: {', '.join(all_recipients)}")
            self.logger.info(f"[send_email] Subject: {subject}")

            # Connect to SMTP server and send email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()  # Enable TLS encryption
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)

            self.logger.info("[send_email] Email sent successfully")
            return {"success": True, "message": "Email sent successfully"}

        except smtplib.SMTPAuthenticationError as e:
            self.logger.error(f"[send_email] SMTP authentication failed: {e}")
            self.logger.error(traceback.format_exc())
            return {
                "success": False,
                "message": "SMTP authentication failed. Please check SMTP credentials.",
            }

        except smtplib.SMTPException as e:
            self.logger.error(f"[send_email] SMTP error: {e}")
            self.logger.error(traceback.format_exc())
            return {
                "success": False,
                "message": f"Failed to send email via SMTP: {str(e)}",
            }

        except Exception as e:
            self.logger.error(f"[send_email] Unexpected error: {e}")
            self.logger.error(traceback.format_exc())
            return {
                "success": False,
                "message": f"An unexpected error occurred while sending email: {str(e)}",
            }


# Create singleton instance
smtp_service = SMTPService()
