# File: backend/app.py
# Purpose: Main entry point for the Flask backend application.
# Description: Initializes Flask, database connection, JWT, CORS, and registers all API blueprints.

import os
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from config import Config
from models.db_models import db, User, OnlineBankingCredential, Account, Device
from routes.auth_routes import auth_bp
from routes.banking_routes import banking_bp
from routes.verification_routes import verification_bp

app = Flask(__name__)
app.config.from_object(Config)

CORS(app, resources={r"/api/*": {"origins": "*"}})
jwt = JWTManager(app)
db.init_app(app)

app.register_blueprint(auth_bp)
app.register_blueprint(banking_bp)
app.register_blueprint(verification_bp)

@app.after_request
def apply_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

@app.route("/")
def index():
    return jsonify({
        "status": "online",
        "service": "Risk-Based Multi-Layer Authentication Banking API",
        "version": "1.0.0"
    })

@app.route("/api/health")
def health():
    return jsonify({"status": "healthy", "database": "connected"})

def init_db():
    with app.app_context():
        try:
            db.create_all()
            from sqlalchemy import text
            col_check = db.session.execute(
                text("SHOW COLUMNS FROM online_banking_credentials LIKE 'is_pin_set'")
            ).fetchone()
            if not col_check:
                db.session.execute(
                    text("ALTER TABLE online_banking_credentials ADD COLUMN is_pin_set BOOLEAN NOT NULL DEFAULT FALSE")
                )
                db.session.commit()
            if not User.query.first():
                import subprocess
                print("Database tables empty. Seeding initial data from CSV...")
                seed_script = os.path.join(os.path.dirname(__file__), "database/seed_from_csv.py")
                if not os.path.exists(seed_script):
                    seed_script = os.path.join(os.path.dirname(__file__), "../database/seed_from_csv.py")
                if os.path.exists(seed_script):
                    subprocess.run(["python", seed_script], check=False)
        except Exception as e:
            print(f"Database connection waiting or initialized: {e}")

if __name__ == "__main__":
    init_db()
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
