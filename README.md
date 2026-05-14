# 🔐 Vaulty

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi)
![License](https://img.shields.io/badge/license-MIT-green)
![PRs](https://img.shields.io/badge/PRs-welcome-brightgreen)

**Self-hosted менеджер секретов** для небольших команд и индивидуальных разработчиков.  
Храните пароли, токены и ключи API в зашифрованном виде, управляйте доступом по ролям и отслеживайте каждое действие с секретами.

---

## 🚀 Почему Vaulty?

- 🔒 **Абсолютная безопасность**: все секреты шифруются AES‑128 (Fernet) мастер‑ключом. В базе данных — только шифротекст.
- 👥 **Ролевая модель**: владелец, администратор, писатель, читатель. Доступ к каждому секрету проверяется явно.
- 📜 **Полный аудит**: каждое действие (просмотр, создание, удаление) записывается. Логи нельзя стереть.
- 🌐 **REST API**: автоматическая документация OpenAPI (Swagger) — интеграция с CI/CD за 5 минут.
- 💻 **Консольный клиент**: `vaulty get SECRET`, `vaulty set KEY VALUE` — удобно для деплоя.
- 🐳 **Одна команда для запуска**: `docker compose up` — и сервер готов.


## 🧩 Основные возможности

- Управление проектами и участниками (приглашение, смена роли, удаление)
- CRUD секретов с шифрованием на лету
- JWT‑аутентификация (access + refresh токены) с отзывом
- Хеширование паролей bcrypt
- Веб‑интерфейс в тёмной теме (Alpine.js + Jinja2)
- Консольный клиент для быстрой работы (установка через `pip install -e .`)
- Экспорт секретов в `.env`‑формат
- Тесты (pytest + httpx) для критического функционала

---

## 🛠️ Стек технологий

| Слой         | Инструменты                           |
|--------------|---------------------------------------|
| Бэкенд       | FastAPI (async), SQLAlchemy 2.0, Alembic |
| База данных  | PostgreSQL (продакшен), SQLite (разработка) |
| Аутентификация | python‑jose (JWT), passlib (bcrypt) |
| Шифрование   | cryptography (Fernet)                 |
| Фронтенд     | Jinja2 + Alpine.js, кастомный CSS     |
| CLI          | httpx, argparse                       |
| Деплой       | Docker, docker‑compose                |

---

## 📦 Быстрый старт

### Локально (без Docker)

```bash
cd backend
python -m venv venv
source venv/bin/activate   # или venv\Scripts\activate на Windows
pip install -r requirements.txt
cp .env.example .env   # укажите свои ключи
uvicorn app.main:app --reload --port 8000