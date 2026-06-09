# Code to verify template in a .py file:

import uvicorn
from fastapi import FastAPI
from fastapi.templating import Jinja2Templates

app = FastAPI()
templates = Jinja2Templates(directory="templates")


@app.get("/verify")
def verify():
    return templates.TemplateResponse(
        "base.html",
        {
            "request": {},
            "title": "Titular",
            "current_step_index": 1,
            "total_steps": 7,
            "flash_message": "Mensaje de prueba",
            "flash_type": "info",
        },
    )


uvicorn.run(app, port=8001)
