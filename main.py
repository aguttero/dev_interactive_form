import copy
import csv
import logging
import os
import secrets
from datetime import date
from typing import Any, Optional

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from itsdangerous import BadData, SignatureExpired, URLSafeTimedSerializer

from models import (
    ConyugeForm,
    ConyugeGateForm,
    DatosFisicosForm,
    DatosFisicosMemberData,
    DDJJMemberEntry,
    DDJJMemberResponse,
    DeclaracionJuradaForm,
    GrupoForm,
    HijoForm,
    HijosForm,
    ObservacionesForm,
    TitularForm,
    TitularOriginalForm,
)
from session_store import create_session, get_session, update_session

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

TITULAR_FIELDS = [
    "apellido_nombres", "sexo", "fecha_nac", "nacionalidad", "estado_civil",
    "tipo_doc", "nro_doc", "cuil_cuit", "domicilio", "localidad", "provincia",
    "codigo_postal", "celular", "email", "puesto_cargo", "actividad_economica",
    "es_productor_agropecuario", "nombre_banco", "cbu",
]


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
    ctx = make_template_context(request, title="Seleccionar Usuario")
    ctx["usuarios"] = DATOS_USUARIOS
    return templates.TemplateResponse(request, "select_user.html", ctx)


@app.post("/start")
async def start_session(request: Request):
    form = await request.form()
    csrf_token = form.get("csrf_token", "")
    if not verify_csrf_token(str(csrf_token)):
        ctx = make_template_context(
            request, title="Error",
            flash_message="Token de seguridad invalido. Volve a intentar.",
            flash_type="error",
        )
        return templates.TemplateResponse(request, "error.html", ctx, status_code=403)

    user_index = int(form.get("user_index", -1))
    if user_index < 0 or user_index >= len(DATOS_USUARIOS):
        raise HTTPException(status_code=400, detail="Usuario no valido.")

    csv_row = DATOS_USUARIOS[user_index]
    titular_data = {k: csv_row[k] for k in TITULAR_FIELDS if k in csv_row}
    titular = TitularForm(**titular_data)

    # Need to keep a deep copy of original data. Currently, the deep copy
    # approach is to store the whole object model instance which is json-serializable.
    titular_original_data = copy.deepcopy(titular_data)

    session_data: dict[str, Any] = {
        "titular": titular.model_dump(),
        "titular_original": titular_original_data,
        "incluir_conyuge": None,
        "conyuge": None,
        "hijos": [],
        "current_step": "titular",
        "total_steps": 7,
    }
    session_id = create_session(session_data)
    signed = sign_session_id(session_id)

    response = RedirectResponse(url="/step/titular", status_code=303)
    response.set_cookie(
        key=COOKIE_SESSION,
        value=signed,
        max_age=SESSION_MAX_AGE,
        httponly=True,
        samesite="lax",
    )
    return response


STEP_TEMPLATE = {
    "titular": "step_titular.html",
    "conyuge_gate": "step_conyuge_gate.html",
    "conyuge": "step_conyuge.html",
    "hijos": "step_hijos.html",
    "ddjj_1": "step_ddjj_1.html",
    "ddjj_2": "step_ddjj_2.html",
    "datos_fisicos": "step_datos_fisicos.html",
    "observaciones": "step_observaciones.html",
    "grupo": "step_grupo.html",
}


def _get_step_model(step_name: str):
    mapping = {
        "titular": TitularForm,
        "conyuge_gate": ConyugeGateForm,
        "conyuge": ConyugeForm,
        "datos_fisicos": DatosFisicosForm,
        "observaciones": ObservacionesForm,
        "grupo": GrupoForm,
    }
    return mapping.get(step_name)


def _require_session(request: Request):
    sid = get_session_id(request)
    if not sid:
        return None
    sess = get_session(sid)
    if not sess:
        return None
    return sid, sess


def _step_progress(session: dict) -> tuple[int, int]:
    step_idx = get_step_index(session.get("current_step", "titular"))
    step_idx = max(step_idx, 0)
    total = session.get("total_steps", 7)
    return step_idx + 1, total


