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


@auth_bp.route("/api/me", methods=["PUT"])
@login_required
def update_account():
    """Change the logged-in user's email and/or password.
    Expects JSON {current_password, email?, new_password?}.
    Returns 200 on success, 400 for bad input, 403 if current_password is
    wrong, 409 if the new email is taken."""
    user = db.session.get(User, session["id"])
    if not user:
        session.clear()
        return jsonify({"error": "Authentication required."}), 401

    data = request.get_json(silent=True) or {}
    current_password = data.get("current_password") or ""
    new_email = data.get("email")
    new_password = data.get("new_password")

    if new_email is None and new_password is None:
        return jsonify({"error": "Provide an email and/or new_password."}), 400
    if not user.check_password(current_password):
        return jsonify({"error": "Current password is incorrect."}), 403

    if new_email is not None:
        new_email = new_email.strip().lower()
        if "@" not in new_email or len(new_email) > 120:
            return jsonify({"error": "Invalid email address."}), 400
        existing = User.query.filter_by(email=new_email).first()
        if existing and existing.user_id != user.user_id:
            return jsonify({"error": "Email already in use."}), 409
        user.email = new_email

    if new_password is not None:
        if len(new_password) < 8 or len(new_password) > 128:
            return jsonify({"error": "Password must be 8-128 characters."}), 400
        user.set_password(new_password)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Email already in use."}), 409

    return jsonify({"message": "Account updated successfully."}), 200


@auth_bp.route("/api/me", methods=["DELETE"])
@login_required
def delete_account():
    """Permanently delete the logged-in user's account and profile.
    Expects JSON {current_password}. Returns 200, 403 if the password is
    wrong, or 409 if other data still references the account."""
    user = db.session.get(User, session["id"])
    if not user:
        session.clear()
        return jsonify({"error": "Authentication required."}), 401

    data = request.get_json(silent=True) or {}
    if not user.check_password(data.get("current_password") or ""):
        return jsonify({"error": "Current password is incorrect."}), 403

    try:
        db.session.delete(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Account still owns data and can't be deleted."}), 409

    session.clear()
    return jsonify({"message": "Account deleted."}), 200


@auth_bp.route("/api/login", methods=["POST"])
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