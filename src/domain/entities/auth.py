from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TokenPayload:
    """Полезная нагрузка токена авторизации."""

    user_id: int
    expires_at: int
    jti: str | None = None

    @property
    def is_refresh(self) -> bool:
        return self.jti is not None
