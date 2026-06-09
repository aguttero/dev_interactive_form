# PLAN.md — Federada Form Experience · Implementation Plan

> Status: **Phase 0 Complete, 1.1 Complete** | Last updated: 2026-06-08
> This plan corresponds to AGENTS.md rev 2 (pre-fill + cónyuge gate)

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

**Success criteria**:  `pip install -r requirements.txt` in .venv succeeds. Directory tree matches AGENTS.md Section 3.2.

---

## Phase 1: Core Infrastructure

### 1.0 Test scaffolding
- [x] Create `tests/` directory with `tests/__init__.py`
- [x] Create `tests/conftest.py` with shared pytest fixtures:
  - `sample_csv_rows` -- 5 user dicts matching users.csv
  - `sample_session` -- full session dict with Titular, Conyuge, Hijos, DDJJ, etc.
- [x] Create `pytest.ini` with test path config, `asyncio_mode = auto`

### 1.1 Session store (`session_store.py`)
- [x] Thread-safe `dict` with `threading.Lock`
- [x] `create_session(data: dict) -> str` -- returns session ID (uuid4 hex)
- [x] `get_session(session_id: str) -> dict | None` -- returns None if expired
- [x] `update_session(session_id: str, key: str, value)` 
- [x] `delete_session(session_id: str)` 
- [x] Session expiry: 2-hour TTL, checked on every access. Expired sessions auto-deleted.
- [x] `cleanup_expired()` -- batch cleanup helper
- [x] Unit tests in `tests/test_session_store.py`:
  - create_session returns valid hex ID, stores data with `_created_at`
  - get_session returns stored data
  - get_session returns None for nonexistent/malformed ID
  - Session expiry: get_session returns None after TTL, deletes session
  - update_session merges key/value into existing session
  - update_session is no-op for nonexistent session
  - delete_session removes session, no-op for nonexistent session
  - cleanup_expired removes only expired sessions, leaves active ones
  - Thread safety: concurrent access does not corrupt store

### 1.2 Pydantic models (`models.py`)
All models with `Form` suffix, per AGENTS.md Section 6.2:

- [x] `TitularForm` -- all 20 fields from CSV, dates as `date`, optionals with `Optional[str] = None`
- [x] `TitularOriginalForm` -- same fields, for immutable CSV snapshot
- [x] `ConyugeGateForm` -- single `incluir_conyuge: bool`
- [x] `ConyugeForm` -- same fields as TitularForm
- [x] `HijoForm` -- 13 fields (Apellido, sexo, edad, fecha nac, nacionalidad, estado civil, tipo doc, nro doc, CUIL/CUIT, celular, email, domicilio, localidad, C. postal)
- [x] `HijosForm` -- `hijos: list[HijoForm]`, max 6
- [x] `DeclaracionJuradaForm` -- nested per-member yes/no + detalle fields for all 30+ sub-items
- [x] `DatosFisicosForm` -- peso, altura, ciclo menstrual, FUM, irregularidad, motivo ausencia FUM (per member)
- [x] `ObservacionesForm` -- single `observaciones: str` (optional)
- [x] `GrupoForm` -- plan, nro grupo aspirante, nro grupo asociado, prepaga/obra social, agencia, nombre asesor, nro asesor, fecha confeccion, vigencia solicitada
- [x] Unit tests in `tests/test_models.py`:
  - Each Form: valid data passes validation
  - Each Form: missing required fields raises ValidationError
  - Each Form: wrong types raises ValidationError
  - TitularForm/TitularOriginalForm: date parsing from YYYY-MM-DD string
  - TitularForm/TitularOriginalForm: optional fields accept None
  - ConyugeGateForm: bool accepts True/False (coerces str/int in lax mode)
  - HijosForm: accepts up to 6 hijos, rejects 7+

### 1.3 Base template (`templates/base.html`)
- [x] HTML5 boilerplate, Tailwind CDN, mobile viewport meta
- [x] Header with logo (`static/logo/Logo-Federada-Cobertura-Medica.svg`)
- [x] Progress bar component (filled/unfilled segments, dynamic denominator)
- [x] Step counter text ("Paso X de Y")
- [x] Title block (current step name)
- [x] Content block for child templates
- [x] Flash message display (error/success/info styles)
- [x] Federada brand colors via Tailwind config (red, dark, gray, offwhite, lightgray, prefill)
- [x] No inline JS -- scripts deferred to child templates

