


class FilesRepository:

    @staticmethod
    async def save_file(user_id: int, file_key: str):
        ...

    @staticmethod
    async def get_files_by_user(user_id: int):
        ...

    @staticmethod
    async def delete_file(user_id: int, file_key: str):
        ...