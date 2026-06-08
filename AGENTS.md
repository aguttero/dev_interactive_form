# AGENTS.md — Federada Form Experience · Design Approval Prototype

> This file is the single source of truth for any AI coding agent or developer working on this prototype. Read it fully before writing any code.

---

## 1. Project Name

**Federada Form Experience — Design Approval Prototype**
Internal codename: `federada-form-proto`

---

## 2. Business Requirements

### 2.1 Purpose
This prototype exists to obtain stakeholder approval of the end-user form completion experience before investing in the full production architecture. It must demonstrate the actual mobile UX that real users will interact with — not a wireframe or desktop simulation.

### 2.2 Target User Profile
The form experience is designed for users who may have:
- Low digital literacy or limited smartphone experience
- Basic to no formal education
- Spanish as their primary language
- An Android device running Android 8+ or an older iPhone (iOS 13+)
- A slow or intermittent mobile data connection

Design every interaction decision with this profile as the constraint, not the exception.

### 2.3 Scope of the Prototype
The prototype covers exactly two things:

1. **Form completion experience** — a guided, mobile-first wizard that collects all
   data required to fill the Federada Corporativos intake form (pages 1–5 of the PDF in: `form_template/Solicitud Ingreso-CORPORATIVA-MAYO-2026-02.pdf`)
2. **PDF generation** — on completion, the collected data is merged into a
   pre-positioned overlay on the original Federada PDF and saved as a downloadable file.

The following are explicitly OUT of scope for this prototype:
- Adobe Sign integration
- WhatsApp authentication
- CRM integration
- Email or push notifications
- User accounts or login
- Multi-language support (Spanish only)
- Any back-end job scheduling

### 2.4 Input
A single CSV file located at `data/users.csv`. Each row represents one Titular and includes both the contact data used to route the user (name, whatsapp) and the Titular's known personal data that will be pre-populated in the form.

#### CSV columns

```
name,whatsapp,apellido_nombres,sexo,fecha_nac,nacionalidad,estado_civil,
tipo_doc,nro_doc,cuil_cuit,domicilio,localidad,provincia,codigo_postal,
celular,email,puesto_cargo,actividad_economica,es_productor_agropecuario,
nombre_banco,cbu
```

#### Sample data

```csv
name,whatsapp,apellido_nombres,sexo,fecha_nac,nacionalidad,estado_civil,tipo_doc,nro_doc,cuil_cuit,domicilio,localidad,provincia,codigo_postal,celular,email,puesto_cargo,actividad_economica,es_productor_agropecuario,nombre_banco,cbu
María González,+541134567890,González María Elena,F,1985-03-12,Argentina,Casada,DNI,28456123,27284561230,Rivadavia 1540 3B,Rosario,Santa Fe,2000,+541134567890,maria.gonzalez@email.com,Administrativa,Servicios,No,Banco Nación,0110049900034900012345
Carlos Rodríguez,+541198765432,Rodríguez Carlos Alberto,M,1978-07-24,Argentina,Soltero,DNI,22341876,20223418760,Córdoba 890,Rosario,Santa Fe,2000,+541198765432,c.rodriguez@email.com,Contador,Contabilidad,No,,
Ana Martínez,+541167891234,Martínez Ana Laura,F,1990-11-05,Argentina,Soltera,DNI,33567890,27335678900,Pellegrini 2300,Rosario,Santa Fe,2000,+541167891234,ana.martinez@email.com,Enfermera,Salud,No,BBVA,0170048400000000056789
Roberto López,+541145678901,López Roberto Héctor,M,1965-02-18,Argentina,Casado,DNI,16789012,20167890120,San Martín 450,Rosario,Santa Fe,2000,+541145678901,r.lopez@email.com,Operario,Industria,Sí,Santander,0720061788000012345678
Lucía Fernández,+541156789012,Fernández Lucía Beatriz,F,1993-08-30,Argentina,Soltera,DNI,36123456,27361234560,Mitre 780 1A,Rosario,Santa Fe,2000,+541156789012,lucia.fernandez@email.com,Docente,Educación,No,,
```

#### CSV rules

- All Titular fields that are present in the CSV are pre-populated into the form
  when the user starts their session.
