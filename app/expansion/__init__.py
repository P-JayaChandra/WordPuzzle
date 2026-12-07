"""Final expansion API blueprint."""
from flask import Blueprint

expansion_bp = Blueprint("expansion", __name__, url_prefix="/api/v2")

from app.expansion import routes  # noqa: E402,F401
