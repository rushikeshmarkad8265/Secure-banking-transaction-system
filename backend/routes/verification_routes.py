# File: backend/routes/verification_routes.py
# Purpose: Validates multi-layer verification codes and executes or rejects pending transactions.
# Description: Processes PIN, TOTP, USSD, and Hardware Token inputs based on the assessed risk level.

from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.db_models import db, User, OnlineBankingCredential, PendingTransfer, SecurityAlert, WebAuthnCredential
from services.auth_service import (
    verify_transaction_pin, verify_totp_code, verify_ussd_code,
    verify_hardware_token_code, generate_totp_code, generate_hardware_token_code,
    get_current_credential
)
from services.pin_manager import is_pin_configured, setup_lifetime_pin
from services.banking_service import execute_funds_transfer, log_failed_transaction
from services.webauthn_service import (
    generate_webauthn_reg_options, verify_webauthn_registration,
    generate_webauthn_auth_options, verify_webauthn_assertion
)

verification_bp = Blueprint("verification_bp", __name__, url_prefix="/api/verification")

@verification_bp.route("/pin/status", methods=["GET"])
@jwt_required()
def get_pin_status():
    """Checks whether the user has already configured their lifetime low-risk transaction PIN."""
    user_id = int(get_jwt_identity())
    cred = get_current_credential(user_id)
    configured = is_pin_configured(cred)
    return jsonify({
        "is_pin_set": configured,
        "needs_pin_setup": not configured
    })

@verification_bp.route("/pin/setup", methods=["POST"])
@jwt_required()
def setup_pin():
    """One-time lifetime setup for the user's low-risk transaction PIN."""
    user_id = int(get_jwt_identity())
    cred = get_current_credential(user_id)
    data = request.get_json() or {}

    pin = data.get("pin", "")
    confirm_pin = data.get("confirm_pin", "")

    success, message, status_code = setup_lifetime_pin(cred, pin, confirm_pin)
    if not success:
        return jsonify({"success": False, "error": message}), status_code

    return jsonify({
        "success": True,
        "is_pin_set": True,
        "needs_pin_setup": False,
        "message": message
    }), 200

@verification_bp.route("/hardware-token/pair", methods=["POST"])
@jwt_required()
def pair_hardware_token():
    """Pairs a physical ESP32 hardware token ID (e.g. HW-TOKEN-9081) to the logged-in user credential."""
    user_id = int(get_jwt_identity())
    cred = get_current_credential(user_id)
    if not cred:
        return jsonify({"error": "User credentials not found"}), 404

    data = request.get_json() or {}
    token_id = str(data.get("hardware_token_id", "HW-TOKEN-9081")).strip()
    if not token_id:
        return jsonify({"error": "Hardware Token ID is required"}), 400

    cred.hardware_token_id = token_id
    db.session.commit()
    return jsonify({
        "success": True,
        "hardware_token_id": cred.hardware_token_id,
        "message": f"Physical hardware token {cred.hardware_token_id} paired to {cred.username}."
    }), 200

