import pytest

@pytest.mark.anyio
async def test_create_secret(async_client, auth_headers, test_project):
    response = await async_client.post(
        "/api/v1/secrets/",
        json={"project_id": test_project.id, "name": "DATABASE_URL", "value": "postgres://..."},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "DATABASE_URL"
    assert "value" not in data  # значение никогда не возвращается в списке


@pytest.mark.anyio
async def test_list_secrets(async_client, auth_headers, test_project):
    # создаём пару секретов
    await async_client.post(
        "/api/v1/secrets/",
        json={"project_id": test_project.id, "name": "SECRET1", "value": "val1"},
        headers=auth_headers,
    )
    await async_client.post(
        "/api/v1/secrets/",
        json={"project_id": test_project.id, "name": "SECRET2", "value": "val2"},
        headers=auth_headers,
    )
    resp = await async_client.get(
        f"/api/v1/secrets/project/{test_project.id}", headers=auth_headers
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2


@pytest.mark.anyio
async def test_get_secret_value(async_client, auth_headers, test_project):
    # создаём секрет
    create_resp = await async_client.post(
        "/api/v1/secrets/",
        json={"project_id": test_project.id, "name": "API_KEY", "value": "my-secret-value"},
        headers=auth_headers,
    )
    secret_id = create_resp.json()["id"]

    # получаем значение
    resp = await async_client.get(
        f"/api/v1/secrets/{secret_id}/value", headers=auth_headers
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["value"] == "my-secret-value"


@pytest.mark.anyio
async def test_update_secret(async_client, auth_headers, test_project):
    create_resp = await async_client.post(
        "/api/v1/secrets/",
        json={"project_id": test_project.id, "name": "TO_UPDATE", "value": "old"},
        headers=auth_headers,
    )
    secret_id = create_resp.json()["id"]

    update_resp = await async_client.put(
        f"/api/v1/secrets/{secret_id}",
        json={"value": "new-value"},
        headers=auth_headers,
    )
    assert update_resp.status_code == 200

    # проверяем значение
    val_resp = await async_client.get(
        f"/api/v1/secrets/{secret_id}/value", headers=auth_headers
    )
    assert val_resp.json()["value"] == "new-value"


@pytest.mark.anyio
async def test_delete_secret(async_client, auth_headers, test_project):
    create_resp = await async_client.post(
        "/api/v1/secrets/",
        json={"project_id": test_project.id, "name": "TO_DELETE", "value": "val"},
        headers=auth_headers,
    )
    secret_id = create_resp.json()["id"]

    del_resp = await async_client.delete(
        f"/api/v1/secrets/{secret_id}", headers=auth_headers
    )
    assert del_resp.status_code == 200

    # теперь получение должно вернуть 404
    get_resp = await async_client.get(
        f"/api/v1/secrets/{secret_id}/value", headers=auth_headers
    )
    assert get_resp.status_code == 404


@pytest.mark.anyio
async def test_secret_access_control(async_client, auth_headers, test_project, db_session):
    # Создаём секрет как owner
    create_resp = await async_client.post(
        "/api/v1/secrets/",
        json={"project_id": test_project.id, "name": "RESTRICTED", "value": "top-secret"},
        headers=auth_headers,
    )
    secret_id = create_resp.json()["id"]

    # Создаём другого пользователя с ролью reader и добавляем его в проект
    from app.models.user import User
    from app.core.security import hash_password
    user_reader = User(
        email="reader@test.com",
        username="reader",
        hashed_password=hash_password("readerpass"),
    )
    db_session.add(user_reader)
    await db_session.commit()
    await db_session.refresh(user_reader)

    from app.models.project import ProjectMember, ProjectRole
    member = ProjectMember(
        project_id=test_project.id, user_id=user_reader.id, role=ProjectRole.READER
    )
    db_session.add(member)
    await db_session.commit()

    # Логинимся как reader
    login_resp = await async_client.post(
        "/api/v1/auth/login", json={"email": "reader@test.com", "password": "readerpass"}
    )
    reader_token = login_resp.json()["access_token"]
    reader_headers = {"Authorization": f"Bearer {reader_token}"}

    # Reader может просматривать значение
    val_resp = await async_client.get(
        f"/api/v1/secrets/{secret_id}/value", headers=reader_headers
    )
    assert val_resp.status_code == 200

    # Но не может обновить
    upd_resp = await async_client.put(
        f"/api/v1/secrets/{secret_id}",
        json={"value": "changed-by-reader"},
        headers=reader_headers,
    )
    assert upd_resp.status_code == 403