import os
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_bcrypt import Bcrypt

db = SQLAlchemy()


def create_app():
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    app = Flask(__name__, instance_relative_config=True)

    db_name = os.environ.get("DATABASE_NAME", "wedweb.sqlite3")
    db_path = Path(app.instance_path) / db_name
    db_path.parent.mkdir(parents=True, exist_ok=True)

    app.config['SECRET_KEY'] = os.environ.get("SECRET_KEY", "dev-only-secret")
    app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{db_path}"

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.init_app(app)

    from models import Admin
    @login_manager.user_loader
    def load_user(pid):
        return Admin.query.get(pid)

    bcrypt = Bcrypt(app)

    from commands import register_commands
    register_commands(app, db, bcrypt)

    from routes import register_routes
    register_routes(app, db, bcrypt)
    
    migrate = Migrate(app, db)
    return app