@verification_bp.route("/verify-step", methods=["POST"])
@jwt_required()
def verify_step():
    user_id = int(get_jwt_identity())
    cred = get_current_credential(user_id)
    data = request.get_json() or {}

    transfer_token = data.get("transfer_token")
    auth_method = data.get("auth_method")
    code = data.get("code", "").strip()

    pending = PendingTransfer.query.filter_by(transfer_token=transfer_token, status="PENDING").first()
    if not pending:
        return jsonify({"error": "Pending transfer not found or already processed"}), 404

    # Session expiration protection (5 minutes validity)
    if datetime.utcnow() - pending.created_at > timedelta(minutes=5):
        pending.status = "EXPIRED"
        db.session.commit()
        return jsonify({"error": "Transfer verification session expired (5-minute limit). Please initiate a new transfer."}), 408

    is_valid = False
    fail_reason = "Invalid verification code"

    if pending.required_auth_type == "PASSWORD_PIN":
        is_valid = verify_transaction_pin(code, cred.transaction_pin)
        auth_label = "Password/PIN"
    elif pending.required_auth_type in ["TOTP_OR_USSD", "TOTP", "USSD"]:
        if auth_method in ["SMS_OTP", "OTP", "USSD"]:
            is_valid = verify_ussd_code(code, pending.otp_code)
            auth_label = "USSD Verification"
        else:
            is_valid = verify_totp_code(code, cred.totp_secret)
            auth_label = "Software TOTP (RFC 6238)"
    elif pending.required_auth_type == "HARDWARE_TOKEN":
        is_valid = verify_hardware_token_code(code, cred.hardware_token_id)
        if not is_valid:
            print(f"[HW-TOKEN MISMATCH] user={cred.username} expected_token_id={cred.hardware_token_id} input_code={code!r}")
        auth_label = "Hardware Token"
    else:
        auth_label = "Standard Verification"

    risk_dict = {
        "amount_anomaly": float(pending.amount_anomaly),
        "location_anomaly": float(pending.location_anomaly),
        "device_anomaly": float(pending.device_anomaly),
        "type_anomaly": float(pending.type_anomaly),
        "frequency_anomaly": float(pending.frequency_anomaly),
        "risk_score": float(pending.risk_score),
        "risk_level": pending.risk_level
    }

    if is_valid:
        cred.failed_attempts = 0
        pending.status = "COMPLETED"
        db.session.commit()

        tx = execute_funds_transfer(
            sender_acc_num=pending.sender_account,
            receiver_acc_num=pending.receiver_account,
            amount=float(pending.amount),
            tx_type=pending.transaction_type,
            location_city=pending.city,
            lat=float(pending.latitude),
            lon=float(pending.longitude),
            device_id=pending.device_identifier,
            risk_dict=risk_dict,
            auth_method=auth_label
        )

        return jsonify({
            "status": "APPROVED",
            "message": "Transaction verified and approved successfully",
            "transaction_id": tx.transaction_id,
            "risk_level": pending.risk_level,
            "auth_method": auth_label
        })
    else:
        cred.failed_attempts = (cred.failed_attempts or 0) + 1
        db.session.commit()

        # Brute-force lockout protection (3 attempts)
        if cred.failed_attempts >= 3:
            pending.status = "FAILED"
            alert = SecurityAlert(
                user_id=user_id,
                transaction_ref=transfer_token,
                alert_type="BRUTE_FORCE_PREVENTION",
                severity="HIGH",
                description=f"Multiple consecutive failed {auth_label} attempts detected. Transaction blocked."
            )
            db.session.add(alert)
            db.session.commit()

            return jsonify({
                "status": "REJECTED",
                "error": "Exceeded maximum failed verification attempts (3/3). Transaction terminated for security.",
                "risk_level": pending.risk_level,
                "auth_method": auth_label
            }), 403

        remaining = 3 - cred.failed_attempts
        log_failed_transaction(
            sender_acc_num=pending.sender_account,
            receiver_acc_num=pending.receiver_account,
            amount=float(pending.amount),
            tx_type=pending.transaction_type,
            location_city=pending.city,
            lat=float(pending.latitude),
            lon=float(pending.longitude),
            device_id=pending.device_identifier,
            risk_dict=risk_dict,
            auth_method=auth_label,
            reason=fail_reason
        )

        return jsonify({
            "status": "REJECTED",
            "error": f"Invalid verification code. {remaining} attempt(s) remaining before transaction cancellation.",
            "risk_level": pending.risk_level,
            "auth_method": auth_label
        }), 400

@verification_bp.route("/totp-verify-link", methods=["POST"])
@jwt_required()
def verify_and_link_totp():
    user_id = int(get_jwt_identity())
    cred = get_current_credential(user_id)
    if not cred:
        return jsonify({"error": "User credentials not found"}), 404

    data = request.get_json() or {}
    code = str(data.get("code", "")).strip()
    if not code:
        return jsonify({"error": "6-digit verification code is required"}), 400

    if verify_totp_code(code, cred.totp_secret):
        return jsonify({
            "success": True,
            "message": "Google Authenticator successfully verified and connected to your account!"
        })
    else:
        return jsonify({
            "success": False,
            "error": "Invalid code. Please ensure your smartphone time is accurate and try again."
        }), 400

@verification_bp.route("/simulation-codes", methods=["GET"])
@jwt_required()
def get_simulation_codes():
    user_id = int(get_jwt_identity())
    cred = get_current_credential(user_id)
    if not cred:
        return jsonify({"error": "User credentials not found"}), 404

    current_totp = generate_totp_code(cred.totp_secret)
    current_hw_token = generate_hardware_token_code(cred.hardware_token_id)

    pin_configured = is_pin_configured(cred)
    return jsonify({
        "is_pin_set": pin_configured,
        "default_pin": "Custom PIN Configured" if pin_configured else cred.transaction_pin,
        "current_totp": current_totp,
        "hardware_token_id": cred.hardware_token_id,
        "current_hardware_token": current_hw_token,
        "time_step_seconds": 30
    })

@verification_bp.route("/totp-setup", methods=["GET"])
@jwt_required()
def get_totp_setup():
    import pyotp
    import urllib.parse
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    cred = get_current_credential(user_id)
    if not user or not cred:
        return jsonify({"error": "User credentials not found"}), 404

    totp = pyotp.TOTP(cred.totp_secret)
    account_label = user.email or f"{cred.username}@transecure.bank"
    provisioning_uri = totp.provisioning_uri(name=account_label, issuer_name="TranSecure Bank")
    encoded_uri = urllib.parse.quote(provisioning_uri)
    qr_code_url = f"https://api.qrserver.com/v1/create-qr-code/?size=220x220&data={encoded_uri}"

    return jsonify({
        "username": cred.username,
        "email": account_label,
        "issuer": "TranSecure Bank",
        "secret": cred.totp_secret,
        "provisioning_uri": provisioning_uri,
        "qr_code_url": qr_code_url,
        "current_code": totp.now()
    })