- Any CSV field that is empty (`""`) is left blank in the form — the user must
  fill it in manually.
- The `name` column is the display name used in the user selection screen.
  `apellido_nombres` is the formal name written to the PDF.
- `fecha_nac` must be in `YYYY-MM-DD` format. The app converts it to `DD/MM/YYYY`
  for display and PDF output.
- `sexo` values: `M` (Masculino) or `F` (Femenino).
- `es_productor_agropecuario` values: `Sí` or `No`.
- `cbu` and `nombre_banco` may be empty — they are optional fields in the form.

On app start, the app reads this file and presents a user selection screen.
No upload UI is required — the file is static and pre-loaded on the server.

### 2.5 Output
A completed PDF file that:
- Uses the original Federada PDF (`data/federada_template.pdf`) as the base layer
- Overlays all user-provided data in the correct field positions
- Is named `federada_ingreso_<name>_<timestamp>.pdf`
- Can be downloaded directly from the browser at the end of the wizard
- Is also saved to `output/` on the server for review

### 2.6 Form Sections to Implement
All sections must be implemented. Do not skip any section even if it is complex.

| Section | Fields |
|---|---|
| Titular *(pre-filled from CSV)* | Apellido y nombres, sexo, fecha nac., edad, nacionalidad, estado civil, tipo doc., nro. doc., CUIL/CUIT, domicilio, localidad, provincia, código postal, celular, e-mail, nombre banco/tarjeta, CBU, puesto/cargo, actividad económica, es productor agropecuario |
| Cónyuge / Concubino *(conditional — see §5.3)* | Apellido y nombres, domicilio, localidad, C. postal, CUIL/CUIT, celular, e-mail, sexo, fecha nac., edad, nacionalidad, estado civil, tipo doc., nro. doc., actividad económica, es productor agropecuario |
| Hijos (1 to 6) | Apellido y nombres, sexo, edad, fecha nac., nacionalidad, estado civil, tipo doc., nro. doc., CUIL/CUIT, celular, e-mail, domicilio, localidad, C. postal |
| Declaración Jurada — Sección 1 (items 1–5) | Yes/No per member for: alteraciones visuales (5 sub-items), enfermedades (8 sub-items), cirugías/biopsia, internaciones programadas, internaciones pasadas |
| Declaración Jurada — Sección 2 (items 6–10) | Yes/No per member for: enfermedades crónicas (5 sub-items), tratamientos terapéuticos (6 sub-items), CUD, alteración mordida, medicación |
| Datos físicos | Peso, altura, ciclo menstrual, FUM, irregularidad, motivo ausencia FUM — per member |
| Observaciones | Free text field |
| Datos del Grupo | Plan, Nro. Grupo Aspirante, Nro. Grupo Asociado, Prepaga/Obra Social, Agencia/Oficina/Delegación, Nombre asesor, Nro. asesor, Fecha confección, Vigencia solicitada |

### 2.7 Success Criteria for Stakeholder Approval
The prototype is approved when stakeholders confirm:
- [ ] The wizard is easy to use on a real Android phone
- [ ] Titular data from the CSV is correctly pre-populated when the user opens the form
- [ ] Pre-filled fields are visually distinct and editable
- [ ] All required form fields are present and correctly labeled
- [ ] The Cónyuge step is skipped cleanly when the Titular is single or opts out
- [ ] The generated PDF accurately reflects the entered data including any corrections
- [ ] The step flow feels natural for the target user profile
- [ ] Field validation gives clear, plain-language error messages in Spanish
- [ ] The experience completes end-to-end without errors on mobile

---

## 3. Technical Details

### 3.1 Stack
| Layer | Technology | Version |
|---|---|---|
| Language | Python | 3.13 |
| Web framework | FastAPI | latest stable |
| ASGI server | Uvicorn | latest stable |
| Templating | Jinja2 (via FastAPI) | latest stable |
| PDF generation | reportlab + pdfrw | latest stable |
| Data validation | Pydantic v2 | latest stable |
| Session state | Server-side dict keyed by session cookie | — |
| Hosting | Railway | — |
| Database | None (prototype uses in-memory session dict) | — |

