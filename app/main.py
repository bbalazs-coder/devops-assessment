import os

from flask import Flask, jsonify, request


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    environment = os.getenv("ENVIRONMENT", "dev")
    version = os.getenv("APP_VERSION", "1.0.0")
    configs = {}

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/version")
    def get_version():
        return jsonify(version=version)

    @app.get("/env")
    def get_env():
        return jsonify(environment=environment)

    @app.post("/config")
    def set_config():
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return jsonify(error="Expected a JSON object"), 400
        name, value = body.get("name"), body.get("value")
        if not isinstance(name, str) or not name.strip() or "/" in name:
            return jsonify(error="name must be a non-empty string without '/'"), 400
        if not isinstance(value, str):
            return jsonify(error="value must be a string"), 400
        configs[name] = value
        return jsonify(name=name, value=value)

    @app.get("/config/<name>")
    def get_config(name):
        try:
            value = configs[name]
        except KeyError:
            return jsonify(error="Config not found"), 404
        return jsonify(name=name, value=value)

    @app.delete("/config/<name>")
    def delete_config(name):
        try:
            del configs[name]
        except KeyError:
            return jsonify(error="Config not found"), 404
        return jsonify(deleted=True)

    @app.errorhandler(413)
    def too_large(_error):
        return jsonify(error="Request body too large"), 413

    return app


app = create_app()
