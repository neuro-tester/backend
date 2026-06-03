import logging

import httpx

from src.application.dto.access_requests import AccessRequestData
from src.application.interfaces.notifications import INotificationService
from src.config import config

logger = logging.getLogger(__name__)


class TelegramNotificationService(INotificationService):
    """Отправляет уведомления в Telegram через Bot API."""

    async def send_access_request_created(self, request: AccessRequestData) -> None:
        if config.TG_BOT_TOKEN == "unset" or config.TG_CHAT_ID == "unset":
            logger.info("Telegram notification skipped: TG_BOT_TOKEN or TG_CHAT_ID is not configured")
            return

        text = (
            f"Новая заявка #{request.id}\n\n"
            f"Имя: {request.name}\n"
            f"Компания: {request.company or '-'}\n"
            f"Email: {request.email}\n"
            f"Телефон: {request.phone}\n"
            f"Формат: {request.format}\n"
            f"\nКомментарий:\n{request.comment or '-'}\n\n"
            f"https://inapt.alekhin.mocsow/admin/access-requests/{request.id}"
        )
        url = f"https://api.telegram.org/bot{config.TG_BOT_TOKEN}/sendMessage"

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                url,
                json={
                    "chat_id": config.TG_CHAT_ID,
                    "text": text,
                    "disable_web_page_preview": True,
                },
            )
            response.raise_for_status()
