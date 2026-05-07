from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class GenerateE2ETestCommand:
    user_id: int
    prompt: str


@dataclass(frozen=True, slots=True)
class GeneratedTest:
    test_id: str
    test_name: str
    test: dict[str, Any]
