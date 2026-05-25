from src.domain.services.auth_service import AuthService
from src.domain.services.tests_service import TestsService
from src.domain.services.users_service import UsersService
from src.infrastructure.repositories.auth_repository import AuthRepository
from src.infrastructure.repositories.files_repository import FilesRepository
from src.infrastructure.repositories.s3_repository import S3Repository
from src.infrastructure.repositories.tests_repository import TestsRepository
from src.infrastructure.repositories.users_repository import UsersRepository
from src.infrastructure.repositories.workspaces_repository import WorkspacesRepository


async def get_auth_service() -> AuthService:
    return AuthService(AuthRepository(), UsersRepository(), WorkspacesRepository())


async def get_users_service() -> UsersService:
    return UsersService(AuthRepository(), UsersRepository(), FilesRepository(), S3Repository())


async def get_tests_service() -> TestsService:
    return TestsService(TestsRepository())
