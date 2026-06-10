import pytest
from starlette.testclient import TestClient

from main import app, STEP_NAMES, get_next_step, get_prev_step


@pytest.fixture
def client():
    return TestClient(app)


def _start_session(client):
    """Start a session for Maria Gonzalez and return the cookies dict."""
    resp = client.get("/")
    text = resp.text
    csrf_start = text.find('name="csrf_token"')
    csrf_val_start = text.find('value="', csrf_start) + 7
    csrf_val_end = text.find('"', csrf_val_start)
    csrf = text[csrf_val_start:csrf_val_end]
    resp = client.post("/start", data={"csrf_token": csrf, "user_index": "0"}, follow_redirects=False)
    cookies = {}
    for name, cookie in resp.cookies.items():
        cookies[name] = cookie
    return cookies


class TestStepNavigation:
    def test_step_order(self):
        assert STEP_NAMES[0] == "titular"
        assert STEP_NAMES[1] == "conyuge_gate"
        assert STEP_NAMES[-1] == "grupo"

    def test_get_next_con_con_conyuge(self):
        session = {"incluir_conyuge": True}
        assert get_next_step("titular", session) == "conyuge_gate"
        assert get_next_step("conyuge_gate", session) == "conyuge"
        assert get_next_step("conyuge", session) == "hijos"
        assert get_next_step("hijos", session) == "ddjj_1"

    def test_get_next_con_sin_conyuge(self):
        session = {"incluir_conyuge": False}
        assert get_next_step("conyuge_gate", session) == "hijos"

    def test_get_prev_step(self):
        session = {"incluir_conyuge": True}
        assert get_prev_step("conyuge_gate", session) is not None
        assert get_prev_step("titular", session) is None


