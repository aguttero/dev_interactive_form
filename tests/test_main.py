import pytest
from fastapi.testclient import TestClient

from main import (
    DATOS_USUARIOS,
    app,
    generate_csrf_token,
    read_users_csv,
    sign_session_id,
    unsign_session_id,
    verify_csrf_token,
)


@pytest.fixture
def client():
    return TestClient(app)


class TestReadUsersCsv:
    def test_parses_all_five_users(self):
        assert len(DATOS_USUARIOS) == 5

    def test_contains_expected_names(self):
        names = {u["name"] for u in DATOS_USUARIOS}
        assert "María González" in names
        assert "Carlos Rodríguez" in names
        assert "Ana Martínez" in names
        assert "Roberto López" in names
        assert "Lucía Fernández" in names

    def test_fecha_nac_is_date_object(self):
        for u in DATOS_USUARIOS:
            assert u["fecha_nac"] is not None
            assert hasattr(u["fecha_nac"], "year")

    def test_fecha_nac_values(self):
        fechas = {}
        for u in DATOS_USUARIOS:
            fechas[u["name"]] = u["fecha_nac"]
        assert fechas["María González"].isoformat() == "1985-03-12"
        assert fechas["Carlos Rodríguez"].isoformat() == "1978-07-24"

    def test_empty_fields_become_none(self):
        carlos = next(u for u in DATOS_USUARIOS if u["name"] == "Carlos Rodríguez")
        assert carlos["nombre_banco"] is None
        assert carlos["cbu"] is None

    def test_non_empty_fields_are_strings(self):
        maria = next(u for u in DATOS_USUARIOS if u["name"] == "María González")
        assert isinstance(maria["nombre_banco"], str)
        assert isinstance(maria["cbu"], str)

    def test_sexo_values(self):
        sexos = {}
        for u in DATOS_USUARIOS:
            sexos[u["name"]] = u["sexo"]
        assert sexos["María González"] == "F"
        assert sexos["Carlos Rodríguez"] == "M"

    def test_es_productor_values(self):
        roberto = next(u for u in DATOS_USUARIOS if u["name"] == "Roberto López")
        assert roberto["es_productor_agropecuario"] == "Sí"
        maria = next(u for u in DATOS_USUARIOS if u["name"] == "María González")
        assert maria["es_productor_agropecuario"] == "No"

    def test_missing_file_raises_clear_error(self, monkeypatch, tmp_path):
        monkeypatch.setattr("main.os.path.dirname", lambda x: str(tmp_path))
        monkeypatch.setattr("main.os.path.exists", lambda x: False)
        with pytest.raises(FileNotFoundError) as exc_info:
            read_users_csv()
        assert "data/users.csv" in str(exc_info.value)
        assert "Verifica" in str(exc_info.value)


class TestCsrf:
    def test_token_round_trip(self):
        token = generate_csrf_token()
        assert verify_csrf_token(token) is True

    def test_tampered_token_rejected(self):
        token = generate_csrf_token()
        tampered = token[:-5] + "XXXXX"
        assert verify_csrf_token(tampered) is False

    def test_empty_token_rejected(self):
        assert verify_csrf_token("") is False

    def test_each_token_is_unique(self):
        tokens = [generate_csrf_token() for _ in range(10)]
        assert len(set(tokens)) == 10


class TestSessionCookies:
    def test_sign_unsign_round_trip(self):
        sid = "abc123session"
        signed = sign_session_id(sid)
        result = unsign_session_id(signed)
        assert result == sid

    def test_tampered_cookie_rejected(self):
        signed = sign_session_id("abc123")
        tampered = signed[:-2] + "XX"
        assert unsign_session_id(tampered) is None

    def test_empty_string_rejected(self):
        assert unsign_session_id("") is None

    def test_none_rejected(self):
        assert unsign_session_id(None) is None

    def test_different_session_ids_produce_different_signatures(self):
        sig1 = sign_session_id("id1")
        sig2 = sign_session_id("id2")
        assert sig1 != sig2


class TestHealthEndpoint:
    def test_returns_200(self, client):
        response = client.get("/health")
        assert response.status_code == 200

    def test_returns_ok_status(self, client):
        response = client.get("/health")
        data = response.json()
        assert data["status"] == "ok"


class TestHomeEndpoint:
    def test_returns_200(self, client):
        response = client.get("/")
        assert response.status_code == 200

    def test_contains_title(self, client):
        response = client.get("/")
        assert "Seleccionar Usuario" in response.text


class TestExceptionHandler:
    def test_unknown_route_returns_404_page(self, client):
        response = client.get("/ruta-que-no-existe-xyz")
        assert response.status_code == 404
        assert "Volver al inicio" in response.text
        assert "no existe" in response.text.lower()
