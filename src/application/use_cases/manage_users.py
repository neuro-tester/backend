from src.application.common.exceptions import NotFoundError
from src.application.dto.users import UpdateUserCommand, UserData, UserUpdateData
from src.application.interfaces.repositories import IUsersRepository
from src.application.interfaces.security import IAuthRepository


class GetUsersUseCase:
    def __init__(self, users: IUsersRepository):
        self.users = users

    async def execute(self) -> list[UserData]:
        return await self.users.get_all()


class GetUserUseCase:
    def __init__(self, users: IUsersRepository):
        self.users = users

    async def execute(self, user_id: int) -> UserData:
        user = await self.users.get_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")
        return user


class UpdateUserUseCase:
    def __init__(self, users: IUsersRepository, auth_repository: IAuthRepository):
        self.users = users
        self.auth_repository = auth_repository

    async def execute(self, command: UpdateUserCommand) -> UserData:
        hashed_password = None
        if command.password:
            hashed_password = await self.auth_repository.hash(command.password)

        user = await self.users.update(
            command.user_id,
            UserUpdateData(
                username=command.username,
                email=command.email,
                hashed_password=hashed_password,
            ),
        )
        if not user:
            raise NotFoundError("User not found")
        return user


class DeleteUserUseCase:
    def __init__(self, users: IUsersRepository):
        self.users = users

    async def execute(self, user_id: int) -> UserData:
        user = await self.users.delete(user_id)
        if not user:
            raise NotFoundError("User not found")
        return user