### 3.2 Project Structure

```
federada-form-proto/
├── main.py                  # FastAPI app, all routes
├── pdf_filler.py            # PDF overlay logic (reportlab + pdfrw)
├── models.py                # Pydantic models for all form sections
├── session_store.py         # In-memory session dict, thread-safe
├── requirements.txt
├── railway.toml             # Railway deployment config
├── data/
│   ├── users.csv            # 5 test users (committed to repo)
│   └── federada_template.pdf  # Original PDF (committed to repo)
├── output/                  # Generated PDFs saved here (gitignored)
├── static/
│   └── logo.png             # Federada logo for wizard header
└── templates/
    ├── base.html            # Base layout with Tailwind CDN
    ├── select_user.html     # User selection screen
    ├── step_titular.html
    ├── step_conyuge.html
    ├── step_hijos.html
    ├── step_ddjj_1.html
    ├── step_ddjj_2.html
    ├── step_datos_fisicos.html
    ├── step_observaciones.html
    ├── step_grupo.html
    ├── step_review.html
    └── complete.html        # Download screen
```

### 3.3 Routing

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | User selection screen — reads users.csv, renders list |
| POST | `/start` | Creates session for selected user, redirects to first step |
| GET | `/step/{step_name}` | Renders the form step |
| POST | `/step/{step_name}` | Validates and saves step data, redirects to next step |
| GET | `/review` | Shows all collected data for confirmation |
| POST | `/generate` | Triggers PDF generation, redirects to complete |
| GET | `/download/{filename}` | Serves the generated PDF file |
| GET | `/health` | Returns 200 OK — required by Railway |

### 3.4 Session Management
- Use a signed cookie (`itsdangerous.URLSafeTimedSerializer`) to store a session ID.
- Session data lives in a module-level `dict` in `session_store.py`.
- Session expires after 2 hours of inactivity.
- On POST to each step, merge incoming data into the session dict under the step key.
- This approach is intentionally simple — no Redis, no database for the prototype.

### 3.5 PDF Generation Strategy
- The original Federada PDF is used as the base layer (do not recreate it).
- Use `pdfrw` to read the original PDF pages.
- Use `reportlab` to create a transparent overlay canvas with text positioned at
  exact coordinates matching each form field position on the PDF.
- Merge the overlay onto the original using `pdfrw.PageMerge`.
- Field coordinate map must be defined in `pdf_filler.py` as a Python dict —
  one entry per field, with `(page, x, y, font_size)` values.
- For checkboxes (yes/no fields), overlay an `X` character at the correct position.
- Font: use Helvetica (built into reportlab, no external font files needed).
- Output: save to `output/` and return the filename to the download route.

### 3.6 Deployment — Railway
```toml
# railway.toml
[build]
builder = "NIXPACKS"

[deploy]
startCommand = "uvicorn main:app --host 0.0.0.0 --port $PORT"
healthcheckPath = "/health"
healthcheckTimeout = 30
restartPolicyType = "ON_FAILURE"
```

Environment variables required in Railway dashboard:
```
SECRET_KEY=<random 32-char string>
```

### 3.7 Dependencies (`requirements.txt`)
```
fastapi
uvicorn[standard]
jinja2
python-multipart
itsdangerous
pydantic[email]
reportlab
pdfrw
```

---

## 4. Color Scheme

Use the Federada brand palette exclusively. Do not introduce colors outside this palette.

### 4.1 Primary Palette

| Name | Hex | Usage |
|---|---|---|
| Federada Red | `#E63027` | Primary CTA buttons, progress bar active, links |
| Federada Dark Red | `#B0211A` | Button hover/pressed state |
| Federada White | `#FFFFFF` | Page backgrounds, card backgrounds |
| Federada Off-White | `#F5F5F5` | Input field backgrounds, alternate row fills |
| Federada Dark | `#1A1A1A` | Body text, labels |
| Federada Gray | `#6B6B6B` | Secondary text, helper text, placeholders |
| Federada Light Gray | `#D9D9D9` | Borders, dividers, disabled state |

### 4.2 Semantic Colors (alerts, validation)

