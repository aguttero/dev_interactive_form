import pytest
from starlette.testclient import TestClient

from main import app


@pytest.fixture
def client():
    return TestClient(app)


class TestUserSelectRoute:
    def test_get_returns_200(self, client):
        response = client.get("/")
        assert response.status_code == 200

    def test_get_contains_user_names(self, client):
        response = client.get("/")
        assert "María González" in response.text
        assert "Carlos Rodríguez" in response.text
        assert "Ana Martínez" in response.text

    def test_get_has_form_with_csrf(self, client):
        response = client.get("/")
        assert 'action="/start"' in response.text
        assert 'name="csrf_token"' in response.text
        assert 'name="user_index"' in response.text


class TestStartSession:
    def _get_csrf(self, client):
        resp = client.get("/")
        text = resp.text
        start = text.find('name="csrf_token"')
        val_start = text.find('value="', start) + 7
        val_end = text.find('"', val_start)
        return text[val_start:val_end]

    def test_post_without_csrf_returns_403(self, client):
        response = client.post("/start", data={"user_index": "0"})
        assert response.status_code == 403

    def test_post_invalid_csrf_returns_403(self, client):
        response = client.post(
            "/start", data={"csrf_token": "invalid", "user_index": "0"}
        )
        assert response.status_code == 403

    def test_post_valid_user_creates_session_and_redirects(self, client):
        token = self._get_csrf(client)
        response = client.post(
            "/start",
            data={"csrf_token": token, "user_index": "0"},
            follow_redirects=False,
        )
        assert response.status_code == 303
        assert response.headers["location"] == "/step/titular"
        assert "session_id" in response.cookies

    def test_post_invalid_user_index_returns_400(self, client):
        token = self._get_csrf(client)
        response = client.post(
            "/start", data={"csrf_token": token, "user_index": "99"}
        )
        assert response.status_code == 400

    def test_post_negative_index_returns_400(self, client):
        token = self._get_csrf(client)
        response = client.post(
            "/start", data={"csrf_token": token, "user_index": "-1"}
        )
        assert response.status_code == 400