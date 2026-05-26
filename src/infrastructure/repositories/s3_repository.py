import logging
import uuid
from io import BytesIO
from typing import BinaryIO

from src.application.interfaces.storage import IS3Repository
from src.infrastructure.database.s3_connection import get_s3_client

logger = logging.getLogger(__name__)


class S3Repository(IS3Repository):
    BUCKET_NAME = "iat"

    @staticmethod
    async def create_filename(file_name: str, file_ext: str) -> str:
        """
        Формирует уникальное имя файла для S3.

        Args:
            file_name: Базовое имя файла без уникального суффикса.
            file_ext: Расширение файла без точки.

        Returns:
            Имя файла с коротким UUID-суффиксом и расширением.
        """
        return f"{file_name}_{str(uuid.uuid4()).split('-')[0]}.{file_ext}"

    async def upload_file(
            self,
            file: BinaryIO,
            file_name: str,
            content_type: str | None = None,
            size: int | None = None,
    ) -> dict:
        """
        Загружает файловый поток в S3 и возвращает его метаданные.

        Args:
            file: Файловый поток с содержимым.
            file_name: Ключ файла в бакете.
            content_type: MIME-тип файла, если известен.
            size: Размер файла в байтах, если известен.

        Returns:
            Словарь с внутренним URI, ключом файла, MIME-типом и размером.
        """
        # Определение ключа файла
        file_key = file_name

        async for s3_client in get_s3_client():
            # Перематываем поток файла, чтобы начать с начала
            file.seek(0)

            # Загружаем файл
            logger.debug("s3_upload_started bucket=%s key=%s content_type=%s size=%s", self.BUCKET_NAME, file_key, content_type, size)
            await s3_client.upload_fileobj(file, self.BUCKET_NAME, file_key)
            logger.debug("s3_upload_completed bucket=%s key=%s", self.BUCKET_NAME, file_key)

            return {
                "strict_url": f"s3://{self.BUCKET_NAME}/{file_key}",
                "file_key": file_key,
                "content_type": content_type,
                "size": size,
            }

    async def upload(
            self,
            filename: str,
            content,
            content_type: str | None = None,
            size: int | None = None,
    ) -> str:
        """
        Загружает файл через storage-порт и возвращает внутренний URI объекта.

        Args:
            filename: Ключ файла в бакете.
            content: Файловый поток с содержимым.
            content_type: MIME-тип файла, если известен.
            size: Размер файла в байтах, если известен.

        Returns:
            Внутренний URI загруженного файла.
        """
        file_info = await self.upload_file(content, filename, content_type=content_type, size=size)
        return file_info["strict_url"]

    async def upload_buffer(self, buffer: BytesIO | bytes, file_name: str, file_ext: str) -> dict:
        """
        Загружает байтовый буфер в S3 и возвращает метаданные объекта.

        Args:
            buffer: Байты или BytesIO с содержимым файла.
            file_name: Базовое имя файла.
            file_ext: Расширение файла без точки.

        Returns:
            Словарь с presigned URL и фактическим именем файла в S3.
        """
        file_key = await self.create_filename(file_name, file_ext)

        if isinstance(buffer, bytes):
            buffer = BytesIO(buffer)

        async for s3_client in get_s3_client():
            buffer.seek(0)

            logger.debug("s3_upload_buffer_started bucket=%s key=%s", self.BUCKET_NAME, file_key)
            await s3_client.upload_fileobj(buffer, self.BUCKET_NAME, file_key)

            # Генерация временной ссылки для доступа
            file_url = await self.generate_presigned_url(s3_client, file_key)
            logger.debug("s3_upload_buffer_completed bucket=%s key=%s", self.BUCKET_NAME, file_key)

            # Возвращаем метаданные
            return {
                "url": file_url,
                "filename": file_key,
            }

    async def get_file(self, file_key: str):
        """
        Получает содержимое файла из S3.

        Args:
            file_key: Ключ файла в бакете.

        Returns:
            Байтовое содержимое файла.
        """
        async for s3_client in get_s3_client():
            logger.debug("s3_get_object_started bucket=%s key=%s", self.BUCKET_NAME, file_key)
            response = await s3_client.get_object(Bucket=self.BUCKET_NAME, Key=file_key)
            file_bytes = await response['Body'].read()
            logger.debug("s3_get_object_completed bucket=%s key=%s size=%s", self.BUCKET_NAME, file_key, len(file_bytes))
            return file_bytes

    async def download(self, file_key: str) -> bytes:
        """
        Скачивает файл из S3 через storage-порт.

        Args:
            file_key: Ключ файла в бакете.

        Returns:
            Байтовое содержимое файла.
        """
        return await self.get_file(file_key)

    async def generate_url(self, file_key: str, expiration: int = 3600):
        """
        Генерирует presigned URL для объекта S3.

        Args:
            file_key: Ключ файла в бакете.
            expiration: Время жизни ссылки в секундах.

        Returns:
            Presigned URL для чтения объекта.
        """
        async for s3_client in get_s3_client():
            logger.debug("s3_generate_url bucket=%s key=%s expiration=%s", self.BUCKET_NAME, file_key, expiration)
            return await s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.BUCKET_NAME, "Key": file_key}
            )

    async def generate_presigned_url(self, s3_client, file_key: str, expiration: int = 3600) -> str:
        """
        Генерирует presigned URL с использованием переданного S3-клиента.

        Args:
            s3_client: Асинхронный клиент S3.
            file_key: Ключ файла в бакете.
            expiration: Время жизни ссылки в секундах.

        Returns:
            Presigned URL для чтения объекта.
        """
        return await s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.BUCKET_NAME, "Key": file_key}
        )

    async def delete_file_from_s3(self, file_key: str):
        """
        Удаляет объект из S3.

        Args:
            file_key: Ключ файла в бакете.

        Returns:
            None.
        """
        async for s3_client in get_s3_client():
            logger.debug("s3_delete_started bucket=%s key=%s", self.BUCKET_NAME, file_key)
            await s3_client.delete_object(Bucket=self.BUCKET_NAME, Key=file_key)
            logger.debug("s3_delete_completed bucket=%s key=%s", self.BUCKET_NAME, file_key)

    async def delete(self, file_key: str) -> None:
        """
        Удаляет объект из S3 через storage-порт.

        Args:
            file_key: Ключ файла в бакете.

        Returns:
            None.
        """
        await self.delete_file_from_s3(file_key)
