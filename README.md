<!--
  Line 1: Production documentation and deployment guide for the Risk-Based Banking Application.
  Line 2: Outlines architecture, research paper equations, Docker execution steps, and testing scenarios.
  Line 3: Guides teammates and developers through full setup, machine learning evaluation, and verification.
-->

# 🏛️ TranSecure: Risk-Based Multi-Layer Authentication Banking System

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Backend-Flask%203.0-lightgrey.svg?logo=flask&logoColor=white)](https://palletsprojects.com/p/flask/)
[![Angular](https://img.shields.io/badge/Frontend-Angular%2019-red.svg?logo=angular&logoColor=white)](https://angular.dev/)
[![Docker](https://img.shields.io/badge/Container-Docker%20Compose-2496ED.svg?logo=docker&logoColor=white)](https://www.docker.com/)
[![MySQL](https://img.shields.io/badge/Database-MySQL%208.0-orange.svg?logo=mysql&logoColor=white)](https://www.mysql.com/)
[![ML](https://img.shields.io/badge/ML%20Model-Random%20Forest%20(95.95%25)-green.svg)](https://scikit-learn.org/)

---

## 📌 Executive Summary

Traditional digital banking authentication systems enforce static, one-size-fits-all verification (e.g., standard SMS OTP) across every transaction regardless of context. This creates excessive user friction for benign payments while offering inadequate protection against sophisticated cyber threats such as credential stuffing, SIM swapping, and unauthorized transfers.

**TranSecure** implements the research framework:
> **"Risk-Based Multi-Layer Authentication Framework for Secure Digital Banking Transactions"**  
> *Rushali Deshmukh, Rushikesh Markad, Devshree Bhagat, Omkar Dighe, Ajit Kate*  
> *Department of Computer Engineering, JSPM's Rajarshi Shahu College of Engineering, Pune*

The framework captures contextual and behavioral parameters in real time, evaluates an anomaly feature vector via a trained **Random Forest classifier**, computes a weighted risk score ($R$), and dynamically assigns the transaction to an adaptive authentication tier:
- **Low Risk:** Transaction Password / Security PIN
- **Medium Risk:** Google Authenticator (RFC 6238 TOTP) or USSD Push
- **High Risk (or Amount $\ge$ ₹100,000):** Compulsory Physical Hardware Token

---

## 🧠 Theoretical Model & Research Formulations

### 1. Contextual Feature Vector Representation
Each transaction request is structured as a 5-dimensional feature vector:
$$X = [A, L, D, T, F]$$

Where:
- **$A$ (Amount Anomaly):** Evaluated against the customer's configured daily transfer limit baseline ($0.0 \le A \le 1.0$). If transaction amount $\le$ daily limit, $A \le 0.25$. Exceeding the limit elevates $A \in [0.75, 1.0]$. Amounts $\ge$ ₹100,000 set $A = 1.0$.
- **$L$ (Location Deviation):** Computed using the spherical **Haversine Distance** between the customer's registered base location $(\phi_1, \lambda_1)$ and transaction origin $(\phi_2, \lambda_2)$:
  $$d = 2r \arcsin \sqrt{\sin^2\left(\frac{\phi_2 - \phi_1}{2}\right) + \cos\phi_1 \cos\phi_2 \sin^2\left(\frac{\lambda_2 - \lambda_1}{2}\right)}$$
  $$L = \min\left(\frac{d}{d_{\max}}, 1.0\right) \quad (\text{where } d_{\max} = 1000\text{ km})$$
- **$D$ (Device Anomaly):** $0.00$ for recognized trusted devices; $0.50$ for recognized untrusted devices; $1.00$ for new / unrecognized devices.
- **$T$ (Transaction Type Risk):** Reflects channel settlement finality:
  - `UPI`: $0.10$
  - `INTERNAL`: $0.15$
  - `CARD`: $0.30$
  - `NEFT`: $0.50$
  - `RTGS`: $0.80$
- **$F$ (Frequency Anomaly):** Velocity of transactions initiated within a rolling 60-minute window ($0.05$ to $0.90$).

---

### 2. Weighted Risk Score Formulation (Eq. 5)
Weights derived from Random Forest feature importance ranking (Table I of the research paper):
$$R = 0.31A + 0.24L + 0.21D + 0.14T + 0.10F$$

### 3. Adaptive Authentication Selection (Table II)
| Calculated Risk Score ($R$) | Risk Tier | Dynamic Authentication Mechanism |
| :--- | :--- | :--- |
| **$R < 0.30$** | **Low Risk** | 4-Digit Transaction Security PIN |
| **$0.30 \le R < 0.60$** | **Medium Risk** | **Mobile SMS OTP** (Primary for basic phones) / **Google Authenticator (TOTP)** |
| **$R \ge 0.60$** or **Amount $\ge$ ₹100,000** | **High Risk** | **Compulsory Hardware Token** (`HW-TOKEN-xxxx`) |

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    User["👤 Customer Initiates Transfer"] --> WebUI["Angular 19 SPA (Port 4200)"]
    WebUI -->|JWT + Anti-CSRF Headers| API["Flask REST API (Port 5000)"]
    
    subgraph RiskEngine ["🧠 Real-Time Risk Assessment Engine"]
        API --> Extractor["Context Extractor (Amount, Haversine Dist, Device, Type, Velocity)"]
        Extractor --> RF["Random Forest Model (95.95% Accuracy)"]
        Extractor --> Formula["Eq. 5 Score: R = 0.31A + 0.24L + 0.21D + 0.14T + 0.10F"]
    end
    
    Formula --> Decision{"Risk Level & Amount Check"}
    Decision -->|"R < 0.30"| PIN["Tier 1: PIN Verification"]
    Decision -->|"0.30 <= R < 0.60"| TOTP["Tier 2: Google Authenticator / USSD"]
    Decision -->|"R >= 0.60 OR Amount >= 100k"| HW["Tier 3: Hardware Token (Mandatory)"]
    
    PIN --> DB[("MySQL 8.0 Database (Port 3309)")]
    TOTP --> DB
    HW --> DB
    DB --> Exec["Funds Settlement & Audit Logging"]
```

---

## 🚀 Complete Step-by-Step Setup Guide

Follow these instructions to run the application from scratch in VS Code with Docker.

### Prerequisites
1. **Docker Desktop** installed and running on your system.
2. **VS Code** (or any preferred terminal).

---

### Step 1: Open the Project in VS Code
Open VS Code, press `Ctrl + ~` to open the integrated terminal, and navigate to the project directory:

```powershell
cd e:\final\RiskBankingApp
```

---

### Step 2: Launch All Services via Docker Compose
Build and run the entire containerized stack in detached mode:

```powershell
docker compose up -d --build
```

Docker Compose will automatically:
1. Start `risk-banking-mysql` on port `3309` (avoiding local 3306 conflicts) and create the `banking_system` schema.
2. Wait for MySQL healthcheck to pass.
3. Automatically load the 1,000 users, 1,000 accounts, 1,000 credentials, 1,000 devices, and 50,000 transactions.
4. Build and start `risk-banking-backend` (Flask + Scikit-Learn) on port `5000`.
5. Build and serve `risk-banking-frontend` (Angular 19 SPA via Nginx) on port `4200`.

---

### Step 3: Verify Running Containers
Run `docker ps` to verify that all 3 containers are healthy and running:

```powershell
docker ps
```

You should see:
- `risk-banking-frontend` (Port `4200:80`)
- `risk-banking-backend` (Port `5000:5000`)
- `risk-banking-mysql` (Port `3309:3306`)

---

### Step 4: Access the Application
Open your browser and navigate to:
👉 **[http://localhost:4200](http://localhost:4200)**

---

## 🔑 Demo Credentials & Accounts

The database contains pre-configured test profiles and 1,000 real dataset accounts:

| Username | Password | Full Name | Registered Mobile | Base City | Role / Testing Use |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`rahul`** | **`password123`** | **Rahul Sharma** | **`+91 8265082322`** | Pune | **Primary Demo User (All 3 Tiers)** |
| `user1` | `password123` | Rahul Sharma | `+91 8265082322` | Pune | Dataset User 1 |
| `user2` | `password123` | Priya Patel | `+91 9876543210` | Mumbai | Beneficiary Account Holder |

- **Rahul's Account Number:** `989311871518` (Pre-funded with testing balance ₹380,000.00)
- **Default Beneficiary Account:** `100120240002` (User 2)
- **Transaction PIN:** `1234`
- **Hardware Token ID:** `HW-TOKEN-9081`

---

## 🧪 Verification & Testing Scenarios

### Scenario 1: First-Time Login Onboarding
1. Sign in as `rahul` / `password123`.
2. **Step 1:** The system prompts to set a daily transfer limit. Enter a custom limit or click **Skip (Default ₹10,000)**.
3. **Step 2 (Device & Security Setup):**
   - **Option A (Smartphone):** Displays the **Google Authenticator QR code**. Scan with the phone app and enter the 6-digit rolling code.
   - **Option B (Feature Phone):** Choose "Feature Phone", enter a 10-digit mobile number (with strict validation), click **Send Verification OTP**, enter the received SMS code, and finalize registration.

---

### Scenario 2: Low-Risk Payment ($R < 0.30$)
1. Navigate to **Transfer** $\to$ click preset: **🟢 Low Risk (PIN)**.
2. Parameters: Amount = **₹1,200** ($\le$ daily limit), Channel = `UPI`, Geolocation = `Pune (Home)`, Device = `Rahul Windows Laptop (Trusted)`.
3. Click **Assess Risk & Transfer Funds**.
4. **Result:** Low Risk detected $\to$ Prompts for **4-Digit Transaction PIN** (`1234`). Enter `1234` to complete.

---

### Scenario 3: Medium-Risk Payment ($0.30 \le R < 0.60$)
1. Click preset: **🟡 Medium Risk (SMS OTP / TOTP)**.
2. Parameters: Amount = **₹45,000** (exceeds ₹10,000 daily limit $\to$ flags Amount Anomaly $A \approx 0.85$), Channel = `NEFT`, Geolocation = `Mumbai` (~120 km deviation).
3. Click **Assess Risk & Transfer Funds**.
4. **Result:** The system triggers **Tier 2 Multi-Factor Verification**:
   - **Mobile SMS OTP:** Default option for basic phones. Enter the 6-digit OTP dispatched to your registered mobile number and click **Verify & Authorize Transaction**.
   - **Google Authenticator:** Enter the rolling 6-digit TOTP code if using a smartphone.
   - Click **Verify & Authorize Transaction** $\to$ Transaction approved and balance deducted!

---

### Scenario 4: High-Value Transfer ($\ge$ ₹100,000)
1. Click preset: **🔴 High Risk (Hardware Token)** or manually enter Amount = **₹120,000**.
2. Click **Assess Risk & Transfer Funds**.
3. **Result:** Any transaction $\ge$ ₹100,000 automatically triggers **Compulsory Physical Hardware Token** verification (`HW-TOKEN-9081`).

---

### Scenario 5: Brute-Force & Security Protection
1. Enter an incorrect verification code **3 consecutive times**.
2. **Result:** The system terminates the pending transaction session (`status = FAILED`), returns **HTTP 403 Forbidden**, and automatically logs a high-severity `BRUTE_FORCE_PREVENTION` incident in the customer's `security_alerts` table.

---

## 🔒 Security Hardening Highlights

- **Standard RFC 6238 TOTP:** Pure HMAC-SHA1 client-server secret matching without relying on external cloud endpoints.
- **Session Expiration:** Transfer authentication tokens strictly expire after **5 minutes**.
- **Anti-Replay & CSRF Protection:** Outgoing Angular requests enforce `X-Requested-With: XMLHttpRequest` and dynamic timestamps `X-Request-Timestamp`.
- **HTTP Security Headers:**
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `X-XSS-Protection: 1; mode=block`
  - `Referrer-Policy: strict-origin-when-cross-origin`

---

## 📁 Project Directory Structure

```text
RiskBankingApp/
├── backend/
│   ├── models/
│   │   └── db_models.py          # SQLAlchemy models (User, Account, Credential, Transaction, etc.)
│   ├── routes/
│   │   ├── auth_routes.py        # Login & JWT token issuance
│   │   ├── banking_routes.py     # Dashboard, limit management, transfer initiation
│   │   └── verification_routes.py# Multi-layer code validation, TOTP QR setup & brute-force limits
│   ├── services/
│   │   ├── auth_service.py       # bcrypt hashing, pyotp TOTP & hardware token algorithms
│   │   ├── banking_service.py    # Atomic fund execution & audit trail logging
│   │   ├── risk_service.py       # Haversine distance, Eq. 5 weights, and RF model inference
│   │   └── sms_service.py        # OTP dispatch simulation to +91 8265082322
│   ├── app.py                    # Flask application entrypoint & security middleware
│   ├── Dockerfile                # Backend container specification
│   ├── requirements.txt          # Python dependencies
│   └── risk_model.joblib         # Serialized Random Forest classifier
├── frontend/
│   ├── src/app/
│   │   ├── components/
│   │   │   ├── dashboard/        # Customer balance, limits, and onboarding modal
│   │   │   ├── history/          # Audit trail table & security alerts
│   │   │   ├── login/            # Authentication form & clean state reset
│   │   │   ├── transfer/         # Transfer form with preset contextual simulators
│   │   │   └── verification-modal# Dynamic PIN / Google Authenticator / Hardware Token dialog
│   │   ├── guards/
│   │   │   └── auth.guard.ts     # Route protection guard redirecting unauthorized users
│   │   ├── services/
│   │   │   ├── api.service.ts    # HTTP client with anti-tampering headers
│   │   │   └── auth.service.ts   # JWT session & active user signal management
│   │   ├── app.component.html    # Navbar shell displaying links only when authenticated
│   │   └── app.routes.ts         # Client-side routing configuration
│   ├── Dockerfile                # Multi-stage Angular build + Nginx runtime container
│   └── package.json              # Angular 19 dependencies & scripts
├── database/
│   ├── users.csv                 # 1,000 customer records
│   ├── accounts.csv              # 1,000 bank accounts
│   ├── credentials.csv           # 1,001 online credentials
│   ├── devices.csv               # 1,000 registered devices
│   ├── atm_cards.csv             # 1,000 ATM cards
│   ├── transactions.csv          # 50,000 historical banking transactions
│   └── seed_from_csv.py          # Automated batch importer populating MySQL
├── ml/
│   ├── train_model.py            # Random Forest training script on transactions.csv
│   └── risk_model.joblib         # Model artifact (95.95% accuracy)
├── .gitignore                    # Git ignore file for node_modules, cache, and secrets
├── docker-compose.yml            # Multi-container orchestration (MySQL, Flask, Angular)
└── README.md                     # Project documentation
```

---

## 🛑 How to Stop the Project

To stop all services cleanly without losing database records:

```powershell
docker compose stop
```

To stop and remove containers and network:

```powershell
docker compose down
```

---

## 👥 Contributors & Credits
- **Research Paper Reference:** *Rushali Deshmukh, Rushikesh Markad, Devshree Bhagat, Omkar Dighe, Ajit Kate (JSPM's RSCOE Pune)*
- **Implementation:** Risk-Based Multi-Layer Authentication Banking System
