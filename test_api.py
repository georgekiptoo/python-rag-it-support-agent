from fastapi.testclient import TestClient

import api

client = TestClient(api.app)


def test_wrong_password_is_rejected(monkeypatch):
    monkeypatch.setattr(api, "API_KEY", "test-key")

    response = client.post(
        "/support",
        headers={"X-API-Key": "wrong-key"},
        json={"question": "What is HTTP 500?"},
    )

    assert response.status_code == 401


def test_empty_question_is_rejected(monkeypatch):
    monkeypatch.setattr(api, "API_KEY", "test-key")

    response = client.post(
        "/support",
        headers={"X-API-Key": "test-key"},
        json={"question": ""},
    )

    assert response.status_code == 422


def test_spaces_only_question_is_rejected(monkeypatch):
    monkeypatch.setattr(api, "API_KEY", "test-key")

    response = client.post(
        "/support",
        headers={"X-API-Key": "test-key"},
        json={"question": "     "},
    )

    assert response.status_code == 422


def test_rate_limit_gives_clear_message(monkeypatch):
    import groq
    import httpx

    def busy_agent(question):
        request = httpx.Request("POST", "https://api.groq.com")
        response = httpx.Response(429, request=request)
        raise groq.RateLimitError("Rate limit", response=response, body=None)

    monkeypatch.setattr(api, "API_KEY", "test-key")
    monkeypatch.setattr(api, "run_support_agent", busy_agent)

    response = client.post(
        "/support",
        headers={"X-API-Key": "test-key"},
        json={"question": "What is HTTP 500?"},
    )

    assert response.status_code == 429
