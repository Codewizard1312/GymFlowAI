"""Shared test helpers (framework-agnostic for both pytest and stdlib runner)."""

from fastapi.testclient import TestClient


def register_tenant(client: TestClient, gym_name: str, email: str, password: str = "StrongPass123!"):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "gym_name": gym_name,
            "city": "Bengaluru",
            "currency": "INR",
            "full_name": f"Owner of {gym_name}",
            "email": email,
            "password": password,
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    headers = {"Authorization": f"Bearer {data['access_token']}"}
    return data, headers