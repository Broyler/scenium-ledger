# shared/domain/errors.py
from starlette import status


class DomainError(Exception):
    """Базовый класс ошибки доменного уровня."""

    def __init__(
        self,
        message: str,
        http_status: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
    ) -> None:
        self.message = message
        super().__init__(self.message)
        self.http_status = http_status
