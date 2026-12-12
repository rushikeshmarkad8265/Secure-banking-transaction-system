import os
import sys
import time
import hashlib

# Ensure backend modules can be imported
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))
from services.auth_service import verify_hardware_token_code, generate_hardware_token_code

def main():
    print("=" * 65)
    print("      TranSecure ESP32-C3 Hardware Token Live Test")
    print("=" * 65)

    # Allow custom token ID or default
    default_id = "HW-TOKEN-9081"
    token_id = input(f">> Enter Token ID (Press Enter for default '{default_id}'): ").strip()
    if not token_id:
        token_id = default_id

    now = int(time.time())
    
    print("-" * 65)
    print(f"[*] Target Token ID         : {token_id}")
    print(f"[*] Server UTC Timestamp    : {now} ({time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime(now))})")
    
    # 30-second window code
    slot_30 = now // 30
    rem_30 = 30 - (now % 30)
    code_30 = generate_hardware_token_code(token_id, time_step=30)
    
    # 60-second window code
    slot_60 = now // 60
    rem_60 = 60 - (now % 60)
    code_60 = generate_hardware_token_code(token_id, time_step=60)
    
    print(f"[*] Expected Code (30s Step): {code_30}  [Slot: {slot_30}, {rem_30}s remaining]")
    print(f"[*] Expected Code (60s Step): {code_60}  [Slot: {slot_60}, {rem_60}s remaining]")
    print("-" * 65)

    user_code = input(">> Enter the 6-digit code shown on your ESP32 OLED: ").strip()

    if not user_code:
        print("[!] No code entered.")
        return

    # Check 30s step
    is_valid_30 = verify_hardware_token_code(user_code, token_id, time_step=30)
    # Check 60s step
    is_valid_60 = verify_hardware_token_code(user_code, token_id, time_step=60)

    print("\n" + "=" * 65)
    if is_valid_30 or is_valid_60:
        matched_step = "30 seconds" if is_valid_30 else "60 seconds"
        print(f" [SUCCESS] TOKEN VERIFIED! Code '{user_code}' is VALID!")
        print(f" Algorithm matched with {matched_step} time-step window.")
        print(" Your ESP32-C3 hardware token is fully synchronized with TranSecure!")
    else:
        print(f" [FAILED] Code '{user_code}' could NOT be validated for Token ID '{token_id}'.")
        print("-" * 65)
        print(" Active Server Reference Codes:")
        print(f"   30s window (offset -1, 0, +1):")
        for off in [-1, 0, 1]:
            s = slot_30 + off
            raw = f"{token_id}-{s}".encode()
            dig = hashlib.sha256(raw).hexdigest()
            print(f"     offset {off:+d}: {(int(dig[:8], 16) % 1000000):06d}")
        print(f"   60s window (offset -1, 0, +1):")
        for off in [-1, 0, 1]:
            s = slot_60 + off
            raw = f"{token_id}-{s}".encode()
            dig = hashlib.sha256(raw).hexdigest()
            print(f"     offset {off:+d}: {(int(dig[:8], 16) % 1000000):06d}")
        print("\n Troubleshooting Checklist:")
        print("   1. What is TOKEN_ID set to in your Arduino sketch?")
        print("      (Make sure it matches what you entered above).")
        print("   2. Did Wi-Fi connect successfully? (Look at Arduino Serial Monitor / OLED)")
        print("   3. Did NTP sync? If OLED says 'Clock not synced', time is still 1970.")
    print("=" * 65)

if __name__ == "__main__":
    main()
