from abc import ABC, abstractmethod

from src.application.dto.access_requests import AccessRequestData


class INotificationService(ABC):
    @abstractmethod
    async def send_access_request_created(self, request: AccessRequestData) -> None:
        """Отправляет уведомление о создании новой заявки на доступ."""
