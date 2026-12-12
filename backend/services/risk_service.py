# File: backend/services/risk_service.py
# Purpose: Calculates transaction feature anomalies, weighted risk score, and risk level.
# Description: Implements Haversine distance, RF feature importance weights (Eq. 5), and ML classification.

import math
import os
import joblib
import pandas as pd

MODEL_PATHS = [
    os.path.join(os.path.dirname(__file__), "../risk_model.joblib"),
    os.path.join(os.path.dirname(__file__), "../../ml/risk_model.joblib"),
    "risk_model.joblib"
]

rf_model = None
for path in MODEL_PATHS:
    if os.path.exists(path):
        try:
            rf_model = joblib.load(path)
            break
        except Exception:
            pass

def calculate_haversine_distance(lat1, lon1, lat2, lon2):
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (math.sin(delta_phi / 2.0) ** 2 +
         math.cos(phi1) * math.cos(phi2) * (math.sin(delta_lambda / 2.0) ** 2))
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return r * c

def evaluate_transaction_risk(amount, user_home_coords, current_coords, device_trusted, tx_type, recent_tx_count, daily_limit=10000.0):
    amount_val = float(amount)
    limit_val = float(daily_limit) if daily_limit and float(daily_limit) > 0 else 10000.0

    # 1. Amount Anomaly (A) - Configured limit serves as behavioral baseline from research paper
    if amount_val > 100000:
        a = 1.0
    elif amount_val > limit_val:
        excess_ratio = (amount_val - limit_val) / max(100000.0 - limit_val, 1.0)
        a = round(0.50 + (0.40 * min(excess_ratio, 1.0)), 4)
    else:
        a = round((amount_val / max(limit_val, 1.0)) * 0.25, 4)

    # 2. Location Deviation (L)
    dist_km = calculate_haversine_distance(
        user_home_coords[0], user_home_coords[1],
        current_coords[0], current_coords[1]
    )
    d_max = 1000.0
    l = min(dist_km / d_max, 1.0)

    # 3. Device Anomaly (D)
    if device_trusted is True:
        d = 0.0
    elif device_trusted is False:
        d = 0.5
    else:
        d = 1.0

    # 4. Transaction Type Risk (T)
    tx_type_map = {
        "UPI": 0.10,
        "INTERNAL": 0.15,
        "CARD": 0.30,
        "NEFT": 0.50,
        "RTGS": 0.80,
        "INTERNATIONAL": 0.90
    }
    t = tx_type_map.get(str(tx_type).upper(), 0.30)

    # 5. Frequency Anomaly (F)
    if recent_tx_count <= 1:
        f = 0.05
    elif recent_tx_count == 2:
        f = 0.25
    elif recent_tx_count == 3:
        f = 0.55
    else:
        f = 0.90

    # Weighted Risk Score (Eq. 5 from research paper)
    risk_score = round(
        (0.31 * a) +
        (0.24 * l) +
        (0.21 * d) +
        (0.14 * t) +
        (0.10 * f),
        4
    )

    if float(amount) > 100000 or risk_score >= 0.60:
        risk_level = "High"
        required_auth = "HARDWARE_TOKEN"
    elif risk_score < 0.30:
        risk_level = "Low"
        required_auth = "PASSWORD_PIN"
    else:
        risk_level = "Medium"
        required_auth = "TOTP_OR_USSD"

    ml_classified = risk_level
    if float(amount) > 100000:
        ml_classified = "High"
    elif rf_model is not None:
        try:
            feats = pd.DataFrame([{
                "amount_anomaly": a,
                "location_anomaly": l,
                "device_anomaly": d,
                "transaction_risk": t,
                "frequency_anomaly": f
            }])
            ml_classified = rf_model.predict(feats)[0]
        except Exception:
            ml_classified = risk_level

    return {
        "amount_anomaly": round(a, 2),
        "location_anomaly": round(l, 2),
        "device_anomaly": round(d, 2),
        "type_anomaly": round(t, 2),
        "frequency_anomaly": round(f, 2),
        "distance_km": round(dist_km, 2),
        "risk_score": float(risk_score),
        "risk_level": risk_level,
        "ml_classification": ml_classified,
        "required_auth_type": required_auth
    }