class TestStepRoutes:
    def test_get_step_sin_session_redirects(self, client):
        resp = client.get("/step/titular", follow_redirects=False)
        assert resp.status_code == 303

    def test_get_titular_con_session(self, client):
        cookies = _start_session(client)
        resp = client.get("/step/titular", cookies=cookies)
        assert resp.status_code == 200
        assert "González" in resp.text

    def test_get_conyuge_gate(self, client):
        cookies = _start_session(client)
        resp = client.get("/step/conyuge_gate", cookies=cookies)
        assert resp.status_code == 200
        assert "conyuge" in resp.text.lower()

    def test_get_conyuge_sin_incluir_redirige(self, client):
        cookies = _start_session(client)
        # Seleccionamos "No" en conyuge gate
        resp = client.get("/step/conyuge_gate", cookies=cookies)
        text = resp.text
        csrf_start = text.find('name="csrf_token"')
        csrf_val_start = text.find('value="', csrf_start) + 7
        csrf_val_end = text.find('"', csrf_val_start)
        csrf = text[csrf_val_start:csrf_val_end]
        client.post("/step/conyuge_gate", data={"csrf_token": csrf, "incluir_conyuge": "false"}, cookies=cookies)
        resp = client.get("/step/conyuge", cookies=cookies, follow_redirects=False)
        assert resp.status_code == 303

    def test_get_hijos(self, client):
        cookies = _start_session(client)
        resp = client.get("/step/hijos", cookies=cookies, follow_redirects=False)
        assert resp.status_code == 200

    def test_get_ddjj_1(self, client):
        cookies = _start_session(client)
        resp = client.get("/step/ddjj_1", cookies=cookies)
        assert resp.status_code == 200
        assert "Alteraciones" in resp.text

    def test_get_ddjj_2(self, client):
        cookies = _start_session(client)
        resp = client.get("/step/ddjj_2", cookies=cookies)
        assert resp.status_code == 200

    def test_get_datos_fisicos(self, client):
        cookies = _start_session(client)
        resp = client.get("/step/datos_fisicos", cookies=cookies)
        assert resp.status_code == 200
        assert "Peso" in resp.text

    def test_get_observaciones(self, client):
        cookies = _start_session(client)
        resp = client.get("/step/observaciones", cookies=cookies)
        assert resp.status_code == 200

    def test_get_grupo(self, client):
        cookies = _start_session(client)
        resp = client.get("/step/grupo", cookies=cookies)
        assert resp.status_code == 200
        assert "Plan" in resp.text

    def test_post_titular_valida_y_redirige(self, client):
        cookies = _start_session(client)
        resp = client.get("/step/titular", cookies=cookies)
        csrf = _extract_csrf(resp.text)
        resp = client.post("/step/titular", data={
            "csrf_token": csrf,
            "apellido_nombres": "Gonzalez Maria Elena",
            "sexo": "F",
            "fecha_nac": "1985-03-12",
            "nacionalidad": "Argentina",
            "estado_civil": "Casada",
            "tipo_doc": "DNI",
            "nro_doc": "28456123",
            "cuil_cuit": "27284561230",
            "domicilio": "Rivadavia 1540 3B",
            "localidad": "Rosario",
            "provincia": "Santa Fe",
            "codigo_postal": "2000",
            "celular": "+541134567890",
            "email": "maria.gonzalez@email.com",
            "puesto_cargo": "Administrativa",
            "actividad_economica": "Servicios",
            "es_productor_agropecuario": "No",
        }, cookies=cookies, follow_redirects=False)
        assert resp.status_code == 303
        assert resp.headers["location"] == "/step/conyuge_gate"

    def test_post_conyuge_gate_si(self, client):
        cookies = _start_session(client)
        resp = client.get("/step/conyuge_gate", cookies=cookies)
        csrf = _extract_csrf(resp.text)
        resp = client.post("/step/conyuge_gate", data={
            "csrf_token": csrf, "incluir_conyuge": "true"
        }, cookies=cookies, follow_redirects=False)
        assert resp.status_code == 303
        assert resp.headers["location"] == "/step/conyuge"

    def test_post_conyuge_gate_no(self, client):
        cookies = _start_session(client)
        resp = client.get("/step/conyuge_gate", cookies=cookies)
        csrf = _extract_csrf(resp.text)
        resp = client.post("/step/conyuge_gate", data={
            "csrf_token": csrf, "incluir_conyuge": "false"
        }, cookies=cookies, follow_redirects=False)
        assert resp.status_code == 303
        assert resp.headers["location"] == "/step/hijos"

    def test_post_observaciones(self, client):
        cookies = _start_session(client)
        resp = client.get("/step/observaciones", cookies=cookies)
        csrf = _extract_csrf(resp.text)
        resp = client.post("/step/observaciones", data={
            "csrf_token": csrf, "observaciones": "Sin observaciones"
        }, cookies=cookies, follow_redirects=False)
        assert resp.status_code == 303
        assert resp.headers["location"] == "/step/grupo"

    def test_post_grupo(self, client):
        cookies = _start_session(client)
        resp = client.get("/step/grupo", cookies=cookies)
        csrf = _extract_csrf(resp.text)
        resp = client.post("/step/grupo", data={
            "csrf_token": csrf,
            "plan": "BASICO",
            "nro_grupo_aspirante": "12345",
            "nro_grupo_asociado": "67890",
            "prepaga_obra_social": "Ninguna",
            "agencia_delegacion": "Rosario Centro",
            "nombre_asesor": "Juan Perez",
            "nro_asesor": "A001",
            "fecha_confeccion": "2026-06-08",
            "vigencia_solicitada": "12 meses",
        }, cookies=cookies, follow_redirects=False)
        assert resp.status_code == 303

    def test_post_sin_csrf_devuelve_403(self, client):
        cookies = _start_session(client)
        resp = client.post("/step/titular", data={}, cookies=cookies)
        assert resp.status_code == 403


def _extract_csrf(html: str) -> str:
    start = html.find('name="csrf_token"')
    val_start = html.find('value="', start) + 7
    val_end = html.find('"', val_start)
    return html[val_start:val_end]