### 1.4 FastAPI app skeleton (`main.py`)
- [x] FastAPI app with Jinja2 templates configured
- [x] CSRF via `itsdangerous.URLSafeTimedSerializer` -- `generate_csrf_token()` and `verify_csrf_token()` helpers (with random nonce)
- [x] Cookie-signing via `itsdangerous.URLSafeTimedSerializer` (handles None gracefully)
- [x] `get_session_id(request) -> str | None` dependency
- [x] `read_users_csv() -> list[dict]` -- reads `data/users.csv` on startup
- [x] `DATOS_USUARIOS` module-level variable loaded from CSV
- [x] `SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-prod")`
- [x] Exception handler: catches all exceptions, renders error page with Spanish message
- [x] GET `/health` -> `{"status": "ok"}`
- [x] Catch-all route for 404s returning Spanish error page
- [x] `make_template_context()` helper for consistent template context
- [x] Step navigation helpers: `get_step_index()`, `get_next_step()`, `get_prev_step()`
- [x] Unit tests in `tests/test_main.py` (23 tests):
  - read_users_csv: parses all 5 users, accented names, date parsing, None for empty fields
  - read_users_csv: raises clear error when CSV missing
  - CSRF: token round-trip, tampered token rejected, uniqueness
  - Cookie: sign/unsign round-trip, tampered cookie rejected, None handled
  - Health endpoint returns 200 with `{"status": "ok"}`
  - Home page returns 200 with "Bienvenido"
  - 404 catch-all returns Spanish error page

**Success criteria**: App starts with `uvicorn main:app`. Health endpoint responds. Templates render.

---

## Phase 2: User Selection & Session Creation

### 2.1 User selection screen (`templates/select_user.html`)
- [ ] Lists all users from CSV
- [ ] Shows `name` column as display name
- [ ] Each user is a full-width tappable card (48px+ height)
- [ ] `<form method="POST" action="/start">` with hidden input for selected user index
- [ ] CSRF token in form

### 2.2 Routes
- [ ] GET `/` -> reads `DATOS_USUARIOS`, renders `select_user.html`
- [ ] POST `/start` -> validates CSRF, gets user row by index, creates session:
  - `session["titular"]` = parsed TitularForm from CSV row
  - `session["titular_original"]` = parsed TitularOriginalForm (immutable copy)
  - `session["incluir_conyuge"]` = None (not decided yet)
  - `session["conyuge"]` = None
  - `session["hijos"]` = []
  - `session["current_step"]` = "titular"
  - `session["steps"]` = ["titular"] (list of visited steps)
  - `session["total_steps"]` = 7 (adjusts when conyuge gate is answered)
- [ ] Sets signed session cookie, redirects to `/step/titular`
- [ ] Unit tests in `tests/test_routes_select.py`:
  - GET / returns 200, contains user names
  - POST /start with valid user -> 302 redirect to /step/titular
  - POST /start creates session with all expected keys
  - POST /start stores TitularOriginal as independent copy (mutating titular does not affect original)
  - POST /start without CSRF -> 403

### 2.3 CSV parsing
- [ ] `fecha_nac`: `YYYY-MM-DD` string -> `datetime.date` object
- [ ] Empty string fields -> `None`
- [ ] Handles comma-separated values within columns
- [ ] Falls back gracefully if CSV missing (startup error in Spanish)
- [ ] Unit tests in `tests/test_main.py` (shared with 1.4)

**Success criteria**: User selects a name, session is created, redirected to Titular step.

---

## Phase 3: Form Steps -- Data Entry

### 3.1 Titular step (`step_titular.html`, routes)
- [ ] GET `/step/titular`: renders form with `prefill` context from `session["titular"]`
- [ ] Pre-filled fields: `#FFF8E1` background, with **one** banner at top: "Podes editar cualquier dato pre-cargado"
- [ ] Empty fields: standard `#F5F5F5` background
- [ ] All fields editable -- no readonly fields
- [ ] Correct `inputmode` attributes (tel, numeric, email)
- [ ] `autocomplete` attributes
- [ ] POST `/step/titular`: validates TitularForm, saves to `session["titular"]`, redirects to `/step/conyuge_gate`
- [ ] "Siguiente" button, no "Atras" on first step

