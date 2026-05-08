from src.infrastructure.http_client.test_executor import TestExecutor


async def get_test_executor() -> TestExecutor:
    return TestExecutor()
