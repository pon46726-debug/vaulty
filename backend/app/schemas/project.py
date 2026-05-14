from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = ""

class ProjectResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    created_by: Optional[int] = None
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}

class UserBrief(BaseModel):
    id: int
    email: str
    username: str

    model_config = {"from_attributes": True}

class ProjectMemberResponse(BaseModel):
    project_id: int
    user_id: int
    role: str
    user: Optional[UserBrief] = None

    model_config = {"from_attributes": True}

class AddMemberRequest(BaseModel):
    user_id: int
    role: str = Field(pattern=r'^(reader|writer|admin)$')

class UpdateMemberRoleRequest(BaseModel):
    role: str = Field(pattern=r'^(reader|writer|admin)$')

class MessageResponse(BaseModel):
    message: str