| State | Hex | Usage |
|---|---|---|
| Success | `#2E7D32` | Completion confirmation, validated field |
| Error | `#C62828` | Validation error messages |
| Warning | `#F57C00` | Optional field nudges |
| Info | `#1565C0` | Helper tooltips |

### 4.3 Application Rules

- Background: always `#FFFFFF` or `#F5F5F5` — never colored backgrounds on the page body.
- Primary action button: `#E63027` fill, `#FFFFFF` text, `border-radius: 12px`.
- Secondary/back button: `#FFFFFF` fill, `#E63027` border and text.
- Progress bar: filled segments in `#E63027`, unfilled in `#D9D9D9`.
- Step headers: `#1A1A1A` text, `#E63027` left border accent (`border-left: 4px solid #E63027`).
- Input fields: `#F5F5F5` background, `#D9D9D9` border, `#1A1A1A` text, `border-radius: 8px`.
  On focus: border changes to `#E63027`.
- Error state on input: border `#C62828`, error message in `#C62828` below the field.
- Yes/No toggle buttons: selected state uses `#E63027` background with white text;
  unselected uses `#F5F5F5` background with `#1A1A1A` text.
- Logo must appear in the header of every screen.

---

## 5. Strategy

### 5.0 General
1. Write a plan with success criteria for each phase to be checked off. Include project scaffolding, including .gitignore, and rigorous unit testing.
2. Save the plan as PLAN.md in `docs/` folder.
3. Execute the plan ensuring all critiera are met
4. Carry out extensive integration testing with Playwright or similar, fixing defects
5. Only complete when the MVP is finished and tested, with the uvicorn server running and ready for the user
6. Ignore all contents in folder `pm/` and its subfolders

### 5.1 Wizard Flow Design
The form is broken into 8 linear steps plus a review screen. The user cannot skip steps.
Each step fits on a single mobile screen with minimal scrolling.

```
[Select User] → [1. Titular (pre-filled)] → [2. ¿Incluir cónyuge?]
   ├─ Sí → [3. Cónyuge] → [4. Hijos]
   └─ No  ──────────────→ [4. Hijos]
→ [5. Declaración Jurada I] → [6. Declaración Jurada II]
→ [7. Datos Físicos] → [8. Observaciones] → [9. Datos del Grupo]
→ [Review] → [Generate PDF] → [Download]
```

Navigation rules:
- "Siguiente" (Next) validates the current step before proceeding.
- "Atrás" (Back) goes to the previous step without re-validating.
- A progress bar at the top shows current step / total steps (denominator adjusts automatically depending on whether Cónyuge step is included).
- Step name is displayed below the progress bar in plain Spanish.
- The Cónyuge gate step (step 2) does not count as a data step — it is a routing decision only and is not shown on the review screen as its own section.

### 5.2 Titular Pre-Fill Strategy

When the user starts a session, all Titular fields present in the CSV are loaded into the session under the `titular` key and rendered as the default values on the Titular step form.

**Visual treatment of pre-filled fields:**
- Pre-filled inputs use a light tinted background (`#FFF8E1`, a warm off-white)
  with a small "✏ Podés editar este dato" helper text in `#6B6B6B` shown once
  at the top of the step — not repeated on each field.
- Pre-filled fields are fully editable. The user can tap any field and change it.
- Fields that were empty in the CSV (not pre-filled) render with the standard
  `#F5F5F5` background and no special treatment.
- On the review screen, any field whose value differs from the original CSV value
  is marked with a small "Modificado" badge in `#F57C00` next to the value,
  so stakeholders can see at a glance which data the user corrected.

**Implementation:**
- In the GET handler for `/step/titular`, read `session["titular"]` and pass it
  as `prefill` to the template context. Jinja2 renders `value="{{ prefill.campo }}"` on each input.
- Track the original CSV values separately in `session["titular_original"]`.
  Never overwrite `titular_original` — it is set once on session creation and read-only.
- On POST, save the submitted values to `session["titular"]` as usual.
  The diff between `session["titular"]` and `session["titular_original"]` is
  computed in the review route and passed to the template as `titular_changes`.

### 5.3 Cónyuge / Concubino — Optional Inclusion Gate

