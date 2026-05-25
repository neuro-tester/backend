from dataclasses import dataclass
from typing import Any, Optional


@dataclass(frozen=True, slots=True)
class ExecuteTestCommand:
    user_id: int
    test_id: str
    base_url: str | None = None
    is_admin: bool = False
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class SavedTest:
    test_id: str
    test_name: str
    test: dict[str, Any]
    user_id: int | None = None
    execution_results: Optional[dict] = None 


@dataclass(frozen=True, slots=True)
class CreateTestData:
    user_id: int
    test_name: str
    test: dict[str, Any]
