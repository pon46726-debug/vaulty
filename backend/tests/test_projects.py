import pytest

@pytest.mark.anyio
async def test_create_project(async_client, auth_headers):
    response = await async_client.post(
        "/api/v1/projects/",
        json={"name": "myproject", "description": "My test project"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "myproject"
    assert data["description"] == "My test project"
    assert "id" in data


@pytest.mark.anyio
async def test_list_projects(async_client, auth_headers, test_project):
    response = await async_client.get("/api/v1/projects/", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert any(p["name"] == "test-project" for p in data)


@pytest.mark.anyio
async def test_get_project(async_client, auth_headers, test_project):
    response = await async_client.get(
        f"/api/v1/projects/{test_project.id}", headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "test-project"


@pytest.mark.anyio
async def test_get_project_not_member(async_client, test_project):
    # Регистрируем второго пользователя и пытаемся получить чужой проект
    await async_client.post(
        "/api/v1/auth/register",
        json={"email": "other@test.com", "username": "other", "password": "other123"},
    )
    login_resp = await async_client.post(
        "/api/v1/auth/login", json={"email": "other@test.com", "password": "other123"}
    )
    other_token = login_resp.json()["access_token"]
    response = await async_client.get(
        f"/api/v1/projects/{test_project.id}",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert response.status_code == 404  # не должен видеть проект


@pytest.mark.anyio
async def test_add_member(async_client, auth_headers, test_project, db_session):
    # создадим ещё одного пользователя
    from app.models.user import User
    from app.core.security import hash_password

    user2 = User(
        email="user2@test.com",
        username="user2",
        hashed_password=hash_password("user2pass"),
    )
    db_session.add(user2)
    await db_session.commit()
    await db_session.refresh(user2)

    response = await async_client.post(
        f"/api/v1/projects/{test_project.id}/members",
        json={"user_id": user2.id, "role": "writer"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["role"] == "writer"

    # проверяем, что участник добавлен
    members_resp = await async_client.get(
        f"/api/v1/projects/{test_project.id}/members", headers=auth_headers
    )
    members = members_resp.json()
    assert len(members) == 2  # владелец + новый


@pytest.mark.anyio
async def test_remove_member(async_client, auth_headers, test_project, db_session):
    from app.models.user import User
    from app.core.security import hash_password

    user3 = User(
        email="user3@test.com",
        username="user3",
        hashed_password=hash_password("user3pass"),
    )
    db_session.add(user3)
    await db_session.commit()
    await db_session.refresh(user3)

    # добавляем участника
    await async_client.post(
        f"/api/v1/projects/{test_project.id}/members",
        json={"user_id": user3.id, "role": "reader"},
        headers=auth_headers,
    )

    # удаляем
    resp = await async_client.delete(
        f"/api/v1/projects/{test_project.id}/members/{user3.id}",
        headers=auth_headers,
    )
    assert resp.status_code == 200

    # проверяем, что удалён
    members_resp = await async_client.get(
        f"/api/v1/projects/{test_project.id}/members", headers=auth_headers
    )
    members = members_resp.json()
    assert all(m["user_id"] != user3.id for m in members)


@pytest.mark.anyio
async def test_delete_project(async_client, auth_headers, test_project):
    resp = await async_client.delete(
        f"/api/v1/projects/{test_project.id}", headers=auth_headers
    )
    assert resp.status_code == 200

    # проверяем, что проект больше не доступен
    get_resp = await async_client.get(
        f"/api/v1/projects/{test_project.id}", headers=auth_headers
    )
    assert get_resp.status_code == 404