# ---------------------------------------------------------------------------
# WINDOWS HELLO & PHYSICAL HARDWARE FIDO2 WEBAUTHN ENDPOINTS
# ---------------------------------------------------------------------------

@verification_bp.route("/webauthn/status", methods=["GET"])
@jwt_required()
def get_webauthn_status():
    """Checks if the user has an active Windows Hello biometric credential enrolled."""
    user_id = int(get_jwt_identity())
    cred = WebAuthnCredential.query.filter_by(user_id=user_id).first()
    return jsonify({
        "is_enrolled": cred is not None,
        "device_name": cred.device_name if cred else "Windows Hello Authenticator",
        "created_at": cred.created_at.isoformat() if cred else None
    })

@verification_bp.route("/webauthn/register-options", methods=["POST"])
@jwt_required()
def get_webauthn_reg_options():
    """Generates WebAuthn registration challenge for Windows Hello platform authenticator."""
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    cred = get_current_credential(user_id)
    host = request.host

    username = cred.username if cred else f"user_{user_id}"
    email = user.email if user else f"{username}@transecure.bank"

    options = generate_webauthn_reg_options(user_id, username, email, host)
    return jsonify(options)

@verification_bp.route("/webauthn/register-verify", methods=["POST"])
@jwt_required()
def verify_webauthn_reg():
    """Verifies and stores Windows Hello public key credentials."""
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}
    host = request.host
    origin = request.headers.get("Origin") or f"http://{host}"

    try:
        res = verify_webauthn_registration(user_id, data, host, origin)
        return jsonify(res)
    except Exception as e:
        return jsonify({"error": f"Windows Hello registration failed: {str(e)}"}), 400

@verification_bp.route("/webauthn/auth-options", methods=["POST"])
@jwt_required()
def get_webauthn_auth_options():
    """Generates WebAuthn authentication options targeting user's Windows Hello authenticator."""
    user_id = int(get_jwt_identity())
    host = request.host

    options = generate_webauthn_auth_options(user_id, host)
    if not options:
        # If no key enrolled yet, prompt client to auto-register
        return jsonify({
            "not_enrolled": True,
            "error": "Windows Hello is not yet registered for your account. Please complete 1-click enrollment."
        }), 404

    return jsonify(options)

@verification_bp.route("/webauthn/verify-transfer", methods=["POST"])
@jwt_required()
def verify_webauthn_transfer():
    """Verifies Windows Hello cryptographic signature and atomically commits high-value/risk transfer."""
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}
    transfer_token = data.get("transfer_token")
    credential_payload = data.get("credential")

    if not transfer_token or not credential_payload:
        return jsonify({"error": "Missing transfer token or credential payload"}), 400

    pending = PendingTransfer.query.filter_by(transfer_token=transfer_token, status="PENDING").first()
    if not pending:
        return jsonify({"error": "Pending transfer not found or already processed"}), 404

    # 5-minute validity window
    if datetime.utcnow() - pending.created_at > timedelta(minutes=5):
        pending.status = "EXPIRED"
        db.session.commit()
        return jsonify({"error": "Transfer verification session expired (5-minute limit). Please initiate a new transfer."}), 408

    host = request.host
    origin = request.headers.get("Origin") or f"http://{host}"

    try:
        verify_webauthn_assertion(user_id, credential_payload, host, origin)
    except Exception as e:
        return jsonify({"error": f"Windows Hello verification failed: {str(e)}"}), 400

    # Verification successful! Commit transfer
    pending.status = "COMPLETED"
    db.session.commit()

    risk_dict = {
        "amount_anomaly": float(pending.amount_anomaly),
        "location_anomaly": float(pending.location_anomaly),
        "device_anomaly": float(pending.device_anomaly),
        "type_anomaly": float(pending.type_anomaly),
        "frequency_anomaly": float(pending.frequency_anomaly),
        "risk_score": float(pending.risk_score),
        "risk_level": pending.risk_level
    }

    tx = execute_funds_transfer(
        sender_acc_num=pending.sender_account,
        receiver_acc_num=pending.receiver_account,
        amount=float(pending.amount),
        tx_type=pending.transaction_type,
        location_city=pending.city,
        lat=float(pending.latitude),
        lon=float(pending.longitude),
        device_id=pending.device_identifier,
        risk_dict=risk_dict,
        auth_method="Windows Hello (FIDO2 / Hardware Token)"
    )

    return jsonify({
        "status": "APPROVED",
        "message": "Windows Hello physical hardware biometric verification approved!",
        "transaction_id": tx.transaction_id,
        "risk_level": pending.risk_level,
        "auth_method": "Windows Hello (FIDO2 / Hardware Token)"
    })