### 3.2 Conyuge gate step (`step_conyuge_gate.html`)
- [ ] Single question: "Vas a incluir a tu conyuge o concubino/a en la cobertura?"
- [ ] Two large buttons: "Si, incluirlo/a" / "No, continuar sin conyuge" (toggle, not form)
- [ ] Pre-select based on Titular's `estado_civil`:
  - `Soltero/a`, `Divorciado/a`, `Viudo/a` -> pre-select "No"
  - `Casado/a`, `Union convivencial` -> pre-select "Si"
- [ ] POST saves `session["incluir_conyuge"]`, adjusts `session["total_steps"]`
- [ ] If "Si" -> redirect to `/step/conyuge`
- [ ] If "No" -> set `session["conyuge"] = None`, redirect to `/step/hijos`

### 3.3 Conyuge data step (`step_conyuge.html`) -- conditional
- [ ] GET only accessible if `session["incluir_conyuge"]` is True
- [ ] All fields blank (not pre-filled from any CSV)
- [ ] Same field layout as Titular
- [ ] POST validates ConyugeForm, saves to `session["conyuge"]`
- [ ] "Atras" returns to conyuge gate, "Siguiente" goes to hijos

### 3.4 Hijos step (`step_hijos.html`) -- dynamic
- [ ] Starts with 0 hijos shown
- [ ] "Agregar hijo" button (full width, Federada Red outline)
- [ ] Each hijo: collapsible card with 13 fields + "Eliminar" button (red, small)
- [ ] Max 6 hijos -- button hides at 6
- [ ] POST: validates at most 6 HijoForms, saves to `session["hijos"]`
- [ ] Atras/Siguiente navigation

### 3.5 Declaracion Jurada I (`step_ddjj_1.html`) -- items 1-5
- [ ] Shows categories one at a time (accordion or sequential sections):
  1. Alteraciones visuales (5 sub-items)
  2. Enfermedades (8 sub-items)
  3. Cirugias/biopsia
  4. Internaciones programadas
  5. Internaciones pasadas
- [ ] Per sub-item: one row per member with "Si"/"No" toggle buttons
- [ ] Members shown: Titular + Conyuge (if included) + Hijos (if any)
- [ ] "Si" answer -> reveals textarea "Detalle" below
- [ ] POST saves DDJJ I data to session

### 3.6 Declaracion Jurada II (`step_ddjj_2.html`) -- items 6-10
- [ ] Categories:
  6. Enfermedades cronicas (5 sub-items)
  7. Tratamientos terapeuticos (6 sub-items)
  8. CUD
  9. Alteracion mordida
  10. Medicacion
- [ ] Same pattern as DDJJ I
- [ ] POST saves DDJJ II data to session

### 3.7 Datos Fisicos (`step_datos_fisicos.html`)
- [ ] Per member: Peso (kg), Altura (cm)
- [ ] Per female member: Ciclo menstrual, FUM, Irregularidad, Motivo ausencia FUM
- [ ] Sex is known from Titular/Conyuge/Hijo forms -- automatically show/hide female fields
- [ ] POST validates DatosFisicosForm, saves to session

### 3.8 Observaciones (`step_observaciones.html`)
- [ ] Single textarea, optional
- [ ] Label: "Observaciones adicionales (Opcional)"
- [ ] POST saves (or saves empty string)

### 3.9 Datos del Grupo (`step_grupo.html`)
- [ ] 9 fields: Plan, Nro Grupo Aspirante, Nro Grupo Asociado, Prepaga/Obra Social, Agencia/Oficina/Delegacion, Nombre asesor, Nro asesor, Fecha confeccion, Vigencia solicitada
- [ ] POST validates GrupoForm, saves to session

### 3.10 Navigation logic (shared across all steps)
- [ ] Progress bar: `current_step_index` / `total_steps` with dynamic denominator
- [ ] Step name displayed below progress bar
- [ ] "Atras" button: goes to previous step (GET, no validation re-run)
- [ ] "Siguiente" button: validates current step (POST), then redirects to next
- [ ] Step order is fixed -- no skipping
- [ ] Resumability: GET any step checks session exists, if `current_step` is ahead, allow navigation back
- [ ] Unit tests in `tests/test_routes_steps.py`:
  - Step order: correct next/previous step for each step
  - Dynamic step count: total_steps adjusts when conyuge excluded
  - Conyuge gate "No": skips conyuge data step, proceeds to hijos
  - Conyuge gate "Si": proceeds to conyuge data step
  - POST each step: valid data updates session and redirects
  - POST each step: invalid data returns 422 with errors
  - Session required: GET/POST step without session redirects to /
  - Resumability: user can navigate back to visited steps

