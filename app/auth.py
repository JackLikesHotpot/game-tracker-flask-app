from flask import g, Blueprint, jsonify, request, session
from sqlalchemy.exc import IntegrityError
from .models import User, db, UserProfile
from functools import wraps
from .rls import send_identity

auth_bp = Blueprint("auth", __name__, url_prefix='/api')

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("loggedin"):
            return jsonify({"error": "Authentication required."}), 401
        return view(*args, **kwargs)
    return wrapped

@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out successfully."}), 200

@auth_bp.route("/me", methods=["GET"])
@login_required
def me():
    user = db.session.get(User, session["id"])
    if not user:
        session.clear()
        return jsonify({"error": "Authentication required."}), 401
    return jsonify({
        "id": user.user_id,
        "email": user.email,
        "username": user.profile.username if user.profile else None,
    }), 200


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password"}), 401

    session.clear()
    session["loggedin"] = True
    session["id"] = user.user_id
    session["is_admin"] = user.is_admin
    session["username"] = user.profile.username if user.profile else None

    return jsonify({"message": "Logged in successfully!"}), 200

@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    username = (data.get("username") or "").strip()

    if not email or not password or not username:
        return jsonify({"error": "Email, username and password are required."}), 400
    if "@" not in email or len(email) > 120:
        return jsonify({"error": "Invalid email address."}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters."}), 400
    if len(username) > 255:
        return jsonify({"error": "Username is too long."}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered."}), 409

    user = User(email=email)
    user.set_password(password)
    db.session.add(user)

    try:
        db.session.flush()
        g.user_id = str(user.user_id)
        g.is_admin = "false"
        send_identity(db.session.connection())

        user.profile = UserProfile(username=username)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Email or username already in use."}), 409

    return jsonify({"message": "Account created successfully!"}), 201