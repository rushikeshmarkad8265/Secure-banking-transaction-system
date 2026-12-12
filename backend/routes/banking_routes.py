# File: backend/routes/banking_routes.py
# Purpose: Manages banking dashboard data, accounts, transfer initiation, and transaction history.
# Description: Evaluates transfer risk via risk_service and registers pending transfers with adaptive requirements.

import re
import uuid
import random
from decimal import Decimal
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.db_models import db, User, OnlineBankingCredential, Account, Device, Transaction, PendingTransfer, SecurityAlert
from services.risk_service import evaluate_transaction_risk
from services.sms_service import send_transaction_otp, send_phone_verification_otp
from services.pin_manager import is_pin_configured
from services.auth_service import get_current_credential

banking_bp = Blueprint("banking_bp", __name__, url_prefix="/api/banking")

# In-memory store for phone registration OTPs: { user_id: { phone, otp, expires_at } }
PHONE_OTP_STORE = {}

@banking_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def get_dashboard():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    cred = get_current_credential(user_id)
    accounts = Account.query.filter_by(user_id=user_id).all()
    account_numbers = [acc.account_number for acc in accounts]
    account_set = set(account_numbers)

    recent_txs = Transaction.query.filter(
        (Transaction.sender_account.in_(account_numbers)) |
        (Transaction.receiver_account.in_(account_numbers))
    ).order_by(Transaction.created_at.desc()).limit(8).all()

    alerts = SecurityAlert.query.filter_by(user_id=user_id).order_by(SecurityAlert.created_at.desc()).limit(5).all()

    needs_limit_setup = any(not acc.is_limit_set for acc in accounts)
    pin_configured = is_pin_configured(cred)

    return jsonify({
        "user": {
            "user_id": user.user_id,
            "full_name": user.full_name,
            "phone": user.phone,
            "city": user.city,
            "home_latitude": float(user.home_latitude),
            "home_longitude": float(user.home_longitude)
        },
        "needs_limit_setup": needs_limit_setup,
        "needs_pin_setup": not pin_configured,
        "is_pin_set": pin_configured,
        "accounts": [{
            "account_id": acc.account_id,
            "account_number": acc.account_number,
            "account_type": acc.account_type,
            "available_balance": float(acc.available_balance),
            "daily_limit": float(acc.daily_limit),
            "is_limit_set": bool(acc.is_limit_set),
            "branch_name": acc.branch_name
        } for acc in accounts],
        "recent_transactions": [{
            "transaction_id": tx.transaction_id,
            "sender_account": tx.sender_account,
            "receiver_account": tx.receiver_account,
            "is_sender": (tx.sender_account in account_set),
            "direction": "SENT" if (tx.sender_account in account_set) else "RECEIVED",
            "amount": float(tx.amount),
            "transaction_type": tx.transaction_type,
            "risk_score": float(tx.risk_score) if (tx.sender_account in account_set) else None,
            "risk_level": tx.risk_level if (tx.sender_account in account_set) else None,
            "auth_method": tx.auth_method if (tx.sender_account in account_set) else None,
            "status": tx.transaction_status,
            "created_at": tx.created_at.strftime("%Y-%m-%d %H:%M:%S")
        } for tx in recent_txs],
        "alerts": [{
            "alert_id": alt.alert_id,
            "alert_type": alt.alert_type,
            "severity": alt.severity,
            "description": alt.description,
            "created_at": alt.created_at.strftime("%Y-%m-%d %H:%M:%S")
        } for alt in alerts]
    })

@banking_bp.route("/set-daily-limit", methods=["POST"])
@jwt_required()
def set_daily_limit():
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}
    account_number = data.get("account_number")
    raw_limit = data.get("daily_limit")
    skip = data.get("skip", False)

    acc = Account.query.filter_by(user_id=user_id).first()
    if account_number:
        target_acc = Account.query.filter_by(account_number=account_number, user_id=user_id).first()
        if target_acc:
            acc = target_acc

    if not acc:
        return jsonify({"error": "No account found for user"}), 404

    if skip or not raw_limit:
        acc.daily_limit = Decimal("10000.00")
    else:
        try:
            val = float(raw_limit)
            if val <= 0:
                val = 10000.00
            acc.daily_limit = Decimal(str(val))
        except Exception:
            acc.daily_limit = Decimal("10000.00")

    acc.is_limit_set = True
    db.session.commit()

    return jsonify({
        "message": f"Daily limit set to Rs.{acc.daily_limit}",
        "account_number": acc.account_number,
        "daily_limit": float(acc.daily_limit),
        "is_limit_set": True
    })

