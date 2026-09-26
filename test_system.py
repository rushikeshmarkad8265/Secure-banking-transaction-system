# File: test_system.py
# Purpose: Automated verification test suite for the risk assessment and authentication tiers.
# Description: Tests Haversine distance, RF score equations, PIN, TOTP, and Token verification logic.

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), "backend"))

from services.risk_service import evaluate_transaction_risk, calculate_haversine_distance
from services.auth_service import (
    generate_totp_code, verify_totp_code,
    generate_hardware_token_code, verify_hardware_token_code,
    verify_transaction_pin
)

def run_tests():
    print("==================================================")
    print("RUNNING RISK-BASED BANKING FRAMEWORK VERIFICATIONS")
    print("==================================================")

    # 1. Haversine Distance Test
    # Pune (18.520430, 73.856744) to Mumbai (19.075984, 72.877656) is ~120 km
    dist = calculate_haversine_distance(18.520430, 73.856744, 19.075984, 72.877656)
    assert 110 < dist < 140, f"Distance calculation unexpected: {dist}"
    print(f"[OK] Haversine distance verified: Pune to Mumbai = {dist:.2f} km")

    # 2. Low Risk Scenario Test
    # Normal transfer: ₹1,500, same city (Pune), trusted device, UPI
    low_res = evaluate_transaction_risk(
        amount=1500,
        user_home_coords=(18.520430, 73.856744),
        current_coords=(18.520430, 73.856744),
        device_trusted=True,
        tx_type="UPI",
        recent_tx_count=0
    )
    assert low_res["risk_score"] < 0.30, f"Expected low risk, got {low_res['risk_score']}"
    assert low_res["required_auth_type"] == "PASSWORD_PIN", "Low risk must select PIN"
    print(f"[OK] Low Risk Tier: Score = {low_res['risk_score']}, Auth = {low_res['required_auth_type']}")

    # 3. Medium Risk Scenario Test
    # ₹60,000 transfer, moderate distance (Mumbai), trusted device, NEFT
    med_res = evaluate_transaction_risk(
        amount=60000,
        user_home_coords=(18.520430, 73.856744),
        current_coords=(19.075984, 72.877656),
        device_trusted=True,
        tx_type="NEFT",
        recent_tx_count=2
    )
    assert 0.30 <= med_res["risk_score"] < 0.60, f"Expected medium risk, got {med_res['risk_score']}"
    assert med_res["required_auth_type"] == "TOTP_OR_USSD", "Medium risk must select TOTP/USSD"
    print(f"[OK] Medium Risk Tier: Score = {med_res['risk_score']}, Auth = {med_res['required_auth_type']}")

    # 4. High Risk Scenario Test
    # High value: ₹125,000, distant city (Delhi), unrecognized device, RTGS, rapid tx
    high_res = evaluate_transaction_risk(
        amount=125000,
        user_home_coords=(18.520430, 73.856744),
        current_coords=(28.613939, 77.209021),
        device_trusted=False,
        tx_type="RTGS",
        recent_tx_count=4
    )
    assert high_res["risk_score"] >= 0.60, f"Expected high risk, got {high_res['risk_score']}"
    assert high_res["required_auth_type"] == "HARDWARE_TOKEN", "High risk must select Hardware Token"
    print(f"[OK] High Risk Tier: Score = {high_res['risk_score']}, Auth = {high_res['required_auth_type']}")

    # Compulsory 100,000 Rule Test (even with normal location, trusted device, UPI)
    threshold_res = evaluate_transaction_risk(
        amount=100000,
        user_home_coords=(18.520430, 73.856744),
        current_coords=(18.520430, 73.856744),
        device_trusted=True,
        tx_type="UPI",
        recent_tx_count=0
    )
    assert threshold_res["required_auth_type"] == "HARDWARE_TOKEN", "Amount >= 100000 must mandate Hardware Token"
    print(f"[OK] Compulsory 100k Rule Verified: Amount 100000 -> Auth = {threshold_res['required_auth_type']}")

    # 5. Multi-Layer Authentication Mechanism Verifications
    # PIN
    assert verify_transaction_pin("1234", "1234") is True
    assert verify_transaction_pin("9999", "1234") is False
    print("[OK] Password / PIN Verification verified")

    # TOTP
    secret = "JBSWY3DPEHPK3PXP"
    totp_code = generate_totp_code(secret)
    assert verify_totp_code(totp_code, secret) is True
    assert verify_totp_code("000000", secret) is False
    print(f"[OK] TOTP Verification verified (generated {totp_code})")

    # Hardware Token
    token_id = "HW-TOKEN-9081"
    hw_code = generate_hardware_token_code(token_id)
    assert verify_hardware_token_code(hw_code, token_id) is True
    assert verify_hardware_token_code("999999", token_id) is False
    print(f"[OK] Hardware Token Verification verified (generated {hw_code})")

    print("==================================================")
    print("ALL VERIFICATION TESTS PASSED SUCCESSFULLY!")
    print("==================================================")

if __name__ == "__main__":
    run_tests()
