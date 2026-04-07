import uuid
from io import BytesIO

from fastapi import UploadFile
from src.database.s3_connection import get_s3_client


class S3Repository:
    BUCKET_NAME = "iat"

    @staticmethod
    async def create_filename(file_name: str, file_ext: str) -> str:
        return f"{file_name}_{str(uuid.uuid4()).split('-')[0]}.{file_ext}"

    async def upload_file(self, file: UploadFile, file_name: str, file_ext: str) -> dict:
        # Определение ключа файла
        file_key = await self.create_filename(file_name, file_ext)

        async for s3_client in get_s3_client():
            # Перематываем поток файла, чтобы начать с начала
            file.file.seek(0)

            # Загружаем файл
            await s3_client.upload_fileobj(file.file, self.BUCKET_NAME, file_key)

            # Генерация временной ссылки для доступа
            file_url = await self.generate_presigned_url(s3_client, file_key)

            # Возвращаем метаданные
            return {
                "pressigned_url": file_url,
                "strict_url": f"https://s3.twcstorage.ru/{self.BUCKET_NAME}/{file_key}",
                "filename": file.filename,
                "content_type": file.content_type,
                "size": getattr(file, "size", None),
            }

    async def upload_buffer(self, buffer: BytesIO | bytes, file_name: str, file_ext: str) -> dict:
        file_key = await self.create_filename(file_name, file_ext)

        if isinstance(buffer, bytes):
            buffer = BytesIO(buffer)

        async for s3_client in get_s3_client():
            buffer.seek(0)

            await s3_client.upload_fileobj(buffer, self.BUCKET_NAME, file_key)

            # Генерация временной ссылки для доступа
            file_url = await self.generate_presigned_url(s3_client, file_key)

            # Возвращаем метаданные
            return {
                "url": file_url,
                "filename": file_key,
            }

    async def get_file(self, file_key: str):
        async for s3_client in get_s3_client():
            print(file_key)
            response = await s3_client.get_object(Bucket=self.BUCKET_NAME, Key=file_key)
            file_bytes = BytesIO(await response['Body'].read())
            file_bytes.seek(0)
            return file_bytes

    async def generate_url(self, file_key: str, expiration: int = 3600):
        async for s3_client in get_s3_client():
            return await s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.BUCKET_NAME, "Key": file_key}
            )

    async def generate_presigned_url(self, s3_client, file_key: str, expiration: int = 3600) -> str:
        return await s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.BUCKET_NAME, "Key": file_key}
        )

    async def delete_file_from_s3(self, file_key: str):
        async for s3_client in get_s3_client():
            await s3_client.delete_object(Bucket=self.BUCKET_NAME, Key=file_key)