**Success criteria**: Each step renders correctly on mobile viewport. Validation errors show inline in Spanish. Navigation flows correctly through all steps including conditional conyuge.

---

## Phase 4: Review & PDF Generation

### 4.1 Review screen (`templates/review.html`)
- [ ] GET `/review`: reads all session data, computes `titular_changes` (diff between `titular` and `titular_original`)
- [ ] Sections displayed:
  - Titular (with "Modificado" badges where CSV values changed)
  - Conyuge (shows "No incluido" if gate was No, else shows data)
  - Hijos (list of hijo cards)
  - Declaracion Jurada I & II (summary of Yes answers per member)
  - Datos Fisicos (table per member)
  - Observaciones (or "Sin observaciones")
  - Datos del Grupo
- [ ] Each section has "Editar" link -> returns to that step
- [ ] Two-column label/value layout on desktop, single column on mobile
- [ ] "Confirmar y Generar PDF" button at bottom

### 4.2 PDF generation (`pdf_filler.py`)
- [ ] `FIELD_MAP` dict: all field coordinates marked as `# TODO: measure on PDF` with placeholder `(page, x, y, font_size)` values
- [ ] `generate_pdf(session_data: dict) -> str` function:
  - Reads `data/federada_template.pdf` via `pdfrw`
  - Creates reportlab canvas overlay for each page
  - Fills text fields at coordinates from FIELD_MAP
  - Draws `X` or checkmark characters for checkboxes
  - Merges overlay onto original via `pdfrw.PageMerge`
  - Saves to `output/federada_ingreso_<name>_<timestamp>.pdf`
  - Returns output file path
- [ ] Try/except wrapper: logs errors, raises with Spanish message
- [ ] Unit tests in `tests/test_pdf_filler.py`:
  - Filename format: contains name and timestamp
  - Output directory auto-created if missing
  - FIELD_MAP structure: all entries have (page, x, y, font_size) tuples
  - generate_pdf returns a valid file path
  - generate_pdf raises on missing template PDF

### 4.3 Generate & Download routes
- [ ] POST `/generate`:
  - Shows loading state (spinner) on button
  - Validates CSRF
  - Calls `generate_pdf(session)`
  - Sets `session["pdf_filename"]`
  - Redirects to `/complete`
- [ ] GET `/complete` (`templates/complete.html`):
  - Success message with checkmark
  - "Descargar PDF" button linking to `/download/{filename}`
  - "Volver al inicio" link
- [ ] GET `/download/{filename}`:
  - Validates filename exists in `output/`
  - Returns `FileResponse` with `Content-Disposition: attachment`
- [ ] Unit tests in `tests/test_routes_generate.py`:
  - POST /generate without session -> redirect to /
  - POST /generate with session -> 302 to /complete
  - GET /complete returns 200
  - GET /download/{valid_filename} returns 200 with attachment header
  - GET /download/{nonexistent} returns 404

**Success criteria**: Review screen shows all data correctly with modification badges. PDF generates without errors. Download works end-to-end.

---

## Phase 5: Polish & Edge Cases

### 5.1 Error handling
- [ ] Session expired -> redirect to `/` with flash message
- [ ] CSRF mismatch -> 403 with Spanish error
- [ ] PDF generation failure -> error page with "Volver a intentar" button
- [ ] CSV missing at startup -> clear startup error, app won't start
- [ ] Unexpected exception -> generic Spanish error page (no traceback)
- [ ] Unit tests in `tests/test_error_handling.py`:
  - CSRF mismatch on POST returns 403
  - Session expired returns redirect to /
  - Generic exception handler returns 500 with Spanish message, no traceback

### 5.2 UI polish
- [ ] All touch targets >= 48px
- [ ] All inputs have `font-size: 16px` minimum
- [ ] Focus states: border turns Federada Red
- [ ] Error states: border turns `#C62828`, error text below field
- [ ] Success confirmation: green checkmark on complete page
- [ ] Loading spinner on PDF generation button
- [ ] Responsive layout: single column on mobile, wider on desktop