@banking_bp.route("/phone-otp/send", methods=["POST"])
@jwt_required()
def send_phone_otp():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json() or {}
    phone = str(data.get("phone", "")).strip()

    if not re.match(r"^\d{10}$", phone):
        return jsonify({"error": "Invalid phone number. Please enter exactly 10 digits."}), 400

    otp_code = f"{random.randint(100000, 999999)}"
    expires_at = datetime.utcnow() + timedelta(minutes=5)

    PHONE_OTP_STORE[user_id] = {
        "phone": phone,
        "otp": otp_code,
        "expires_at": expires_at
    }

    sms_res = send_phone_verification_otp(phone, otp_code)

    return jsonify({
        "success": True,
        "message": f"Verification OTP sent to +91 {phone}",
        "phone": phone,
        "simulated_otp": otp_code,
        "sms_status": sms_res
    })

@banking_bp.route("/phone-otp/verify", methods=["POST"])
@jwt_required()
def verify_phone_otp():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json() or {}
    phone = str(data.get("phone", "")).strip()
    code = str(data.get("code", "")).strip()

    record = PHONE_OTP_STORE.get(user_id)
    if not record:
        return jsonify({"error": "No pending phone verification found. Please request a new OTP."}), 400

    if datetime.utcnow() > record["expires_at"]:
        PHONE_OTP_STORE.pop(user_id, None)
        return jsonify({"error": "Verification OTP has expired. Please request a new OTP."}), 400

    if record["phone"] != phone or record["otp"] != code:
        return jsonify({"error": "Invalid OTP code entered. Please try again."}), 400

    user.phone = phone
    dev = Device.query.filter_by(user_id=user_id).first()
    if dev:
        dev.device_type = "Feature Phone"
    db.session.commit()

    PHONE_OTP_STORE.pop(user_id, None)

    return jsonify({
        "success": True,
        "message": f"Mobile number +91 {phone} verified and registered successfully!",
        "phone": user.phone
    })

