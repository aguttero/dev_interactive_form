# TEST IN CLI
## CODE IN zsh
$ source .venv/bin/activate && python << 'PYEOF'
from jinja2 import Environment, FileSystemLoader

env = Environment(loader=FileSystemLoader("templates"))
html = env.get_template("base.html").render(
    title="Titular",
    current_step_index=2,
    total_steps=7,
    flash_message="Datos pre-cargados",
    flash_type="info",
)

checks = [
    ("viewport", 'name="viewport"' in html),
    ("logo", "Logo-Federada-Cobertura-Medica" in html),
    ("step counter", "Paso 2 de 7" in html),
    ("title tag", "Titular" in html),
    ("flash", "Datos pre-cargados" in html),
    ("tailwind CDN", "cdn.tailwindcss.com" in html),
    ("no raw jinja block", "{% block" not in html),
    ("lang=es", 'lang="es"' in html),
    ("fed-red", "bg-fed-red" in html),
    ("fed-lightgray", "bg-fed-lightgray" in html),
    ("16px font", "font-size: 16px" in html),
    ("html structure", "<!doctype html>" in html.lower()),
]

all_pass = all(result for _, result in checks)
for label, result in checks:
    print(f"  [{'PASS' if result else 'FAIL'}] {label}")

print(f"\n{'All' if all_pass else 'Some'} checks {'passed' if all_pass else 'failed'}.")
PYEOF

## Expected output:
[PASS] viewport
  [PASS] logo
  [PASS] step counter
  [PASS] title tag
  [PASS] flash
  [PASS] tailwind CDN
  [PASS] no raw jinja block
  [PASS] lang=es
  [PASS] fed-red
  [PASS] fed-lightgray