### 5.3 Session security
- [ ] Signed cookies cannot be tampered with
- [ ] CSRF token validated on every POST
- [ ] Session data never exposed in HTML (server-side only)
- [ ] `autocomplete` attributes set appropriately on sensitive fields

### 5.4 Resumability
- [ ] If user closes browser and returns within 2 hours, redirects to `current_step`
- [ ] Handles step name in URL gracefully (redirects to correct step if out of order)

**Success criteria**: All error paths show user-friendly Spanish messages. No tracebacks exposed. Session expiry works.

---

## Phase 6: Testing & Verification

### 6.1 Unit test suite
- [ ] Run `pytest tests/` -- all unit tests pass
- [ ] Tests cover: session store, models, CSV parsing, CSRF, cookies, route handlers, navigation, error handling, pdf filler

### 6.2 Manual testing checklist
- [ ] Start server: `uvicorn main:app --reload`
- [ ] Select each of 5 users -- verify pre-fill works
- [ ] Edit pre-filled fields -- verify changes reflected on review
- [ ] Conyuge gate: "No" for Soltero user -> skips conyuge
- [ ] Conyuge gate: "Si" for Casado user -> shows conyuge form
- [ ] Conyuge gate: override default selection
- [ ] Add 1 hijo, add 6 hijos, remove hijo -- verify UI
- [ ] DDJJ I & II: Si/No toggles work, "Si" reveals detalle
- [ ] Datos Fisicos: female-specific fields show/hide based on sex
- [ ] Observaciones: leave empty, fill with text
- [ ] Review: "Modificado" badges appear for changed fields
- [ ] Review: "Editar" links navigate back correctly
- [ ] PDF generation: produces valid PDF
- [ ] Download: PDF downloads with correct filename
- [ ] Session expiry: wait 2 hours, verify redirect to `/`
- [ ] Mobile viewport: Chrome DevTools responsive mode (375px width)
- [ ] Input validation: try submitting empty required fields, invalid formats

### 6.3 Edge cases
- [ ] User with all CSV fields empty (maximum blank form)
- [ ] User navigates directly to a step URL without session
- [ ] User submits form with CSRF token from different session
- [ ] PDF output directory missing -> auto-create
- [ ] Long text in observaciones -> wraps correctly in PDF

**Success criteria**: All unit tests pass. All manual checklist items pass on both desktop and mobile viewport (375px).

---

## Implementation Order

| Phase | Description | Dependencies |
|---|---|---|
| 0 | Scaffolding | None |
| 1.0 | Test scaffolding | 0 |
| 1.1 | Session store + tests | 1.0 |
| 1.2 | Pydantic models + tests | 1.0 |
| 1.3 | Base template | 1.0 |
| 1.4 | FastAPI skeleton + tests | 1.1, 1.2 |
| 2 | User selection & session + tests | 1 |
| 3 | Form steps + route tests | 2 |
| 4 | Review & PDF + tests | 3 |
| 5 | Polish & error tests | 4 |
| 6 | Test suite run + manual verification | 5 |

---

## Test File Map

| Source Module | Test File |
|---|---|
| `session_store.py` | `tests/test_session_store.py` |
| `models.py` | `tests/test_models.py` |
| `main.py` (CSRF, cookies, CSV, health) | `tests/test_main.py` |
| `main.py` (select user routes) | `tests/test_routes_select.py` |
| `main.py` (form step routes) | `tests/test_routes_steps.py` |
| `main.py` (generate/download routes) | `tests/test_routes_generate.py` |
| `main.py` (error handling) | `tests/test_error_handling.py` |
| `pdf_filler.py` | `tests/test_pdf_filler.py` |

---

## Known TODOs / Blockers

| Item | Owner | Status |
|---|---|---|
| PDF field coordinate mapping | Developer | TODO -- marked in `pdf_filler.py` |
| Production `SECRET_KEY` | DevOps | Set in Railway dashboard before deploy |
| `users.csv` with real data | aguttero design team | Using sample data for prototype |

---

## Notes

- **Ignore `pm/` folder**: Per AGENTS.md Section 5.0, all contents of `pm/` are out of scope.
- **Unit testing via pytest**: Tests run incrementally after each source module is built. Visual/manual items are verified in Phase 6.
- **No Docker**: Deployment is via Railway with `railway.toml`.
- **Single file routes**: All routes in `main.py` per AGENTS.md Section 3.2 -- no route splitting.
