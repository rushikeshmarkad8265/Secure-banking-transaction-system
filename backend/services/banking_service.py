# File: backend/services/banking_service.py
# Purpose: Handles core banking operations including balances, ledger entries, and security alerts.
# Description: Executes atomic fund transfers between accounts and records audit logs and alerts.

from decimal import Decimal
from models.db_models import db, Account, Transaction, SecurityAlert, User

def get_account_by_number(account_number: str):
    return Account.query.filter_by(account_number=account_number).first()

def get_user_accounts(user_id: int):
    return Account.query.filter_by(user_id=user_id).all()

def execute_funds_transfer(sender_acc_num: str, receiver_acc_num: str, amount: float,
                           tx_type: str, location_city: str, lat: float, lon: float,
                           device_id: str, risk_dict: dict, auth_method: str):
    sender = Account.query.filter_by(account_number=sender_acc_num).with_for_update().first()
    receiver = Account.query.filter_by(account_number=receiver_acc_num).with_for_update().first()

    if not sender:
        raise ValueError("Sender account not found")
    if not receiver:
        raise ValueError("Receiver account not found")

    amt_dec = Decimal(str(amount))
    if sender.available_balance < amt_dec:
        raise ValueError("Insufficient funds in sender account")

    sender.available_balance -= amt_dec
    receiver.available_balance += amt_dec

    tx = Transaction(
        sender_account=sender_acc_num,
        receiver_account=receiver_acc_num,
        amount=amt_dec,
        transaction_type=tx_type,
        location_city=location_city,
        latitude=lat,
        longitude=lon,
        device_identifier=device_id,
        amount_anomaly=Decimal(str(risk_dict.get("amount_anomaly", 0.0))),
        location_anomaly=Decimal(str(risk_dict.get("location_anomaly", 0.0))),
        device_anomaly=Decimal(str(risk_dict.get("device_anomaly", 0.0))),
        type_anomaly=Decimal(str(risk_dict.get("type_anomaly", 0.0))),
        frequency_anomaly=Decimal(str(risk_dict.get("frequency_anomaly", 0.0))),
        risk_score=Decimal(str(risk_dict.get("risk_score", 0.0))),
        risk_level=risk_dict.get("risk_level", "Low"),
        auth_method=auth_method,
        transaction_status="SUCCESS"
    )
    db.session.add(tx)
    db.session.commit()
    return tx

def log_failed_transaction(sender_acc_num: str, receiver_acc_num: str, amount: float,
                           tx_type: str, location_city: str, lat: float, lon: float,
                           device_id: str, risk_dict: dict, auth_method: str, reason: str):
    amt_dec = Decimal(str(amount))
    tx = Transaction(
        sender_account=sender_acc_num,
        receiver_account=receiver_acc_num,
        amount=amt_dec,
        transaction_type=tx_type,
        location_city=location_city,
        latitude=lat,
        longitude=lon,
        device_identifier=device_id,
        amount_anomaly=Decimal(str(risk_dict.get("amount_anomaly", 0.0))),
        location_anomaly=Decimal(str(risk_dict.get("location_anomaly", 0.0))),
        device_anomaly=Decimal(str(risk_dict.get("device_anomaly", 0.0))),
        type_anomaly=Decimal(str(risk_dict.get("type_anomaly", 0.0))),
        frequency_anomaly=Decimal(str(risk_dict.get("frequency_anomaly", 0.0))),
        risk_score=Decimal(str(risk_dict.get("risk_score", 0.0))),
        risk_level=risk_dict.get("risk_level", "Low"),
        auth_method=auth_method,
        transaction_status="REJECTED"
    )
    db.session.add(tx)

    sender = Account.query.filter_by(account_number=sender_acc_num).first()
    if sender:
        alert = SecurityAlert(
            user_id=sender.user_id,
            transaction_ref=f"TX-FAIL-{sender_acc_num[-4:]}",
            alert_type="AUTHENTICATION_FAILURE",
            severity="HIGH" if risk_dict.get("risk_level") == "High" else "MEDIUM",
            description=f"Failed verification attempt ({auth_method}) for amount ₹{amount}. Reason: {reason}"
        )
        db.session.add(alert)

    db.session.commit()
    return tx
