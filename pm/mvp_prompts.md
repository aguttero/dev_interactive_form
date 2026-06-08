# MVP DESIGN
# Initial MVP Design prompt to Claude:
## My Question:
I need to build an MVP for an app to help users complete an insurance application form by creating a friendly mobile-first experience. The experience needs to be easy enough for elder people, people with no eucation or low education level, and people that is not tech savvy.  Need to gather the data, complete the form and send out for signature in Adobe Sign using Whatsapp as authentication method. The app receives as input the whatsapp number and name of each user that needs to comple the form. The Whataspp interaction is handled by the CRM app, is not a concern for this app. The flow would be: 1. CRM app sends list of users and their whatsapp numbers to form experience app, batch  at 3am. 2. CRM app sends whatsapp notification to each user with the URL to the form experience app. (9am). The URL is the same for all users.  Each users clicks the URL received and starts the form completion experience. Once the user finishes the completion, the experience app fills the actual pdf form, sends out for signature to Adobe Sign using whatsapp as authentication method. The experience app logs the status for each user in an internal DB (pending, in process, completed, handed to Adobe Sign for signature, signature completed). The form send out volume ranges form (300 to  5000 form experiences per day. The experiences can be throttled during business hours. I need to build an MVP in pyhon and SQLite or Postgres and host it in vercel or railway or github or similar. The MVP will not have integration with the CRM, we will simulate the integration by reading a csv file from a folder. The MVP will have an active integration with our Adobe Sign Enterprise account. Attached is the form to complete. What is the recommended architecture and tools to build the mvp?

# Claude initial answer
# Recommended MVP Architecture

Let me analyze the form and design a solid architecture for this.

## Form Analysis

The PDF has 3 main sections:
- **Personal data** (Titular + up to 6 hijos + cónyuge): ~15 fields per person
- **Health declaration** (Declaración Jurada): 10 categories × 8 members = ~80 checkboxes
- **General conditions**: signature pages

---

## Recommended Stack

**Backend:** Python + FastAPI
**Database:** PostgreSQL (Railway) — SQLite for local dev
**Frontend:** Single HTML file with vanilla JS + Tailwind CDN (no build step, works on any Android/iOS browser)
**PDF generation:** `pypdf` + `reportlab` or `pdfrw` to fill the existing PDF
**Adobe Sign:** REST API v6
**Hosting:** Railway (best fit — supports Python, Postgres, persistent storage, cron jobs)
**CSV simulation:** Drop file into `/data/` folder, read at 3am via APScheduler

---

## Architecture Diagram---

## Detailed Stack Decisions

### Why Railway over Vercel/GitHub Pages
Vercel is serverless — no cron jobs, no long-running processes, no SQLite. Railway gives you a persistent VM, PostgreSQL as an add-on, and a built-in cron scheduler. For 300–5000 daily forms it's very comfortable.

### Key Libraries

| Purpose | Library | Why |
|---|---|---|
| Web framework | `fastapi` + `uvicorn` | Async, fast, great for REST + webhooks |
| Scheduler | `apscheduler` | Runs inside the same process, no separate worker needed for MVP |
| PDF fill | `pdfrw` + `reportlab` | `pdfrw` overlays data onto existing PDF, `reportlab` draws text precisely |
| ORM | `sqlmodel` | FastAPI-native, SQLAlchemy under the hood, works with SQLite and Postgres |
| Auth (session) | `itsdangerous` signed tokens | Stateless, no login — URL = token, verified per request |
| Adobe Sign | `httpx` (async HTTP client) | Direct REST calls to Adobe Sign v6 |

---

## Database Schema (simplified)

```sql
-- users loaded from CSV
users (id, name, whatsapp, token, status, created_at, completed_at)
-- statuses: pending | notified | in_progress | pdf_generated | sent_to_sign | signed | error

-- form data per session
form_responses (id, user_id, section, field_key, field_value, updated_at)

-- audit log
events (id, user_id, event_type, payload_json, ts)
```

---

## User Flow (concrete)

1. User receives WhatsApp URL: `https://yourapp.railway.app/form?t=<signed_token>`
2. Backend verifies token → marks `in_progress` → loads any saved progress
3. Multi-step wizard (5–6 steps, large touch targets, Spanish, progress bar):
   - Step 1: Titular personal data
   - Step 2: Cónyuge / concubino
   - Step 3: Hijos (dynamic, add up to 6)
   - Step 4: Declaración jurada (yes/no grid, simplified)
   - Step 5: Review & confirm
4. On submit: PDF generated server-side → uploaded to Adobe Sign → agreement created with WhatsApp OTP → status → `sent_to_sign`
5. Adobe Sign webhook hits `/webhook/adobe` → status → `signed`

---

## Accessibility for low-literacy users

- One question per screen, not a big form
- Large buttons (min 48px touch target)
- Icons alongside labels (✓/✗ for yes/no)
- Spanish only, plain language
- No required typing where possible — use big tap options
- Auto-save on every step (resume if they close the browser)
- Progress bar with step names, not numbers

---

## MVP folder structure

```
app/
  main.py          # FastAPI app, routes
  scheduler.py     # APScheduler jobs
  models.py        # SQLModel tables
  pdf_filler.py    # PDF generation
  adobe_sign.py    # Adobe Sign API client
  auth.py          # Token sign/verify
  static/
    form.html      # Single-page wizard (Tailwind CDN)
data/
  users.csv        # Simulated CRM input
  template.pdf     # The Federada form
railway.toml       # Build + start config
requirements.txt
```

---

## Next steps to start

1. `pip install fastapi uvicorn sqlmodel apscheduler pdfrw reportlab httpx itsdangerous`
2. Map all PDF form fields (use `pdftk dump_data_fields template.pdf` or inspect with `pdfrw`)
3. Get Adobe Sign API credentials and test the agreements endpoint
4. Build the wizard HTML first — that's the highest-risk UX piece for your audience
___
# PROMPT form experience design Prototype:
## My Question:
I need to start by a design approval of the form completion experience. The MVP needs to handle the form completion experience and pdf generation. Begins with a 5 user list in csv (name, whatsapp number) and produces the PDF that will go out for signature (saved  file in hosting platform or download to my local device at the end of the experience) What is the minimum toolset to host this prototype?

## Claude answer:
For a design approval prototype focused purely on the form UX + PDF output, you can strip everything down dramatically.

## Minimum toolset

**Just two things:**

**[Streamlit](https://streamlit.io) + [streamlit community cloud](https://streamlit.io/cloud)** (free tier)

- Pure Python, zero frontend code
- Built-in file upload (for your CSV)
- Multi-step forms with `st.session_state`
- PDF generation with `reportlab`
- Download button built-in — no hosting complexity
- Deploy in 2 minutes from a GitHub repo, free

**OR if you want the real mobile wizard feel for stakeholder approval:**

**Railway (free trial) + FastAPI + single HTML file**

- Actual mobile experience they can open on their phone
- Closer to what the real MVP will look like
- ~1 hour more setup than Streamlit

---

## My recommendation for design approval

Go **Streamlit** first. Here's why:

- Stakeholders can open it on desktop, test the flow, approve the field list and PDF output
- You can build it in a single `app.py` file, ~200 lines
- The CSV upload + download PDF loop is literally 3 lines of Streamlit code
- Once fields and PDF layout are approved, you port the logic to FastAPI — nothing is wasted

The only thing Streamlit *won't* show them is the mobile wizard feel. If that's critical for approval, go Railway.

---

Want me to build the Streamlit prototype now? It would:

1. Upload the 5-user CSV
2. Select a user from the list
3. Walk through the form sections (Titular → Cónyuge → Hijos → Declaración Jurada)
4. Generate a filled version of the Federada PDF
5. Download button for the completed PDF

# PROMPT UX design approval prototype
## see file AGENTS_v00.md
## Claude notes:
The file covers all six sections. A few things worth noting:

**On color scheme** — I extracted the Federada palette from the PDF (their red is `#E63027`, confirmed from the logo and header treatment). The rules section specifies exactly where each color goes so any agent or developer produces a consistent UI without guessing.

**On the "What NOT to Build" section** — this is intentionally explicit. The biggest risk with agents is scope creep into Adobe Sign, databases, or auth. Listing the forbidden items prevents that.

**On PDF coordinates** — the coding standards call out that the `FIELD_MAP` dict must be built from actual measurements against the template PDF before the prototype is shown. That's the step most likely to be skipped and the one that will make or break the demo.

When you hand this to Claude Code or another agent, the recommended starting sequence is: `models.py` → `session_store.py` → `base.html` + one step template → `main.py` routes → remaining templates → `pdf_filler.py` last. The PDF coordinate work is best done interactively with you reviewing each field visually.

## iteration question - prefilled data - optional spouse
there is an update in the process.  The data corresponding to the main insurance user (Titular) will be added to the input CSV file. This data should be prepopulated in the form-filling experience so that the user can validate that the data is correct and moodify if any pre-filled data is outdated. Another remark: for the spouse section (conyuge/concubino) consider the option that the 'Titular' may be single or may not want to include the conyuge in the insurance coverage so this should be considered in the experience. Change the agents.md doc accordingly.

## Claude answer:
### updated file: see agents_v01.md
Now I'll make all the targeted changes:Good — section 2.6 is already updated. Now update section 2.7 success criteria, the wizard flow in 5.1, add the pre-fill strategy as a new 5.2, renumber, and replace the old cónyuge section with full optionality logic.Here's a summary of every change made and why:

**Section 2.4 — Input CSV** was fully rewritten. The CSV schema now includes all 21 Titular fields alongside name and whatsapp. A realistic sample dataset is included for the 5 test users with varied marital statuses (some married, some single) to exercise all branches of the cónyuge gate during testing. Rules cover empty fields, date format, and the `Sí/No` encoding for `es_productor_agropecuario`.

**Section 2.6 — Form sections table** now marks Titular as *(pre-filled from CSV)* and Cónyuge as *(conditional — see §5.3)* so an agent reading the table immediately knows both are special cases.

**Section 2.7 — Success criteria** gained two new items: one for verifying pre-fill works correctly, and one for the cónyuge skip flow.

**Section 5.1 — Wizard flow** now shows a branching diagram. The denominator of the progress bar adjusts dynamically, which is a small but important detail for the UX.

**Section 5.2 (new) — Titular Pre-Fill Strategy** specifies the visual treatment (warm tint on pre-filled fields), the `titular_original` immutable snapshot pattern, and the "Modificado" badge on the review screen — so stakeholders can see at a glance what data users corrected.

**Section 5.3 (new) — Cónyuge Gate** defines the full decision logic: the gate screen question, the pre-selection rules based on `estado_civil`, what happens downstream (DDJJ, Datos Físicos, PDF) when cónyuge is excluded, and the `session["incluir_conyuge"]` boolean that drives all of it.

**Sections 5.4–5.8** are the renumbered originals, unchanged in content.
