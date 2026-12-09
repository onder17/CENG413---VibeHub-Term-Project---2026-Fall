"""Shared Jinja2 template engine configuration."""

from pathlib import Path

from fastapi.templating import Jinja2Templates

from app.i18n import get_lang, translate, translate_value

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
templates.env.globals["get_lang"] = get_lang
templates.env.globals["t"] = translate
templates.env.globals["t_value"] = translate_value
