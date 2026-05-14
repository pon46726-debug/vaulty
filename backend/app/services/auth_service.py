import hashlib
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User
from app.models.token import RefreshToken
from app.models.audit import AuditLog
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from app.config import settings

class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register(self, email: str, username: str, password: str) -> User:
        stmt = select(User).where((User.email == email) | (User.username == username))
        result = await self.db.execute(stmt)
        if result.scalars().first():
            raise ValueError("Email or username already taken")
        user = User(
            email=email,
            username=username,
            hashed_password=hash_password(password),
            is_superuser=False,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        audit = AuditLog(
            user_id=user.id,
            action="register",
            resource_type="user",
            resource_id=user.id,
            details=f"User {username} registered",
        )
        self.db.add(audit)
        await self.db.commit()
        return user

    async def login(self, email: str, password: str) -> dict:
        stmt = select(User).where(User.email == email)
        result = await self.db.execute(stmt)
        user = result.scalars().first()
        if not user or not verify_password(password, user.hashed_password):
            raise ValueError("Invalid credentials")

        access = create_access_token({"sub": str(user.id)})
        refresh = create_refresh_token({"sub": str(user.id)})

        token_hash = hashlib.sha256(refresh.encode()).hexdigest()
        rt = RefreshToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
        )
        self.db.add(rt)

        audit = AuditLog(
            user_id=user.id,
            action="login",
            resource_type="user",
            resource_id=user.id,
        )
        self.db.add(audit)
        await self.db.commit()
        return {
            "access_token": access,
            "refresh_token": refresh,
            "token_type": "bearer",
        }

    async def refresh(self, refresh_token: str) -> dict:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise ValueError("Invalid refresh token")
        user_id = int(payload.get("sub"))
        token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        stmt = select(RefreshToken).where(
            RefreshToken.user_id == user_id,
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked == False,
            RefreshToken.expires_at > datetime.now(timezone.utc),
        )
        result = await self.db.execute(stmt)
        rt = result.scalars().first()
        if not rt:
            raise ValueError("Refresh token invalid or expired")

        rt.revoked = True
        new_access = create_access_token({"sub": str(user_id)})
        new_refresh = create_refresh_token({"sub": str(user_id)})
        new_hash = hashlib.sha256(new_refresh.encode()).hexdigest()
        new_rt = RefreshToken(
            user_id=user_id,
            token_hash=new_hash,
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
        )
        self.db.add(new_rt)
        await self.db.commit()
        return {
            "access_token": new_access,
            "refresh_token": new_refresh,
            "token_type": "bearer",
        }

    async def logout(self, user_id: int):
        stmt = select(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.revoked == False)
        result = await self.db.execute(stmt)
        for rt in result.scalars():
            rt.revoked = True
        await self.db.commit()