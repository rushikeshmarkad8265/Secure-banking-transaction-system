# File: backend/config.py
# Purpose: Defines configuration variables and database connection settings for Flask.
# Description: Reads environment variables for MySQL, secret keys, and JWT settings across environments.

import os
from datetime import timedelta

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-bank-key-2026")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "jwt-secret-banking-risk-token")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)

    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "root")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "3308")
    DB_NAME = os.getenv("DB_NAME", "banking_system")

    SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
