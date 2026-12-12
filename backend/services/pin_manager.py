# File: backend/services/pin_manager.py
# Purpose: Centralized PIN Manager for lifetime low-risk transaction PIN lifecycle.
# Description: Handles first-time PIN setup, validation, bcrypt hashing, DB persistence, and verification.

from __future__ import annotations

import re
import bcrypt
from models.db_models import db, OnlineBankingCredential


def validate_pin_format(pin: str) -> tuple[bool, str]:
    """Validates that the transaction PIN consists of 4 to 6 numeric digits."""
    clean_pin = str(pin or "").strip()
    if not re.fullmatch(r"\d{4,6}", clean_pin):
        return False, "Transaction PIN must be 4 to 6 numeric digits."
    return True, ""


def hash_pin(pin: str) -> str:
    """Hashes a numeric transaction PIN using bcrypt for secure persistent storage."""
    clean_pin = str(pin).strip()
    return bcrypt.hashpw(clean_pin.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def is_pin_configured(cred: OnlineBankingCredential | None) -> bool:
    """Returns True if the user has already set their lifetime transaction PIN."""
    return bool(cred and getattr(cred, "is_pin_set", False))


def setup_lifetime_pin(
    cred: OnlineBankingCredential,
    raw_pin: str,
    confirm_pin: str
) -> tuple[bool, str, int]:
    """
    Sets the user's low-risk transaction PIN once for lifetime use.
    Returns (success, message, http_status_code).
    """
    if not cred:
        return False, "User credentials not found.", 404

    if is_pin_configured(cred):
        return False, "Transaction PIN has already been configured for your account.", 409

    clean_pin = str(raw_pin or "").strip()
    clean_confirm = str(confirm_pin or "").strip()

    is_valid, err_msg = validate_pin_format(clean_pin)
    if not is_valid:
        return False, err_msg, 400

    if clean_pin != clean_confirm:
        return False, "PIN and Confirm PIN do not match.", 400

    cred.transaction_pin = hash_pin(clean_pin)
    cred.is_pin_set = True
    db.session.commit()

    return True, "Transaction PIN set and saved for all future low-risk transactions.", 200


def verify_user_pin(input_pin: str, stored_pin: str) -> bool:
    """
    Verifies an entered PIN against either a bcrypt-hashed PIN or a legacy plaintext PIN.
    """
    clean_input = str(input_pin or "").strip()
    clean_stored = str(stored_pin or "").strip()

    if not clean_input or not clean_stored:
        return False

    if clean_stored.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            return bcrypt.checkpw(clean_input.encode("utf-8"), clean_stored.encode("utf-8"))
        except Exception:
            return False

    return clean_input == clean_stored
