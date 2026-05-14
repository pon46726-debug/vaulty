from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import List, Optional
from app.models.secret import Secret
from app.models.project import Project, ProjectMember, ProjectRole
from app.models.user import User
from app.models.audit import AuditLog
from app.core.encryption import encrypt, decrypt

class SecretService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def check_permission(self, project_id: int, user: User, min_role: ProjectRole) -> Optional[ProjectMember]:
        """Проверяет, имеет ли пользователь роль не ниже min_role в проекте.
        Возвращает объект ProjectMember или выбрасывает исключение.
        Суперпользователи имеют полный доступ."""
        if user.is_superuser:
            return None  # доступ разрешён
        stmt = select(ProjectMember).where(
            and_(ProjectMember.project_id == project_id, ProjectMember.user_id == user.id)
        )
        result = await self.db.execute(stmt)
        member = result.scalars().first()
        if not member:
            raise PermissionError("You are not a member of this project")
        role_hierarchy = {
            ProjectRole.OWNER: 4,
            ProjectRole.ADMIN: 3,
            ProjectRole.WRITER: 2,
            ProjectRole.READER: 1,
        }
        if role_hierarchy[member.role] < role_hierarchy[min_role]:
            raise PermissionError("Insufficient role for this operation")
        return member

    async def create_secret(self, project_id: int, name: str, value: str, user: User) -> Secret:
        await self.check_permission(project_id, user, ProjectRole.WRITER)
        # Проверка уникальности имени в проекте
        stmt = select(Secret).where(
            and_(Secret.project_id == project_id, Secret.name == name)
        )
        result = await self.db.execute(stmt)
        if result.scalars().first():
            raise ValueError(f"Secret '{name}' already exists in this project")
        encrypted_value = encrypt(value)
        secret = Secret(project_id=project_id, name=name, encrypted_value=encrypted_value, created_by=user.id)
        self.db.add(secret)
        await self.db.flush()  # для получения secret.id
        audit = AuditLog(
            user_id=user.id,
            project_id=project_id,
            action="create_secret",
            resource_type="secret",
            resource_id=secret.id,
            details=f"Created secret '{name}'"
        )
        self.db.add(audit)
        await self.db.commit()
        await self.db.refresh(secret)
        return secret

    async def get_secret_metadata(self, secret_id: int, user: User) -> Secret:
        """Получить метаданные секрета (без расшифровки)."""
        secret = await self.db.get(Secret, secret_id)
        if not secret:
            raise ValueError("Secret not found")
        await self.check_permission(secret.project_id, user, ProjectRole.READER)
        return secret

    async def get_secret_value(self, secret_id: int, user: User) -> str:
        """Получить расшифрованное значение секрета (с записью в аудит)."""
        secret = await self.db.get(Secret, secret_id)
        if not secret:
            raise ValueError("Secret not found")
        await self.check_permission(secret.project_id, user, ProjectRole.READER)
        plaintext = decrypt(secret.encrypted_value)
        audit = AuditLog(
            user_id=user.id,
            project_id=secret.project_id,
            action="view_secret",
            resource_type="secret",
            resource_id=secret.id,
            details=f"Viewed secret '{secret.name}'"
        )
        self.db.add(audit)
        await self.db.commit()
        return plaintext

    async def update_secret_value(self, secret_id: int, value: str, user: User) -> Secret:
        """Обновить значение секрета."""
        secret = await self.db.get(Secret, secret_id)
        if not secret:
            raise ValueError("Secret not found")
        await self.check_permission(secret.project_id, user, ProjectRole.WRITER)
        secret.encrypted_value = encrypt(value)
        audit = AuditLog(
            user_id=user.id,
            project_id=secret.project_id,
            action="update_secret",
            resource_type="secret",
            resource_id=secret.id,
            details=f"Updated secret '{secret.name}'"
        )
        self.db.add(audit)
        await self.db.commit()
        await self.db.refresh(secret)
        return secret

    async def delete_secret(self, secret_id: int, user: User):
        secret = await self.db.get(Secret, secret_id)
        if not secret:
            raise ValueError("Secret not found")
        await self.check_permission(secret.project_id, user, ProjectRole.WRITER)
        await self.db.delete(secret)
        audit = AuditLog(
            user_id=user.id,
            project_id=secret.project_id,
            action="delete_secret",
            resource_type="secret",
            resource_id=secret_id,
            details=f"Deleted secret '{secret.name}'"
        )
        self.db.add(audit)
        await self.db.commit()

    async def list_secrets(self, project_id: int, user: User) -> List[Secret]:
        """Список всех секретов проекта (метаданные)."""
        project = await self.db.get(Project, project_id)
        if not project:
            raise ValueError("Project not found")
        await self.check_permission(project_id, user, ProjectRole.READER)
        stmt = select(Secret).where(Secret.project_id == project_id).order_by(Secret.name)
        result = await self.db.execute(stmt)
        return result.scalars().all()