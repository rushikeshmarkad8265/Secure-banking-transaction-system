# File: backend/routes/auth_routes.py
# Purpose: Handles user authentication, token issuance, and profile information retrieval.
# Description: Validates user credentials with bcrypt and returns signed JWT with user profile details.

from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from models.db_models import User, OnlineBankingCredential, Account, Device
from services.auth_service import check_password, get_current_credential

auth_bp = Blueprint("auth_bp", __name__, url_prefix="/api/auth")

@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()

    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400

    cred = OnlineBankingCredential.query.filter_by(username=username).first()
    if not cred or not check_password(password, cred.password_hash):
        return jsonify({"error": "Invalid username or password"}), 401

    if cred.is_locked:
        return jsonify({"error": "Account is locked due to suspicious activity"}), 403

    user = User.query.get(cred.user_id)
    accounts = Account.query.filter_by(user_id=user.user_id).all()
    devices = Device.query.filter_by(user_id=user.user_id).all()

    token = create_access_token(
        identity=str(user.user_id),
        additional_claims={
            "credential_id": cred.credential_id,
            "username": cred.username
        }
    )

    return jsonify({
        "message": "Login successful",
        "token": token,
        "user": {
            "user_id": user.user_id,
            "username": cred.username,
            "full_name": user.full_name,
            "email": user.email,
            "phone": user.phone,
            "city": user.city,
            "home_latitude": float(user.home_latitude),
            "home_longitude": float(user.home_longitude),
            "totp_secret": cred.totp_secret,
            "hardware_token_id": cred.hardware_token_id,
            "is_pin_set": bool(getattr(cred, "is_pin_set", False)),
            "needs_pin_setup": not bool(getattr(cred, "is_pin_set", False))
        },
        "accounts": [{
            "account_number": acc.account_number,
            "account_type": acc.account_type,
            "available_balance": float(acc.available_balance),
            "branch_name": acc.branch_name
        } for acc in accounts],
        "devices": [{
            "device_identifier": dev.device_identifier,
            "device_name": dev.device_name,
            "device_type": dev.device_type,
            "is_trusted": dev.is_trusted
        } for dev in devices]
    })

@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def get_current_user():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    cred = get_current_credential(user.user_id)
    return jsonify({
        "user_id": user.user_id,
        "username": cred.username if cred else "",
        "full_name": user.full_name,
        "email": user.email,
        "city": user.city
    })
