import os
from dotenv import load_dotenv
from flask import Flask
from .auth import auth_bp
from .models import db
from .services.populate_db import initialise_database
from .routes.games import games_bp
from .routes.profiles import profilesBp
from .rls import init_rls

load_dotenv()

def create_app(test_config=None):
    app = Flask(__name__)

    app.config.update(
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY=os.getenv("SECRET_KEY"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true",
    )
    if test_config:
        app.config.update(test_config)

    if not app.config["SECRET_KEY"] or not app.config["SQLALCHEMY_DATABASE_URI"]:
        raise RuntimeError("SECRET_KEY and DATABASE_URL must be set (check your .env).")

    db.init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(games_bp)
    app.register_blueprint(profilesBp)

    with app.app_context():
        db.create_all()
        # if not app.config.get("TESTING"):
        #     initialise_database()

    init_rls(app)
    return app
