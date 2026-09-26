# File: ml/train_model.py
# Purpose: Trains Random Forest risk classification model on the banking transaction dataset.
# Description: Loads 50,000 transaction records from database/transactions.csv and exports trained model.

import os
import shutil
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
import joblib

DATA_PATH = os.path.join(os.path.dirname(__file__), "../database/transactions.csv")
if not os.path.exists(DATA_PATH):
    DATA_PATH = "database/transactions.csv"

df = pd.read_csv(DATA_PATH)
X = df[["amount_anomaly", "location_anomaly", "device_anomaly", "transaction_risk", "frequency_anomaly"]]
y = df["risk_level"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

rf_model = RandomForestClassifier(n_estimators=100, max_depth=12, random_state=42)
rf_model.fit(X_train, y_train)

y_pred = rf_model.predict(X_test)
acc = accuracy_score(y_test, y_pred)
print(f"Random Forest Accuracy on transactions.csv: {acc * 100:.2f}%")
print(classification_report(y_test, y_pred))

model_out = os.path.join(os.path.dirname(__file__), "risk_model.joblib")
joblib.dump(rf_model, model_out)

backend_model_out = os.path.join(os.path.dirname(__file__), "../backend/risk_model.joblib")
shutil.copy(model_out, backend_model_out)
print("Model saved to ml/ and backend/ successfully.")
