import httpx
from typing import Optional, Dict, List


class VaultyClient:
    def __init__(self, server_url: str, access_token: Optional[str] = None):
        self.server_url = server_url.rstrip("/")
        self.access_token = access_token
        self.refresh_token = None
        self._client = httpx.Client(timeout=30.0)

    def _headers(self) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        return headers

    def _request(self, method: str, path: str, json_data: Optional[dict] = None) -> httpx.Response:
        url = f"{self.server_url}{path}"
        response = self._client.request(method, url, headers=self._headers(), json=json_data)
        if response.status_code == 401 and self.refresh_token:
            refreshed = self._refresh_access_token()
            if refreshed:
                response = self._client.request(method, url, headers=self._headers(), json=json_data)
        return response

    def _refresh_access_token(self) -> bool:
        if not self.refresh_token:
            return False
        try:
            response = self._client.post(
                f"{self.server_url}/api/v1/auth/refresh",
                json={"refresh_token": self.refresh_token},
                headers={"Content-Type": "application/json"},
            )
            if response.status_code == 200:
                data = response.json()
                self.access_token = data["access_token"]
                self.refresh_token = data["refresh_token"]
                return True
        except Exception:
            pass
        return False

    def login(self, email: str, password: str) -> dict:
        response = self._client.post(
            f"{self.server_url}/api/v1/auth/login",
            json={"email": email, "password": password},
            headers={"Content-Type": "application/json"},
        )
        if response.status_code != 200:
            raise Exception(response.json().get("detail", "Login failed"))
        data = response.json()
        self.access_token = data["access_token"]
        self.refresh_token = data["refresh_token"]
        return data

    def register(self, email: str, username: str, password: str) -> dict:
        response = self._client.post(
            f"{self.server_url}/api/v1/auth/register",
            json={"email": email, "username": username, "password": password},
            headers={"Content-Type": "application/json"},
        )
        if response.status_code != 201:
            raise Exception(response.json().get("detail", "Registration failed"))
        data = response.json()
        self.access_token = data["access_token"]
        self.refresh_token = data["refresh_token"]
        return data

    def whoami(self) -> dict:
        response = self._request("GET", "/api/v1/auth/me")
        if response.status_code != 200:
            raise Exception("Not authenticated")
        return response.json()

    def list_projects(self) -> List[dict]:
        response = self._request("GET", "/api/v1/projects/")
        if response.status_code != 200:
            raise Exception(response.json().get("detail", "Failed to list projects"))
        return response.json()

    def create_project(self, name: str, description: str = "") -> dict:
        response = self._request("POST", "/api/v1/projects/", {"name": name, "description": description})
        if response.status_code != 201:
            raise Exception(response.json().get("detail", "Failed to create project"))
        return response.json()

    def get_project(self, project_id: int) -> dict:
        response = self._request("GET", f"/api/v1/projects/{project_id}")
        if response.status_code != 200:
            raise Exception(response.json().get("detail", "Project not found"))
        return response.json()

    def delete_project(self, project_id: int):
        response = self._request("DELETE", f"/api/v1/projects/{project_id}")
        if response.status_code != 200:
            raise Exception(response.json().get("detail", "Failed to delete project"))

    def list_members(self, project_id: int) -> List[dict]:
        response = self._request("GET", f"/api/v1/projects/{project_id}/members")
        if response.status_code != 200:
            raise Exception(response.json().get("detail", "Failed to list members"))
        return response.json()

    def add_member(self, project_id: int, user_id: int, role: str) -> dict:
        response = self._request(
            "POST",
            f"/api/v1/projects/{project_id}/members",
            {"user_id": user_id, "role": role},
        )
        if response.status_code != 201:
            raise Exception(response.json().get("detail", "Failed to add member"))
        return response.json()

    def remove_member(self, project_id: int, user_id: int):
        response = self._request("DELETE", f"/api/v1/projects/{project_id}/members/{user_id}")
        if response.status_code != 200:
            raise Exception(response.json().get("detail", "Failed to remove member"))

    def list_secrets(self, project_id: int) -> List[dict]:
        response = self._request("GET", f"/api/v1/secrets/project/{project_id}")
        if response.status_code != 200:
            raise Exception(response.json().get("detail", "Failed to list secrets"))
        return response.json()

    def get_secret(self, secret_id: int) -> dict:
        response = self._request("GET", f"/api/v1/secrets/{secret_id}")
        if response.status_code != 200:
            raise Exception(response.json().get("detail", "Secret not found"))
        return response.json()

    def get_secret_value(self, secret_id: int) -> str:
        response = self._request("GET", f"/api/v1/secrets/{secret_id}/value")
        if response.status_code != 200:
            raise Exception(response.json().get("detail", "Secret not found or access denied"))
        return response.json()["value"]

    def create_secret(self, project_id: int, name: str, value: str) -> dict:
        response = self._request(
            "POST",
            "/api/v1/secrets/",
            {"project_id": project_id, "name": name, "value": value},
        )
        if response.status_code != 201:
            raise Exception(response.json().get("detail", "Failed to create secret"))
        return response.json()

    def update_secret(self, secret_id: int, value: str) -> dict:
        response = self._request("PUT", f"/api/v1/secrets/{secret_id}", {"value": value})
        if response.status_code != 200:
            raise Exception(response.json().get("detail", "Failed to update secret"))
        return response.json()

    def delete_secret(self, secret_id: int):
        response = self._request("DELETE", f"/api/v1/secrets/{secret_id}")
        if response.status_code != 200:
            raise Exception(response.json().get("detail", "Failed to delete secret"))

    def get_audit_logs(self, project_id: Optional[int] = None, action: Optional[str] = None, limit: int = 100, offset: int = 0) -> List[dict]:
        params = {"limit": limit, "offset": offset}
        if project_id:
            params["project_id"] = project_id
        if action:
            params["action"] = action
        query_string = "&".join(f"{k}={v}" for k, v in params.items())
        response = self._request("GET", f"/api/v1/audit/?{query_string}")
        if response.status_code != 200:
            raise Exception(response.json().get("detail", "Failed to fetch audit logs"))
        return response.json()

    def close(self):
        self._client.close()