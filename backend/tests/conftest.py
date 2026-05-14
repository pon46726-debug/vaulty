import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.database import get_db, Base
from app.main import app
from app.models import User, Project, ProjectMember, ProjectRole, Secret, RefreshToken, AuditLog
from app.core.security import hash_password
from app.core.encryption import encrypt

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test_vaulty.db"

engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

async def override_get_db():
    async with TestSessionLocal() as session:
        yield session

app.dependency_overrides[get_db] = override_get_db

@pytest_asyncio.fixture(scope="function")
async def db_session():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with TestSessionLocal() as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest_asyncio.fixture
async def async_client(db_session):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

@pytest_asyncio.fixture
async def test_user(db_session):
    user = User(
        email="test@test.com",
        username="testuser",
        hashed_password=hash_password("secret123"),
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user

@pytest_asyncio.fixture
async def test_superuser(db_session):
    user = User(
        email="admin@test.com",
        username="admin",
        hashed_password=hash_password("admin123"),
        is_superuser=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user

@pytest_asyncio.fixture
async def auth_headers(async_client, test_user):
    # Login to get token
    response = await async_client.post("/api/v1/auth/login", json={
        "email": "test@test.com",
        "password": "secret123",
    })
    data = response.json()
    return {"Authorization": f"Bearer {data['access_token']}"}

@pytest_asyncio.fixture
async def test_project(db_session, test_user):
    project = Project(
        name="test-project",
        description="A test project",
        created_by=test_user.id,
    )
    db_session.add(project)
    await db_session.commit()
    await db_session.refresh(project)
    member = ProjectMember(
        project_id=project.id,
        user_id=test_user.id,
        role=ProjectRole.OWNER,
    )
    db_session.add(member)
    await db_session.commit()
    return project