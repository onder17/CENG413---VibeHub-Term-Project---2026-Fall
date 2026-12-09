"""Shared Jinja2 template engine configuration."""

from hashlib import sha256
from pathlib import Path

from fastapi.templating import Jinja2Templates

from app.i18n import get_lang, translate, translate_value

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
STATIC_DIR = Path(__file__).resolve().parent / "static"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
templates.env.globals["get_lang"] = get_lang
templates.env.globals["t"] = translate
templates.env.globals["t_value"] = translate_value


def static_version(asset_path: str) -> str:
    """Return a cache-busting fingerprint for a file served from /static."""
    asset = (STATIC_DIR / asset_path).resolve()
    try:
        asset.relative_to(STATIC_DIR)
        stat = asset.stat()
    except (OSError, ValueError):
        return "missing"

    # Hash ordinary assets; use metadata for the large intro video to avoid
    # reading its full contents every time a page is rendered.
    if stat.st_size <= 2 * 1024 * 1024:
        return sha256(asset.read_bytes()).hexdigest()[:16]
    return f"{stat.st_mtime_ns:x}-{stat.st_size:x}"


templates.env.globals["static_version"] = static_version
