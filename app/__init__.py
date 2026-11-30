import os
from dotenv import load_dotenv
from flask import Flask
from .auth import auth_bp
from .models import db
from .routes.games import games_bp

load_dotenv()

def create_app():
    app = Flask(__name__)

    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ['DATABASE_URL']
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = os.environ['SECRET_KEY']

    db.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(games_bp)

    @app.get('/health')
    def health():
        """
        Health check function used for GKE load balancer and Kubernetes.
        """
        return {"status": "ok"}, 200
    
    return app