@app.get("/step/{step_name}")
async def step_get(request: Request, step_name: str):
    result = _require_session(request)
    if result is None:
        return RedirectResponse(url="/", status_code=303)
    sid, session = result

    if step_name not in STEP_NAMES:
        raise HTTPException(status_code=404, detail="Paso no encontrado.")

    if step_name == "conyuge" and not session.get("incluir_conyuge"):
        return RedirectResponse(url="/step/hijos", status_code=303)

    session["current_step"] = step_name
    update_session(sid, "current_step", step_name)

    current_idx, total = _step_progress(session)
    title = STEP_TITLES.get(step_name, step_name)
    template_name = STEP_TEMPLATE.get(step_name, "base.html")

    ctx = make_template_context(request, title=title, current_step_index=current_idx, total_steps=total)
    ctx["step_name"] = step_name
    ctx["session_data"] = session

    if step_name == "conyuge_gate":
        estado = session.get("titular", {}).get("estado_civil", "")
        pre_no = any(t in estado.lower() for t in ["solter", "divorciad", "viud"])
        ctx["pre_select_no"] = pre_no

    if step_name == "hijos":
        hijos_data = session.get("hijos", [])
        ctx["hijos"] = hijos_data
        ctx["hijos_count"] = len(hijos_data)

    return templates.TemplateResponse(request, template_name, ctx)


@app.post("/step/{step_name}")
async def step_post(request: Request, step_name: str):
    result = _require_session(request)
    if result is None:
        return RedirectResponse(url="/", status_code=303)
    sid, session = result

    if step_name not in STEP_NAMES:
        raise HTTPException(status_code=404, detail="Paso no encontrado.")

    form = await request.form()
    csrf_token = form.get("csrf_token", "")
    if not verify_csrf_token(str(csrf_token)):
        return templates.TemplateResponse(request, "error.html",
            make_template_context(request, title="Error",
                flash_message="Token de seguridad invalido. Volve a intentar.",
                flash_type="error"), status_code=403)

    if step_name == "conyuge_gate":
        incluir = form.get("incluir_conyuge", "false") == "true"
        update_session(sid, "incluir_conyuge", incluir)
        total = 8 if incluir else 7
        update_session(sid, "total_steps", total)
        if incluir:
            update_session(sid, "current_step", "conyuge")
        else:
            update_session(sid, "conyuge", None)
            update_session(sid, "current_step", "hijos")
        next_step = "conyuge" if incluir else "hijos"
        return RedirectResponse(url=f"/step/{next_step}", status_code=303)

    if step_name == "hijos":
        hijos_list = []
        i = 0
        while True:
            apellido = form.get(f"hijos[{i}][apellido_nombres]", "")
            if not apellido:
                break
            try:
                hijo = HijoForm(
                    apellido_nombres=apellido,
                    sexo=str(form.get(f"hijos[{i}][sexo]", "M")),
                    fecha_nac=date.fromisoformat(str(form.get(f"hijos[{i}][fecha_nac]", ""))),
                    nacionalidad=str(form.get(f"hijos[{i}][nacionalidad]", "")),
                    estado_civil=str(form.get(f"hijos[{i}][estado_civil]", "")),
                    tipo_doc=str(form.get(f"hijos[{i}][tipo_doc]", "")),
                    nro_doc=str(form.get(f"hijos[{i}][nro_doc]", "")),
                    cuil_cuit=str(form.get(f"hijos[{i}][cuil_cuit]", "")),
                    celular=str(form.get(f"hijos[{i}][celular]", "")),
                    email=str(form.get(f"hijos[{i}][email]", "")),
                    domicilio=str(form.get(f"hijos[{i}][domicilio]", "")),
                    localidad=str(form.get(f"hijos[{i}][localidad]", "")),
                    codigo_postal=str(form.get(f"hijos[{i}][codigo_postal]", "")),
                )
                hijos_list.append(hijo.model_dump())
            except Exception:
                break
            i += 1
        update_session(sid, "hijos", hijos_list)
        update_session(sid, "current_step", "ddjj_1")
        return RedirectResponse(url="/step/ddjj_1", status_code=303)

    if step_name == "ddjj_1" or step_name == "ddjj_2":
        members = []
        member_types = _get_active_members(session)
        for mt, label in member_types:
            responses = {}
            for field in form:
                if field.startswith(f"ddjj_{mt}_"):
                    subitem = field[len(f"ddjj_{mt}_"):]
                    if subitem.endswith("_detalle"):
                        continue
                    detalle_key = f"ddjj_{mt}_{subitem}_detalle"
                    respuesta_val = str(form.get(field, "false")).lower()
                    detalle = str(form.get(detalle_key, "") or "")
                    responses[subitem] = DDJJMemberResponse(
                        respuesta=respuesta_val in ("true", "si", "yes"),
                        detalle=detalle if detalle else None,
                    )
            members.append(DDJJMemberEntry(
                member_type=mt,
                member_label=label,
                responses=responses,
            ).model_dump())
        update_session(sid, step_name, members)
        update_session(sid, "current_step", get_next_step(step_name, session) or "grupo")
        return RedirectResponse(url=f"/step/{session['current_step']}", status_code=303)

    if step_name == "datos_fisicos":
        members = []
        member_types = _get_active_members(session)
        for mt, label in member_types:
            data = {
                "member_type": mt,
                "member_label": label,
                "peso": _to_float(form.get(f"peso_{mt}", "")),
                "altura": _to_float(form.get(f"altura_{mt}", "")),
                "ciclo_menstrual": str(form.get(f"ciclo_{mt}", "") or "") or None,
                "fum": _to_date(form.get(f"fum_{mt}", "")),
                "fum_irregular": form.get(f"irregular_{mt}", "") == "true",
                "motivo_ausencia_fum": str(form.get(f"motivo_fum_{mt}", "") or "") or None,
            }
            members.append(data)
        update_session(sid, "datos_fisicos", members)
        update_session(sid, "current_step", "observaciones")
        return RedirectResponse(url="/step/observaciones", status_code=303)

    if step_name == "observaciones":
        obs = str(form.get("observaciones", ""))
        update_session(sid, "observaciones", obs)
        update_session(sid, "current_step", "grupo")
        return RedirectResponse(url="/step/grupo", status_code=303)

    model = _get_step_model(step_name)
    if model:
        form_data = _extract_form_data(form, step_name, session)
        try:
            validated = model(**form_data)
        except Exception:
            current_idx, total = _step_progress(session)
            title = STEP_TITLES.get(step_name, step_name)
            template_name = STEP_TEMPLATE.get(step_name, "base.html")
            ctx = make_template_context(request, title=title, current_step_index=current_idx, total_steps=total,
                flash_message="Revisa los campos con errores.", flash_type="error")
            ctx["step_name"] = step_name
            ctx["session_data"] = session
            ctx["prefill"] = form_data
            return templates.TemplateResponse(request, template_name, ctx)
        if step_name == "titular":
            update_session(sid, "titular", validated.model_dump())
        else:
            update_session(sid, step_name, validated.model_dump())
        update_session(sid, "current_step", get_next_step(step_name, session) or "grupo")
        return RedirectResponse(url=f"/step/{session['current_step']}", status_code=303)

    next_step = get_next_step(step_name, session) or "grupo"
    return RedirectResponse(url=f"/step/{next_step}", status_code=303)


