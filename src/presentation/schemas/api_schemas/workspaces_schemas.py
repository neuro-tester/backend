from pydantic import BaseModel, Field

from src.application.dto.workspaces import WorkspaceData, WorkspaceUpdateCommand


class WorkspaceSchema(BaseModel):
    id: int
    user_id: int
    base_url: str
    headers: dict[str, str]
    created_at: int
    updated_at: int

    @classmethod
    def from_dto(cls, workspace: WorkspaceData) -> "WorkspaceSchema":
        return cls(
            id=workspace.id,
            user_id=workspace.user_id,
            base_url=workspace.base_url,
            headers=workspace.headers,
            created_at=workspace.created_at,
            updated_at=workspace.updated_at,
        )


class UpdateWorkspaceSchema(BaseModel):
    base_url: str | None = None
    headers: dict[str, str] | None = Field(default=None)

    def to_command(self, user_id: int) -> WorkspaceUpdateCommand:
        return WorkspaceUpdateCommand(
            user_id=user_id,
            base_url=self.base_url,
            headers=self.headers,
        )
