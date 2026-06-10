# PLAN.md -- Federada Form Experience - Implementation Plan

> Status: **Phase 2 In Progress** | Last updated: 2026-06-08
> This plan corresponds to AGENTS.md rev 2 (pre-fill + conyuge gate)

---

## Phase 0: Project Scaffolding

### 0.1 Repository setup
- [x] Create `.gitignore` with `output/`, `__pycache__/`, `*.pyc`, `.env`, `.venv/`
- [x] Create empty directories: `data/`, `output/`, `static/`, `templates/`
- [x] Move PDF template from `form_template/Solicitud Ingreso-CORPORATIVA-MAYO-2026-02.pdf` -> `data/federada_template.pdf`
- [x] Create `data/users.csv` with the 5 sample users from AGENTS.md Section 2.4

### 0.2 Dependencies & config
- [x] Create venv in .venv (Python 3.13)
- [x] Create `requirements.txt` with: `fastapi`, `uvicorn[standard]`, `jinja2`, `python-multipart`, `itsdangerous`, `pydantic[email]`, `reportlab`, `pdfrw`
- [x] Add test dependencies: `pytest`, `pytest-asyncio`, `httpx` to `requirements.txt`
- [x] Create `railway.toml` per AGENTS.md Section 3.6

---

## Phase 1: Core Infrastructure

### 1.0 Test scaffolding
- [x] Create `tests/` directory with `tests/__init__.py`
- [x] Create `tests/conftest.py` with shared pytest fixtures
- [x] Create `pytest.ini` with test path config, `asyncio_mode = auto`

### 1.1 Session store (`session_store.py`)
- [x] Thread-safe `dict` with `threading.Lock`
- [x] `create_session(data: dict) -> str`, `get_session`, `update_session`, `delete_session`, `cleanup_expired`
- [x] Session expiry: 2-hour TTL
- [x] Unit tests in `tests/test_session_store.py` (25 tests)

### 1.2 Pydantic models (`models.py`)
- [x] `TitularForm`, `TitularOriginalForm`, `ConyugeGateForm`, `ConyugeForm`
- [x] `HijoForm`, `HijosForm`, `DeclaracionJuradaForm`, `DatosFisicosForm`
- [x] `ObservacionesForm`, `GrupoForm`
- [x] Unit tests in `tests/test_models.py` (45 tests)

### 1.3 Base template (`templates/base.html`)
- [x] HTML5 boilerplate, Tailwind CDN, mobile viewport meta
- [x] Header with logo, progress bar, step counter, title block, content block
- [x] Flash message display, Federada brand colors

### 1.4 FastAPI app skeleton (`main.py`)
- [x] FastAPI app with Jinja2, CSRF, cookie signing, session helpers
- [x] `read_users_csv()`, `DATOS_USUARIOS`, exception handler, `/health`
- [x] Catch-all 404 route, stop navigation helpers
- [x] Unit tests in `tests/test_main.py` (23 tests)

---

## Phase 2: User Selection & Session Creation

### 2.1 User selection screen (`templates/select_user.html`)
- [x] Lists all users from CSV as full-width tappable cards
- [x] Form POST to `/start` with CSRF token and `user_index`
- [x] GET `/` renders select_user.html with DATOS_USUARIOS

### 2.2 Routes
- [x] POST `/start` validates CSRF, gets user by index
- [x] Creates session with `titular` (TitularForm.model_dump) and `titular_original` (deepcopy)
- [x] Sets signed session cookie (httponly, samesite=lax, 2h), redirects 303 to `/step/titular`
- [x] Unit tests in `tests/test_routes_select.py` (8 tests)

### 2.3 CSV parsing
- [x] `fecha_nac`: YYYY-MM-DD string -> date, empty fields -> None
- [x] Tested in `tests/test_main.py` (shared with 1.4)

---

## Phase 3: Form Steps -- Data Entry

