from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class SecretCreate(BaseModel):
    project_id: int
    name: str = Field(min_length=1, max_length=200)
    value: str = Field(min_length=1)

class SecretUpdate(BaseModel):
    value: str = Field(min_length=1)

class SecretResponse(BaseModel):
    id: int
    project_id: int
    name: str
    created_by: Optional[int] = None
    updated_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}

class SecretValueResponse(BaseModel):
    id: int
    value: str

class MessageResponse(BaseModel):
    message: str