The Cónyuge step is conditional. Before showing the Cónyuge data form, the app
shows a dedicated gate screen (step 2) that asks a single question:

> **"¿Vas a incluir a tu cónyuge o concubino/a en la cobertura?"**
> [Sí, incluirlo/a] [No, continuar sin cónyuge]

Rules:
- If the Titular's `estado_civil` from the CSV is `Soltero/a`, `Divorciado/a`,
  or `Viudo/a`, pre-select "No" on the gate screen but still show it — the user
  may be in a de-facto relationship and want to include a concubino/a.
- If `estado_civil` is `Casado/a` or `Unión convivencial`, pre-select "Sí"
  but still allow the user to change it.
- If the user selects "No": skip the Cónyuge data step entirely, set
  `session["conyuge"] = None`, and proceed to Hijos.
- If the user selects "Sí": proceed to the full Cónyuge data step.
- The gate answer is saved to `session["incluir_conyuge"]` as `True` or `False`.
- On the review screen, if `incluir_conyuge` is `False`, the Cónyuge section
  shows "No incluido en la cobertura" in gray — no edit link.
- On the PDF, if `incluir_conyuge` is `False`, the Cónyuge section is left blank.
- The Declaración Jurada and Datos Físicos sections must exclude the Cónyuge
  member column when `incluir_conyuge` is `False`.

### 5.4 Mobile-First UX Principles

**Touch targets**: All buttons and interactive elements must be at minimum 48×48px.
Prefer full-width buttons for primary actions.

**Input sizing**: All `<input>` and `<select>` elements must have `font-size: 16px` minimum
to prevent iOS auto-zoom on focus. Set `height: 52px` for text inputs.

**Keyboard type**: Use the correct `inputmode` attribute on all inputs:
- Phone numbers: `inputmode="tel"`
- Numbers (age, postal code): `inputmode="numeric"`
- Email: `inputmode="email"`, `type="email"`
- CUIL/CUIT: `inputmode="numeric"`

**Yes/No questions**: Never use checkboxes for yes/no. Use two large tap-target buttons
side by side labeled "Sí" and "No" with clear selected state.

**Optional fields**: Clearly mark optional fields with `(Opcional)` in gray below the label.
Do not mark required fields with asterisks — assume everything is required unless labeled optional.

**Error messages**: Show inline below the offending field in plain Spanish.
Never use technical language. Examples:
- ❌ "Invalid format" → ✅ "Ingresá solo números, sin guiones ni espacios"
- ❌ "Field is required" → ✅ "Este campo es obligatorio"

**Loading states**: The "Generar PDF" button must show a spinner and disabled state while
the PDF is being generated. Never leave the user on a blank screen.

**Resumability**: If the user returns to the URL after closing the browser within the
2-hour session window, they should land back on the last completed step.

### 5.5 Declaración Jurada UX
The yes/no health grid is the most complex section. Implement it as follows:
- Show one category at a time (e.g., "Alteraciones visuales"), not the full grid.
- For each sub-item, show one row per member (Titular, Cónyuge, Hijo 1... etc.)
  with two tap buttons: "Sí" / "No".
- Members not added in previous steps are not shown in this section.
- Sub-items answered "Sí" should prompt a free-text "Detalle" field below.

### 5.6 Hijos — Dynamic Addition
- Start with zero hijos.
- Show an "Agregar hijo" button that reveals one hijo form at a time.
- Each hijo can be removed with a "Eliminar" button (red, small).
- Maximum 6 hijos.
- Do not pre-render all 6 hijo forms — render only the ones added.

### 5.7 Review Screen
- Show all entered data grouped by section.
- Each section has an "Editar" link that returns the user to that step.
- Use a clean two-column layout (label / value) for desktop review,
  single column on mobile.
- Prominent "Confirmar y Generar PDF" button at the bottom.

### 5.8 PDF Coordinate Mapping
Before writing `pdf_filler.py`, open the Federada template PDF in a viewer and
measure the (x, y) coordinates of every field using reportlab's coordinate system
(origin at bottom-left, units in points: 1 inch = 72 points).
Document every field coordinate in the `FIELD_MAP` dict with a comment indicating
what the field is. This map is the most fragile part of the system — it must be
correct before the prototype is shown to stakeholders.

