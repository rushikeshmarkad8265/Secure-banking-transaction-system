# File: backend/models/db_models.py
# Purpose: Declares SQLAlchemy ORM models corresponding to the MySQL banking database schema.
# Description: Defines User, Credential, Account, Device, Transaction, and PendingTransfer entities.

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = "users"
    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(100), nullable=False)
    home_latitude = db.Column(db.Numeric(10, 6), nullable=False)
    home_longitude = db.Column(db.Numeric(10, 6), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    credentials = db.relationship("OnlineBankingCredential", backref="user", uselist=False, cascade="all, delete-orphan")
    accounts = db.relationship("Account", backref="user", cascade="all, delete-orphan")
    devices = db.relationship("Device", backref="user", cascade="all, delete-orphan")
    webauthn_credentials = db.relationship("WebAuthnCredential", backref="user", cascade="all, delete-orphan")

class OnlineBankingCredential(db.Model):
    __tablename__ = "online_banking_credentials"
    credential_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    transaction_pin = db.Column(db.String(255), nullable=False)
    is_pin_set = db.Column(db.Boolean, default=False)
    totp_secret = db.Column(db.String(64), nullable=False)
    hardware_token_id = db.Column(db.String(64), nullable=False)
    failed_attempts = db.Column(db.Integer, default=0)
    is_locked = db.Column(db.Boolean, default=False)

class Account(db.Model):
    __tablename__ = "accounts"
    account_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    account_number = db.Column(db.String(20), unique=True, nullable=False)
    account_type = db.Column(db.String(50), default="Savings")
    available_balance = db.Column(db.Numeric(12, 2), nullable=False)
    daily_limit = db.Column(db.Numeric(12, 2), default=10000.00)
    is_limit_set = db.Column(db.Boolean, default=False)
    ifsc_code = db.Column(db.String(20), default="BANK0001234")
    branch_name = db.Column(db.String(100), default="Main Branch")

class Device(db.Model):
    __tablename__ = "devices"
    device_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    device_identifier = db.Column(db.String(100), nullable=False)
    device_name = db.Column(db.String(100), nullable=False)
    device_type = db.Column(db.String(50), nullable=False)
    browser = db.Column(db.String(50), default="Chrome")
    is_trusted = db.Column(db.Boolean, default=True)
    last_used = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Transaction(db.Model):
    __tablename__ = "transactions"
    transaction_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    sender_account = db.Column(db.String(20), nullable=False)
    receiver_account = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    transaction_type = db.Column(db.String(50), nullable=False)
    location_city = db.Column(db.String(100), nullable=False)
    latitude = db.Column(db.Numeric(10, 6), nullable=False)
    longitude = db.Column(db.Numeric(10, 6), nullable=False)
    device_identifier = db.Column(db.String(100), nullable=False)
    amount_anomaly = db.Column(db.Numeric(5, 2), default=0.0)
    location_anomaly = db.Column(db.Numeric(5, 2), default=0.0)
    device_anomaly = db.Column(db.Numeric(5, 2), default=0.0)
    type_anomaly = db.Column(db.Numeric(5, 2), default=0.0)
    frequency_anomaly = db.Column(db.Numeric(5, 2), default=0.0)
    risk_score = db.Column(db.Numeric(5, 2), nullable=False)
    risk_level = db.Column(db.String(20), nullable=False)
    auth_method = db.Column(db.String(50), nullable=False)
    transaction_status = db.Column(db.String(30), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class PendingTransfer(db.Model):
    __tablename__ = "pending_transfers"
    pending_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    transfer_token = db.Column(db.String(100), unique=True, nullable=False)
    sender_account = db.Column(db.String(20), nullable=False)
    receiver_account = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    transaction_type = db.Column(db.String(50), nullable=False)
    latitude = db.Column(db.Numeric(10, 6), nullable=False)
    longitude = db.Column(db.Numeric(10, 6), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    device_identifier = db.Column(db.String(100), nullable=False)
    amount_anomaly = db.Column(db.Numeric(5, 2), nullable=False)
    location_anomaly = db.Column(db.Numeric(5, 2), nullable=False)
    device_anomaly = db.Column(db.Numeric(5, 2), nullable=False)
    type_anomaly = db.Column(db.Numeric(5, 2), nullable=False)
    frequency_anomaly = db.Column(db.Numeric(5, 2), nullable=False)
    risk_score = db.Column(db.Numeric(5, 2), nullable=False)
    risk_level = db.Column(db.String(20), nullable=False)
    required_auth_type = db.Column(db.String(50), nullable=False)
    otp_code = db.Column(db.String(10), nullable=True)
    otp_expires_at = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(30), default="PENDING")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class SecurityAlert(db.Model):
    __tablename__ = "security_alerts"
    alert_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    transaction_ref = db.Column(db.String(100))
    alert_type = db.Column(db.String(50), nullable=False)
    severity = db.Column(db.String(20), nullable=False)
    description = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class WebAuthnCredential(db.Model):
    __tablename__ = "webauthn_credentials"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    credential_id = db.Column(db.String(255), unique=True, nullable=False)
    public_key = db.Column(db.Text, nullable=False)
    sign_count = db.Column(db.Integer, default=0)
    device_name = db.Column(db.String(100), default="Windows Hello Authenticator")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
