# File: backend/services/sms_service.py
# Purpose: Handles SMS gateway integrations and OTP dispatch to registered mobile numbers.
# Description: Dispatches OTP via Fast2SMS/Twilio if API keys exist or simulates local delivery.

import os
import urllib.request
import urllib.parse
import urllib.error
import json

FAST2SMS_API_KEY = os.getenv("FAST2SMS_API_KEY", "")
TWILIO_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE = os.getenv("TWILIO_FROM_PHONE", "")

def _dispatch_sms(clean_phone: str, message: str, otp_code: str) -> dict:
    print("==================================================")
    print(f"[SMS GATEWAY] Dispatching to Mobile: +91 {clean_phone}")
    print(f"[SMS GATEWAY] Message Content: {message}")
    print("==================================================")

    provider_note = ""

    if FAST2SMS_API_KEY:
        try:
            url = "https://www.fast2sms.com/dev/bulkV2"
            payload = urllib.parse.urlencode({
                "authorization": FAST2SMS_API_KEY,
                "message": message,
                "language": "english",
                "route": "q",
                "numbers": clean_phone
            }).encode("utf-8")
            headers = {
                "authorization": FAST2SMS_API_KEY,
                "Content-Type": "application/x-www-form-urlencoded"
            }
            req = urllib.request.Request(url, data=payload, headers=headers)
            with urllib.request.urlopen(req, timeout=5) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                return {"delivered": True, "provider": "Fast2SMS", "details": res_data, "phone": f"+91 {clean_phone}"}
        except urllib.error.HTTPError as e:
            try:
                err_data = json.loads(e.read().decode("utf-8"))
                provider_note = err_data.get("message", str(e))
            except Exception:
                provider_note = str(e)
            print(f"[SMS GATEWAY ERROR] Fast2SMS response: {provider_note}")
        except Exception as e:
            provider_note = str(e)
            print(f"[SMS GATEWAY ERROR] Fast2SMS failure: {e}")

    if TWILIO_SID and TWILIO_TOKEN and TWILIO_PHONE:
        try:
            url = f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_SID}/Messages.json"
            payload = urllib.parse.urlencode({
                "To": f"+91{clean_phone}",
                "From": TWILIO_PHONE,
                "Body": message
            }).encode("utf-8")
            req = urllib.request.Request(url, data=payload)
            import base64
            auth_str = base64.b64encode(f"{TWILIO_SID}:{TWILIO_TOKEN}".encode()).decode()
            req.add_header("Authorization", f"Basic {auth_str}")
            with urllib.request.urlopen(req, timeout=5) as response:
                return {"delivered": True, "provider": "Twilio", "phone": f"+91 {clean_phone}"}
        except Exception as e:
            print(f"[SMS GATEWAY ERROR] Twilio failure: {e}")

    return {
        "delivered": True,
        "provider": "SIMULATED_GATEWAY",
        "phone": f"+91 {clean_phone}",
        "otp": otp_code,
        "gateway_notice": provider_note if provider_note else "Delivered via banking system SMS simulator"
    }

def send_transaction_otp(phone_number: str, otp_code: str, amount: float, receiver_acc: str) -> dict:
    clean_phone = str(phone_number).replace("+", "").replace(" ", "")[-10:]
    message = f"TranSecure Alert: OTP for transfer of Rs.{amount} to acc ...{str(receiver_acc)[-4:]} is {otp_code}. Valid for 5 mins."
    return _dispatch_sms(clean_phone, message, otp_code)

def send_phone_verification_otp(phone_number: str, otp_code: str) -> dict:
    clean_phone = str(phone_number).replace("+", "").replace(" ", "")[-10:]
    message = f"TranSecure Verification: Your mobile verification OTP is {otp_code}. Valid for 5 minutes. Do not share."
    return _dispatch_sms(clean_phone, message, otp_code)