### 3.1 Titular step
- [x] GET `/step/titular`: renders form with prefill from session
- [x] POST `/step/titular`: validates, saves, redirects to conyuge_gate

### 3.2 Conyuge gate step
- [x] Gate question with Si/No toggle, pre-select based on estado_civil
- [x] Redirects conditionally

### 3.3 - 3.9 Remaining steps
- [x] Conyuge data, Hijos (dynamic), DDJJ I & II, Datos Fisicos, Observaciones, Grupo

### 3.10 Navigation logic
- [x] Progress bar, Atras/Siguiente, resumability
- [x] Unit tests in `tests/test_routes_steps.py`

## 3.11 Test Navigation
- [ ] Validate navigation back and forth
- [ ] Validate session data persist

## 3.12 Rule based experience
- [ ] Simplify form experience based in rules
- [ ] Enforce form experience based in rules
---

## Phase 4: Review & PDF Generation

### 4.1 Review screen
- [ ] GET `/review`: shows all data with "Modificado" badges
- [ ] Sections: Titular, Conyuge, Hijos, DDJJ, Datos Fisicos, Observaciones, Grupo
- [ ] "Editar" links, "Confirmar y Generar PDF" button

### 4.2 PDF generation (`pdf_filler.py`)
- [ ] FIELD_MAP with TODO coordinates
- [ ] `generate_pdf()` using reportlab + pdfrw
- [ ] Unit tests in `tests/test_pdf_filler.py`

### 4.3 Generate & Download routes
- [ ] POST `/generate`, GET `/complete`, GET `/download/{filename}`
- [ ] Unit tests in `tests/test_routes_generate.py`

---

## Phase 5: Polish & Edge Cases

### 5.1 Error handling
- [ ] Session expired -> redirect, CSRF mismatch -> 403, generic error page
- [ ] Unit tests in `tests/test_error_handling.py`

### 5.2 UI polish
- [ ] Touch targets >= 48px, font-size 16px, focus/error states
- [ ] Loading spinner, responsive layout

### 5.3 Session security
- [ ] Signed cookies, CSRF on every POST

### 5.4 Resumability
- [ ] Return to last completed step within 2h window

---

## Phase 6: Testing & Verification

### 6.1 Unit test suite
- [ ] `pytest tests/` -- all pass

### 6.2 Manual testing checklist
- [ ] End-to-end wizard flow, pre-fill, conyuge gate, hijos, DDJJ, PDF download
- [ ] Mobile viewport (375px), validation errors, session expiry

---

## Implementation Order

| Phase | Description | Status |
|---|---|---|
| 0 | Scaffolding | Done |
| 1 | Core infrastructure | Done |
| 2 | User selection & session | Done |
| 3 | Form steps + route tests | In Progress |
| 4 | Review & PDF + tests | Pending |
| 5 | Polish & error tests | Pending |
| 6 | Test suite run + manual | Pending |

---

## Test File Map

| Source Module | Test File | Status |
|---|---|---|
| `session_store.py` | `tests/test_session_store.py` | 25 tests |
| `models.py` | `tests/test_models.py` | 45 tests |
| `main.py` (CSRF, cookies, CSV, health) | `tests/test_main.py` | 23 tests |
| `main.py` (select user routes) | `tests/test_routes_select.py` | 8 tests |
| `main.py` (form step routes) | `tests/test_routes_steps.py` | Pending |
| `main.py` (generate/download routes) | `tests/test_routes_generate.py` | Pending |
| `main.py` (error handling) | `tests/test_error_handling.py` | Pending |
| `pdf_filler.py` | `tests/test_pdf_filler.py` | Pending |

---

## Notes

- **Ignore `pm/` folder**: Per AGENTS.md Section 5.0
- **Unit testing via pytest**: Tests run incrementally after each source module
- **No Docker**: Railway deployment via `railway.toml`
- **Single file routes**: All routes in `main.py`
