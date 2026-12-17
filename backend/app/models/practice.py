from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict

PracticeMode = Literal["strict", "guided", "free_chat"]

class SessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question_id: UUID
    mode: PracticeMode

class UploadGrantCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mime_type: str

class SessionCancel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: Literal["exit", "refresh"]
