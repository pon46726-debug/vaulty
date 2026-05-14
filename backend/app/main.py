from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager
from app.api import auth_router, projects_router, secrets_router, audit_router
from app.database import engine, Base
from app.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Создаём таблицы при старте (для разработки; в продакшене использовать Alembic)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()

app = FastAPI(
    title="Vaulty",
    description="Self-hosted secret manager for teams",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# Монтируем статические файлы
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Шаблоны
templates = Jinja2Templates(directory="app/templates")

# Подключаем API роутеры
app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(secrets_router)
app.include_router(audit_router)

# Фронтенд-страницы
@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.get("/projects/{project_id}", response_class=HTMLResponse)
async def project_detail(request: Request, project_id: int):
    return templates.TemplateResponse("project.html", {"request": request, "project_id": project_id})

@app.get("/projects/{project_id}/members", response_class=HTMLResponse)
async def project_members(request: Request, project_id: int):
    return templates.TemplateResponse("members.html", {"request": request, "project_id": project_id})

@app.get("/audit", response_class=HTMLResponse)
async def audit_page(request: Request):
    return templates.TemplateResponse("audit.html", {"request": request})

@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    return templates.TemplateResponse("404.html", {"request": request}, status_code=404)