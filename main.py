import csv
import logging
import os
import secrets
from datetime import date
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from itsdangerous import BadData, SignatureExpired, URLSafeTimedSerializer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-prod")
CSRF_MAX_AGE = 3600
SESSION_MAX_AGE = 7200
COOKIE_SESSION = "session_id"

csrf_serializer = URLSafeTimedSerializer(SECRET_KEY, salt="csrf")
session_serializer = URLSafeTimedSerializer(SECRET_KEY, salt="session")

app = FastAPI(title="Federada Form Experience")
templates = Jinja2Templates(directory="templates")
templates.env.cache_size = 0

# Mount the static directory to the "/static" path
app.mount("/static", StaticFiles(directory="static"), name="static")

STEP_NAMES = [
    "titular",
    "conyuge_gate",
    "conyuge",
    "hijos",
    "ddjj_1",
    "ddjj_2",
    "datos_fisicos",
    "observaciones",
    "grupo",
]

STEP_TITLES = {
    "titular": "Datos del Titular",
    "conyuge_gate": "Conyuge",
    "conyuge": "Datos del Conyuge",
    "hijos": "Hijos",
    "ddjj_1": "Declaracion Jurada I",
    "ddjj_2": "Declaracion Jurada II",
    "datos_fisicos": "Datos Fisicos",
    "observaciones": "Observaciones",
    "grupo": "Datos del Grupo",
}


def generate_csrf_token() -> str:
    return csrf_serializer.dumps(secrets.token_hex(8), salt="csrf")


def verify_csrf_token(token: str) -> bool:
    try:
        csrf_serializer.loads(token, max_age=CSRF_MAX_AGE, salt="csrf")
        return True
    except (BadData, SignatureExpired):
        return False


def sign_session_id(session_id: str) -> str:
    return session_serializer.dumps(session_id, salt="session")


def unsign_session_id(signed: Optional[str]) -> Optional[str]:
    if signed is None:
        return None
    try:
        return session_serializer.loads(signed, max_age=SESSION_MAX_AGE, salt="session")
    except (BadData, SignatureExpired):
        return None


def get_session_id(request: Request) -> Optional[str]:
    signed = request.cookies.get(COOKIE_SESSION)
    if not signed:
        return None
    return unsign_session_id(signed)


def read_users_csv() -> list[dict[str, Any]]:
    csv_path = os.path.join(os.path.dirname(__file__), "data", "users.csv")
    if not os.path.exists(csv_path):
        raise FileNotFoundError(
            "No se encontro el archivo data/users.csv. "
            "Verifica que el archivo exista en la carpeta data/."
        )
    usuarios: list[dict[str, Any]] = []
    with open(csv_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            parsed: dict[str, Any] = {}
            for key, value in row.items():
                key = key.strip()
                value = value.strip()
                if key == "fecha_nac":
                    parsed[key] = date.fromisoformat(value) if value else None
                elif value == "":
                    parsed[key] = None
                else:
                    parsed[key] = value
            usuarios.append(parsed)
    return usuarios


DATOS_USUARIOS = read_users_csv()


def make_template_context(
    request: Request,
    title: str = "",
    current_step_index: int = 0,
    total_steps: int = 0,
    flash_message: str = "",
    flash_type: str = "",
    **kwargs: Any,
) -> dict[str, Any]:
    return {
        "request": request,
        "title": title,
        "current_step_index": current_step_index,
        "total_steps": total_steps,
        "flash_message": flash_message,
        "flash_type": flash_type,
        "csrf_token": generate_csrf_token(),
        **kwargs,
    }


def get_step_index(step_name: str) -> int:
    try:
        return STEP_NAMES.index(step_name)
    except ValueError:
        return -1


def get_prev_step(step_name: str, session: dict[str, Any]) -> Optional[str]:
    idx = get_step_index(step_name)
    if idx <= 0:
        return None
    if idx > 1 and (
        step_name == "conyuge" or (idx >= 2 and not session.get("incluir_conyuge"))
    ):
        adjusted = [
            s
            for i, s in enumerate(STEP_NAMES)
            if i != 2 or session.get("incluir_conyuge")
        ]
        try:
            prev_idx = adjusted.index(step_name) - 1
            return adjusted[prev_idx] if prev_idx >= 0 else None
        except (ValueError, IndexError):
            return None
    return STEP_NAMES[idx - 1]


def get_next_step(step_name: str, session: dict[str, Any]) -> Optional[str]:
    idx = get_step_index(step_name)
    if idx < 0:
        return None
    if idx == 1:
        return "conyuge" if session.get("incluir_conyuge") else "hijos"
    forward = STEP_NAMES[idx + 1] if idx + 1 < len(STEP_NAMES) else None
    if forward == "conyuge" and not session.get("incluir_conyuge"):
        return get_next_step("conyuge", session)
    return forward


@app.get("/health")
async def health():
    return JSONResponse({"status": "ok"})


@app.get("/")
async def home(request: Request):
    ctx = make_template_context(request, title="Prototipo Experiencia")
    return templates.TemplateResponse(request, "base.html", ctx)


@app.get("/{path:path}")
async def catch_all(request: Request, path: str):
    ctx = make_template_context(
        request,
        title="Error",
        flash_message="La pagina que buscas no existe.",
        flash_type="error",
    )
    return templates.TemplateResponse(request, "error.html", ctx, status_code=404)


@app.exception_handler(Exception)
async def handle_exception(request: Request, exc: Exception):
    logger.error(f"Error: {exc}", exc_info=True)
    mensaje = "Ocurrio un error inesperado. Por favor, volve a intentar."
    if isinstance(exc, HTTPException):
        mensaje = exc.detail
    return templates.TemplateResponse(
        request,
        "error.html",
        make_template_context(
            request, title="Error", flash_message=mensaje, flash_type="error"
        ),
        status_code=getattr(exc, "status_code", 500),
    )
