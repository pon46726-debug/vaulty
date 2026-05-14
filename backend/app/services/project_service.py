from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from sqlalchemy.orm import selectinload
from typing import List, Optional
from app.models.project import Project, ProjectMember, ProjectRole
from app.models.user import User
from app.models.audit import AuditLog
from app.models.secret import Secret

class ProjectService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_project(self, name: str, description: str, creator: User) -> Project:
        # Проверка уникальности имени
        stmt = select(Project).where(Project.name == name)
        result = await self.db.execute(stmt)
        if result.scalars().first():
            raise ValueError("Project with this name already exists")

        project = Project(name=name, description=description, created_by=creator.id)
        self.db.add(project)
        await self.db.flush()  # получаем project.id

        # Создатель становится владельцем
        member = ProjectMember(project_id=project.id, user_id=creator.id, role=ProjectRole.OWNER)
        self.db.add(member)

        # Аудит
        audit = AuditLog(
            user_id=creator.id,
            project_id=project.id,
            action="create_project",
            resource_type="project",
            resource_id=project.id,
            details=f"Created project '{name}'"
        )
        self.db.add(audit)
        await self.db.commit()
        await self.db.refresh(project)
        return project

    async def get_user_projects(self, user: User) -> List[Project]:
        """Все проекты, в которых пользователь состоит."""
        stmt = (
            select(Project)
            .join(ProjectMember, Project.id == ProjectMember.project_id)
            .where(ProjectMember.user_id == user.id)
            .options(selectinload(Project.members))
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_project(self, project_id: int, user: User) -> Optional[Project]:
        """Получить проект с проверкой членства (или если суперпользователь)."""
        stmt = select(Project).where(Project.id == project_id).options(selectinload(Project.members))
        result = await self.db.execute(stmt)
        project = result.scalars().first()
        if not project:
            return None
        if user.is_superuser:
            return project
        # Проверяем членство
        member_stmt = select(ProjectMember).where(
            and_(ProjectMember.project_id == project_id, ProjectMember.user_id == user.id)
        )
        member_result = await self.db.execute(member_stmt)
        if not member_result.scalars().first():
            return None
        return project

    async def get_member(self, project_id: int, user_id: int) -> Optional[ProjectMember]:
        stmt = select(ProjectMember).where(
            and_(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def add_member(self, project_id: int, user_id: int, role: ProjectRole, performed_by: User):
        project = await self.db.get(Project, project_id)
        if not project:
            raise ValueError("Project not found")
        # Проверяем права выполняющего (должен быть OWNER или ADMIN)
        performer_member = await self.get_member(project_id, performed_by.id)
        if not performer_member or performer_member.role not in (ProjectRole.OWNER, ProjectRole.ADMIN):
            raise PermissionError("Only owner or admin can add members")
        if role == ProjectRole.OWNER:
            raise ValueError("Cannot assign owner role via this method")
        # Проверяем, что пользователь не состоит уже
        existing = await self.get_member(project_id, user_id)
        if existing:
            raise ValueError("User is already a member of this project")
        # Проверяем, что пользователь существует
        user = await self.db.get(User, user_id)
        if not user:
            raise ValueError("User not found")
        member = ProjectMember(project_id=project_id, user_id=user_id, role=role)
        self.db.add(member)
        audit = AuditLog(
            user_id=performed_by.id,
            project_id=project_id,
            action="add_member",
            resource_type="user",
            resource_id=user_id,
            details=f"Added user {user.email} as {role.value}"
        )
        self.db.add(audit)
        await self.db.commit()
        return member

    async def remove_member(self, project_id: int, user_id: int, performed_by: User):
        performer_member = await self.get_member(project_id, performed_by.id)
        if not performer_member or performer_member.role not in (ProjectRole.OWNER, ProjectRole.ADMIN):
            raise PermissionError("Only owner or admin can remove members")
        if user_id == performed_by.id:
            raise ValueError("Cannot remove yourself from project; use transfer ownership or delete project")
        member = await self.get_member(project_id, user_id)
        if not member:
            raise ValueError("Member not found")
        # Нельзя удалить владельца
        if member.role == ProjectRole.OWNER:
            raise ValueError("Cannot remove the owner; transfer ownership first")
        await self.db.delete(member)
        audit = AuditLog(
            user_id=performed_by.id,
            project_id=project_id,
            action="remove_member",
            resource_type="user",
            resource_id=user_id,
            details=f"Removed user {user_id} from project"
        )
        self.db.add(audit)
        await self.db.commit()

    async def update_member_role(self, project_id: int, user_id: int, new_role: ProjectRole, performed_by: User):
        """Изменить роль участника. Только владелец может назначать администраторов/писателей/читателей."""
        performer_member = await self.get_member(project_id, performed_by.id)
        if not performer_member or performer_member.role != ProjectRole.OWNER:
            raise PermissionError("Only owner can change roles")
        member = await self.get_member(project_id, user_id)
        if not member:
            raise ValueError("Member not found")
        if member.role == ProjectRole.OWNER and new_role != ProjectRole.OWNER:
            raise ValueError("Cannot demote owner; transfer ownership first")
        if new_role == ProjectRole.OWNER:
            raise ValueError("Use transfer_ownership to assign owner role")
        member.role = new_role
        audit = AuditLog(
            user_id=performed_by.id,
            project_id=project_id,
            action="update_role",
            resource_type="user",
            resource_id=user_id,
            details=f"Changed role of user {user_id} to {new_role.value}"
        )
        self.db.add(audit)
        await self.db.commit()
        return member

    async def transfer_ownership(self, project_id: int, new_owner_id: int, performed_by: User):
        """Передача прав владельца. Только текущий владелец может это сделать."""
        performer_member = await self.get_member(project_id, performed_by.id)
        if not performer_member or performer_member.role != ProjectRole.OWNER:
            raise PermissionError("Only owner can transfer ownership")
        if new_owner_id == performed_by.id:
            raise ValueError("You are already the owner")
        new_owner_member = await self.get_member(project_id, new_owner_id)
        if not new_owner_member:
            raise ValueError("New owner must be a member of the project")
        # Меняем роли
        performer_member.role = ProjectRole.ADMIN  # бывший владелец становится админом
        new_owner_member.role = ProjectRole.OWNER
        audit = AuditLog(
            user_id=performed_by.id,
            project_id=project_id,
            action="transfer_ownership",
            resource_type="project",
            resource_id=project_id,
            details=f"Transferred ownership to user {new_owner_id}"
        )
        self.db.add(audit)
        await self.db.commit()

    async def delete_project(self, project_id: int, performed_by: User):
        project = await self.db.get(Project, project_id)
        if not project:
            raise ValueError("Project not found")
        # Только владелец или суперпользователь может удалить
        if not performed_by.is_superuser:
            performer_member = await self.get_member(project_id, performed_by.id)
            if not performer_member or performer_member.role != ProjectRole.OWNER:
                raise PermissionError("Only owner can delete project")
        # Удаляем все связанные секреты и членство (каскад настроен)
        await self.db.delete(project)
        audit = AuditLog(
            user_id=performed_by.id,
            project_id=project_id,
            action="delete_project",
            resource_type="project",
            resource_id=project_id,
            details=f"Deleted project '{project.name}'"
        )
        self.db.add(audit)
        await self.db.commit()

    async def get_project_members(self, project_id: int, user: User) -> List[ProjectMember]:
        """Получить список членов проекта (доступно любому члену)."""
        project = await self.get_project(project_id, user)
        if not project:
            raise ValueError("Project not found or access denied")
        stmt = (
            select(ProjectMember)
            .where(ProjectMember.project_id == project_id)
            .options(selectinload(ProjectMember.user))
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()