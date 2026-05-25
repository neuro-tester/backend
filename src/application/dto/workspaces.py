from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class WorkspaceData:
    id: int
    user_id: int
    base_url: str
    headers: dict[str, str]
    created_at: int
    updated_at: int


@dataclass(frozen=True, slots=True)
class WorkspaceCreateData:
    user_id: int
    base_url: str = ""
    headers: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class WorkspaceUpdateCommand:
    user_id: int
    base_url: str | None = None
    headers: dict[str, str] | None = None


@dataclass(frozen=True, slots=True)
class WorkspaceUpdateData:
    base_url: str | None = None
    headers: dict[str, str] | None = None