def _get_active_members(session: dict) -> list[tuple[str, str]]:
    members: list[tuple[str, str]] = [
        ("titular", session.get("titular", {}).get("apellido_nombres", "Titular")),
    ]
    if session.get("incluir_conyuge") and session.get("conyuge"):
        members.append(("conyuge", session.get("conyuge", {}).get("apellido_nombres", "Conyuge")))
    for i, hijo in enumerate(session.get("hijos", [])):
        members.append((f"hijo_{i}", hijo.get("apellido_nombres", f"Hijo {i+1}")))
    return members


def _to_float(val: Any) -> Optional[float]:
    try:
        return float(str(val)) if str(val).strip() else None
    except (ValueError, TypeError):
        return None


def _to_date(val: Any) -> Optional[date]:
    try:
        s = str(val).strip()
        return date.fromisoformat(s) if s else None
    except (ValueError, TypeError):
        return None


def _extract_form_data(form, step_name: str, session: dict) -> dict[str, Any]:
    data: dict[str, Any] = {}
    for field in form:
        if field == "csrf_token":
            continue
        val = str(form[field])
        if field in ("fecha_nac", "fecha_confeccion"):
            data[field] = date.fromisoformat(val) if val else None
        elif field in ("nombre_banco", "cbu"):
            data[field] = val if val else None
        else:
            data[field] = val
    return data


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
