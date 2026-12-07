"""Secure HTTP error handlers for WordVerse."""

from __future__ import annotations

from flask import Flask, jsonify, render_template, request


def _wants_json() -> bool:
    return request.path.startswith("/api/") or request.accept_mimetypes.best == "application/json"


def register_error_handlers(app: Flask) -> None:
    """Register clean error pages and JSON error responses without leaking tracebacks."""

    @app.errorhandler(400)
    def bad_request(error):
        if _wants_json():
            return jsonify({"ok": False, "error": "Bad request."}), 400
        return render_template("errors/error.html", code=400, title="Bad Request", message="The request could not be understood."), 400

    @app.errorhandler(403)
    def forbidden(error):
        if _wants_json():
            return jsonify({"ok": False, "error": "Access denied."}), 403
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        if _wants_json():
            return jsonify({"ok": False, "error": "Resource not found."}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(429)
    def too_many_requests(error):
        if _wants_json():
            return jsonify({"ok": False, "error": "Too many requests. Please wait before trying again."}), 429
        return render_template("errors/429.html"), 429

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.exception("Unhandled internal error: %s", error)
        if _wants_json():
            return jsonify({"ok": False, "error": "An internal server error occurred."}), 500
        return render_template("errors/500.html"), 500
