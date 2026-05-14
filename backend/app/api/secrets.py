from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.database import get_db
from app.schemas.secret import (
    SecretCreate,
    SecretResponse,
    SecretValueResponse,
    SecretUpdate,
    MessageResponse,
)
from app.services.secret_service import SecretService
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/api/v1/secrets", tags=["secrets"])

@router.post("/", response_model=SecretResponse, status_code=status.HTTP_201_CREATED)
async def create_secret(
    data: SecretCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = SecretService(db)
    try:
        secret = await service.create_secret(
            project_id=data.project_id,
            name=data.name,
            value=data.value,
            user=current_user,
        )
        return secret
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))

@router.get("/project/{project_id}", response_model=List[SecretResponse])
async def list_secrets(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = SecretService(db)
    try:
        secrets = await service.list_secrets(project_id, current_user)
        return secrets
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))

@router.get("/{secret_id}", response_model=SecretResponse)
async def get_secret_metadata(
    secret_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = SecretService(db)
    try:
        secret = await service.get_secret_metadata(secret_id, current_user)
        return secret
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))

@router.get("/{secret_id}/value", response_model=SecretValueResponse)
async def get_secret_value(
    secret_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = SecretService(db)
    try:
        value = await service.get_secret_value(secret_id, current_user)
        return SecretValueResponse(id=secret_id, value=value)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))

@router.put("/{secret_id}", response_model=SecretResponse)
async def update_secret(
    secret_id: int,
    data: SecretUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = SecretService(db)
    try:
        secret = await service.update_secret_value(secret_id, data.value, current_user)
        return secret
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))

@router.delete("/{secret_id}", response_model=MessageResponse)
async def delete_secret(
    secret_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = SecretService(db)
    try:
        await service.delete_secret(secret_id, current_user)
        return MessageResponse(message="Secret deleted successfully")
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))