from src.infrastructure.repositories.files_repository import FilesRepository
from src.infrastructure.repositories.s3_repository import S3Repository
from src.infrastructure.repositories.user_files_repository import UserFilesRepository


async def get_user_files_repository() -> UserFilesRepository:
    return UserFilesRepository(FilesRepository(), S3Repository())
