import uuid
from pydantic import BaseModel
from datetime import datetime


class RepoCreate(BaseModel):
    name: str
    owner: str


class RepoResponse(BaseModel):
    id: uuid.UUID
    name: str
    owner: str
    created_at: datetime | None = None
    last_sync_at: datetime | None = None
    model_config = {"from_attributes": True}