---

## 6. Coding Standards

### 6.1 General

- Use latest versions of libraries and idiomatic approaches as of today
- Keep it simple - NEVER over-engineer, ALWAYS simplify, NO unnecessary defensive programming. No extra features - focus on simplicity.
- Be concise. Keep README minimal. IMPORTANT: no emojis ever
- Write code so a junior developer can understand it and easily debug it. Self explanatory code preferred
- Python 3.13. Use type hints on all function signatures.
- All user-facing strings must be in Spanish.
- No hardcoded secrets. Use environment variables loaded via `os.environ.get()`.
- All routes must handle exceptions and return a user-friendly error page —
  never expose a Python traceback to the browser.
- Use `async def` for all FastAPI route handlers.

### 6.2 Python Style

- Follow PEP 8. Max line length: 100 characters.
- Use f-strings for string interpolation. No `%` formatting or `.format()`.
- Use Pydantic models for all form data — never raw dicts in route handlers.
- Name Pydantic models in PascalCase with a `Form` suffix: `TitularForm`, `ConyugeForm`.
- Add a `TitularOriginalForm` model (same fields as `TitularForm`) to hold the
  immutable CSV snapshot stored in `session["titular_original"]`.
- Add a `ConyugeGateForm` model with a single boolean field `incluir_conyuge`.
- One Pydantic model per form step. Define all models in `models.py`.
- Validate dates using `datetime.date` — never store dates as plain strings.
- Mark optional fields with `Optional[str] = None` — never use bare `None` defaults
  without a type annotation.

### 6.3 HTML / Templates

- Use Tailwind CSS via CDN — no build step, no `node_modules`.
- All templates extend `base.html` using Jinja2 `{% extends %}`.
- Every form `<input>` must have a matching `<label>` with `for` attribute.
- Do not inline JavaScript in templates. Put all JS in a `<script>` block at the
  end of the template body, not in `base.html`.
- Use `<form method="POST">` for all step submissions — no JavaScript form submission.
- Include a CSRF token on every POST form using itsdangerous.
  Validate it in every POST route handler.
- Set `autocomplete` attributes on inputs to help mobile browsers:
  - Name: `autocomplete="name"`
  - Email: `autocomplete="email"`
  - Phone: `autocomplete="tel"`

### 6.4 PDF Generation

- All coordinate constants live in a single `FIELD_MAP` dict in `pdf_filler.py`.
  No magic numbers scattered through the code.
- Font size for filled text: 8pt as default. Use 7pt where fields are narrow.
- Checkbox overlays use the character `✓` in `#E63027` (Federada Red) at 10pt.
- Test PDF output after every coordinate change — visual verification is mandatory.
- The `generate_pdf(session_data: dict) -> str` function is the single public
  interface of `pdf_filler.py`. It returns the output file path.

### 6.5 Error Handling

- Wrap the PDF generation call in a try/except. On failure, log the error and
  render an error page with a plain Spanish message and a "Volver a intentar" button.
- If `users.csv` is missing or malformed on startup, raise a startup exception
  with a clear message — do not silently serve an empty user list.
- Session not found (expired or invalid cookie): redirect to `/` with a
  flash message: *"Tu sesión expiró. Por favor, volvé a ingresar."*

### 6.6 Version Control

- Commit the template PDF and users.csv to the repository.
- Add `output/` to `.gitignore`.
- Use conventional commits: `feat:`, `fix:`, `chore:`, `docs:`.
- Each logical unit of work is one commit — do not commit half-implemented features.

### 6.7 What NOT to Build in this Prototype

Do not implement any of the following. If you find yourself starting to build
these, stop and check back against requirements:

- User authentication or passwords
- A database (SQLite, Postgres, Redis — none)
- Adobe Sign calls
- WhatsApp messaging
- Email sending
- Multi-language / i18n
- Admin dashboards
- Automated tests (manual testing is sufficient for prototype approval)
- Docker or containerization

---

*Last updated: June 2026 — Design Approval Prototype phase (rev 2: pre-fill + cónyuge gate)*
*Owner: aguttero design team*
*Status: approved for development*
