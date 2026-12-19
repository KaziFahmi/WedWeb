import os
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask
from . import db, routes


def create_app():
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-secret"),
        DATABASE_NAME=os.environ.get("DATABASE_NAME", "wedweb.sqlite3"),
    )

    app.teardown_appcontext(db.close_db)
    app.register_blueprint(routes.bp)
    return app
