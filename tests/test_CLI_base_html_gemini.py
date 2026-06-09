# Run in command line:
# python -c '
from jinja2 import Environment, FileSystemLoader

try:
    env = Environment(loader=FileSystemLoader("templates"))
    html = env.get_template("base.html").render(
        title="Titular",
        current_step_index=1,
        total_steps=7,
        flash_message="Datos pre-cargados",
        flash_type="info",
    )

    # Run the assertions
    assert '<meta name="viewport"' in html, "Missing viewport meta tag"
    assert "Paso 1 de 7" in html, "Missing step indicator text"
    assert "Logo-Federada-Cobertura-Medica" in html, "Missing logo text/image asset"
    assert "{% block content %}" not in html, "Jinja blocks were not compiled properly"

    print("✅ Success! The template rendered perfectly and passed all asset checks.")

except AssertionError as e:
    print(f"❌ Test Failed: {e}")
except Exception as e:
    print(f"💥 Error rendering template: {e}")
# '
