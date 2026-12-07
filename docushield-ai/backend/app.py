"""DocuShield AI - Flask application entry point."""
import logging
import os

from flask import Flask, jsonify, send_from_directory
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

from config import Config
from database.db import init_db
from errors import AppError
from ml.predict import ensure_model
from routes import dashboard, documents, reviews, settings


def create_app(overrides=None):
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    if overrides:
        app.config.update(overrides)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    os.makedirs(app.config["UPLOAD_DIR"], exist_ok=True)
    init_db(app)
    ensure_model(app.config["MODEL_DIR"], app.config["DATASET_PATH"])

    for module in (documents, dashboard, reviews, settings):
        app.register_blueprint(module.bp)

    @app.after_request
    def security_headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        if resp.mimetype == "application/json":
            resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify(err.to_dict()), err.status_code

    @app.errorhandler(RequestEntityTooLarge)
    def handle_too_large(_err):
        mb = app.config["MAX_UPLOAD_BYTES"] // (1024 * 1024)
        return jsonify({"error": f"File exceeds the {mb} MB limit.", "code": "file_too_large"}), 413

    @app.errorhandler(HTTPException)
    def handle_http(err):
        return jsonify({"error": err.description, "code": err.name.lower().replace(" ", "_")}), err.code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        app.logger.exception("Unhandled server error")
        return jsonify({"error": "An unexpected server error occurred.", "code": "server_error"}), 500

    # Optionally serve the built React frontend (frontend/dist).
    dist = os.path.abspath(app.config["FRONTEND_DIST"])
    if os.path.isdir(dist):
        @app.get("/", defaults={"path": ""})
        @app.get("/<path:path>")
        def spa(path):
            if path.startswith("api/"):
                return jsonify({"error": "Not found", "code": "not_found"}), 404
            full = os.path.join(dist, path)
            if path and os.path.isfile(full):
                return send_from_directory(dist, path)
            return send_from_directory(dist, "index.html")

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)),
                    debug=os.environ.get("FLASK_DEBUG") == "1")
