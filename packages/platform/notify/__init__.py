"""
Jan Setu · Notify Adapter
──────────────────────────
Push / SMS / email notifications.
Mock mode: logs to stdout. Real mode: FCM / Twilio / SMTP.
"""
from __future__ import annotations

import logging
import os

logger = logging.getLogger("jansetu.notify")


class NotifyAdapter:
    """Send notifications via push, SMS, or email."""

    def __init__(self):
        self._mock = os.environ.get("MOCK_LLM", "true").lower() != "false"

    async def send(
        self,
        recipient_id: str,
        subject: str,
        body: str,
        channel: str = "push",  # push | sms | email
    ) -> bool:
        """Send a notification. Returns True on success."""
        if self._mock:
            logger.info(
                "[NOTIFY MOCK] channel=%s recipient=%s subject=%s",
                channel, recipient_id[:8] + "***", subject,
            )
            return True

        # Real implementations
        try:
            if channel == "sms":
                return await self._send_sms(recipient_id, body)
            elif channel == "email":
                return await self._send_email(recipient_id, subject, body)
            else:
                return await self._send_push(recipient_id, subject, body)
        except Exception as e:
            logger.error("Notification failed: %s", e)
            return False

    async def _send_push(self, token: str, title: str, body: str) -> bool:
        # Firebase Cloud Messaging stub
        return True

    async def _send_sms(self, phone: str, body: str) -> bool:
        # Twilio / MSG91 stub
        return True

    async def _send_email(self, email: str, subject: str, body: str) -> bool:
        # SMTP stub
        return True
