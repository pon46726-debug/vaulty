from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List, Optional
from app.database import get_db
from app.models.audit import AuditLog
from app.models.user import User
from app.api.deps import get_current_user, get_current_superuser
from app.schemas.audit import AuditLogResponse

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])

@router.get("/", response_model=List[AuditLogResponse])
async def get_audit_logs(
    project_id: Optional[int] = Query(None, description="Filter by project ID"),
    action: Optional[str] = Query(None, description="Filter by action type"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_superuser),  # только суперпользователи
    db: AsyncSession = Depends(get_db),
):
    """Получение логов аудита. Доступно только суперпользователям."""
    stmt = select(AuditLog)
    if project_id is not None:
        stmt = stmt.where(AuditLog.project_id == project_id)
    if action is not None:
        stmt = stmt.where(AuditLog.action == action)
    stmt = stmt.order_by(desc(AuditLog.timestamp)).offset(offset).limit(limit)
    result = await db.execute(stmt)
    logs = result.scalars().all()
    return logs

@router.get("/project/{project_id}", response_model=List[AuditLogResponse])
async def get_project_audit_logs(
    project_id: int,
    action: Optional[str] = Query(None, description="Filter by action type"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Логи аудита по конкретному проекту. Доступно членам проекта (требуется READER или выше) или суперпользователю."""
    # Проверка доступа к проекту
    from app.services.project_service import ProjectService
    ps = ProjectService(db)
    project = await ps.get_project(project_id, current_user)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found or access denied")

    stmt = select(AuditLog).where(AuditLog.project_id == project_id)
    if action is not None:
        stmt = stmt.where(AuditLog.action == action)
    stmt = stmt.order_by(desc(AuditLog.timestamp)).offset(offset).limit(limit)
    result = await db.execute(stmt)
    logs = result.scalars().all()
    return logs