@banking_bp.route("/transfer/initiate", methods=["POST"])
@jwt_required()
def initiate_transfer():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    data = request.get_json() or {}

    sender_account = data.get("sender_account")
    receiver_account = data.get("receiver_account")
    amount = float(data.get("amount", 0.0))
    tx_type = data.get("transaction_type", "UPI")
    location_city = data.get("location_city", user.city)
    latitude = float(data.get("latitude", user.home_latitude))
    longitude = float(data.get("longitude", user.home_longitude))
    device_id = data.get("device_identifier", "DEV-UNKNOWN")

    if not sender_account or not receiver_account or amount <= 0:
        return jsonify({"error": "Invalid transfer parameters"}), 400

    sender_acc = Account.query.filter_by(account_number=sender_account, user_id=user_id).first()
    if not sender_acc:
        return jsonify({"error": "Unauthorized or non-existent sender account"}), 403

    if sender_acc.available_balance < Decimal(str(amount)):
        return jsonify({"error": "Insufficient account balance"}), 400

    receiver_acc = Account.query.filter_by(account_number=receiver_account).first()
    if not receiver_acc:
        return jsonify({"error": "Receiver account does not exist"}), 404

    reg_device = Device.query.filter_by(user_id=user_id, device_identifier=device_id).first()
    device_trusted = reg_device.is_trusted if reg_device else None

    one_hour_ago = datetime.utcnow() - timedelta(hours=1)
    recent_tx_count = Transaction.query.filter(
        Transaction.sender_account == sender_account,
        Transaction.created_at >= one_hour_ago
    ).count()

    risk_result = evaluate_transaction_risk(
        amount=amount,
        user_home_coords=(float(user.home_latitude), float(user.home_longitude)),
        current_coords=(latitude, longitude),
        device_trusted=device_trusted,
        tx_type=tx_type,
        recent_tx_count=recent_tx_count,
        daily_limit=float(sender_acc.daily_limit)
    )

    transfer_token = str(uuid.uuid4())
    tx_otp = f"{random.randint(100000, 999999)}"

    pending = PendingTransfer(
        transfer_token=transfer_token,
        sender_account=sender_account,
        receiver_account=receiver_account,
        amount=Decimal(str(amount)),
        transaction_type=tx_type,
        latitude=Decimal(str(latitude)),
        longitude=Decimal(str(longitude)),
        city=location_city,
        device_identifier=device_id,
        amount_anomaly=Decimal(str(risk_result["amount_anomaly"])),
        location_anomaly=Decimal(str(risk_result["location_anomaly"])),
        device_anomaly=Decimal(str(risk_result["device_anomaly"])),
        type_anomaly=Decimal(str(risk_result["type_anomaly"])),
        frequency_anomaly=Decimal(str(risk_result["frequency_anomaly"])),
        risk_score=Decimal(str(risk_result["risk_score"])),
        risk_level=risk_result["risk_level"],
        required_auth_type=risk_result["required_auth_type"],
        otp_code=tx_otp,
        otp_expires_at=datetime.utcnow() + timedelta(minutes=5),
        status="PENDING"
    )
    cred = get_current_credential(user_id)
    if cred and (cred.failed_attempts or 0) > 0:
        cred.failed_attempts = 0

    db.session.add(pending)
    db.session.commit()

    sms_dispatch = send_transaction_otp(user.phone, tx_otp, amount, receiver_account)

    return jsonify({
        "message": "Risk assessment completed. Authentication layer selected.",
        "transfer_token": transfer_token,
        "amount": amount,
        "sender_account": sender_account,
        "receiver_account": receiver_account,
        "registered_phone": user.phone,
        "masked_phone": f"+91 {user.phone}",
        "hardware_token_id": cred.hardware_token_id if cred else "HW-TOKEN-9081",
        "sms_status": sms_dispatch,
        "risk_details": risk_result,
        "required_auth_type": risk_result["required_auth_type"],
        "ussd_code_hint": tx_otp,
        "otp_hint": tx_otp
    })

@banking_bp.route("/transfer/resend-otp", methods=["POST"])
@jwt_required()
def resend_transfer_otp():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    data = request.get_json() or {}
    transfer_token = data.get("transfer_token")

    pending = PendingTransfer.query.filter_by(transfer_token=transfer_token, status="PENDING").first()
    if not pending:
        return jsonify({"error": "Pending transfer not found"}), 404

    new_otp = f"{random.randint(100000, 999999)}"
    pending.otp_code = new_otp
    pending.otp_expires_at = datetime.utcnow() + timedelta(minutes=5)
    db.session.commit()

    sms_dispatch = send_transaction_otp(user.phone, new_otp, float(pending.amount), pending.receiver_account)

    return jsonify({
        "success": True,
        "message": f"New OTP sent to +91 {user.phone}",
        "sms_status": sms_dispatch,
        "otp_hint": new_otp
    })

@banking_bp.route("/transactions", methods=["GET"])
@jwt_required()
def list_transactions():
    user_id = int(get_jwt_identity())
    accounts = Account.query.filter_by(user_id=user_id).all()
    account_numbers = [acc.account_number for acc in accounts]
    account_set = set(account_numbers)

    txs = Transaction.query.filter(
        (Transaction.sender_account.in_(account_numbers)) |
        (Transaction.receiver_account.in_(account_numbers))
    ).order_by(Transaction.created_at.desc()).all()

    return jsonify([{
        "transaction_id": tx.transaction_id,
        "sender_account": tx.sender_account,
        "receiver_account": tx.receiver_account,
        "is_sender": (tx.sender_account in account_set),
        "direction": "SENT" if (tx.sender_account in account_set) else "RECEIVED",
        "amount": float(tx.amount),
        "transaction_type": tx.transaction_type,
        "location_city": tx.location_city,
        "device_identifier": tx.device_identifier,
        "risk_score": float(tx.risk_score) if (tx.sender_account in account_set) else None,
        "risk_level": tx.risk_level if (tx.sender_account in account_set) else None,
        "auth_method": tx.auth_method if (tx.sender_account in account_set) else None,
        "status": tx.transaction_status,
        "created_at": tx.created_at.strftime("%Y-%m-%d %H:%M:%S")
    } for tx in txs])
