import pytest

@pytest.mark.anyio
async def test_register(async_client):
    response = await async_client.post("/api/v1/auth/register", json={
        "email": "newuser@test.com",
        "username": "newuser",
        "password": "newpassword123",
    })
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data

@pytest.mark.anyio
async def test_login_success(async_client, test_user):
    response = await async_client.post("/api/v1/auth/login", json={
        "email": "test@test.com",
        "password": "secret123",
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data

@pytest.mark.anyio
async def test_login_wrong_password(async_client, test_user):
    response = await async_client.post("/api/v1/auth/login", json={
        "email": "test@test.com",
        "password": "wrongpassword",
    })
    assert response.status_code == 401

@pytest.mark.anyio
async def test_protected_route_without_token(async_client):
    response = await async_client.get("/api/v1/projects/")
    assert response.status_code == 401

@pytest.mark.anyio
async def test_protected_route_with_token(async_client, auth_headers):
    response = await async_client.get("/api/v1/projects/", headers=auth_headers)
    assert response.status_code == 200