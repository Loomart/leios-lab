import subprocess
import json
import sys
import requests  # New dependency for Telegram API

from config import CONTAINER_ID, TELEGRAM_TOKEN, TELEGRAM_CHAT_ID


def send_telegram(text):
    """Send a Telegram message. A failed send is logged and never stops the monitor."""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": text}, timeout=10)
    except requests.RequestException as e:
        print(f"⚠️ Telegram Alert Failed: {e}")


def monitor_logs():
    print(f"🚀 Leios Hunter Monitor Started!")
    print(f"📡 Targeting Container: {CONTAINER_ID}")
    print("-" * 60)

    cmd = ["docker", "logs", "-f", CONTAINER_ID]

    try:
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

        for line in iter(process.stdout.readline, ''):
            line = line.strip()
            if not line:
                continue

            # 1. Handle Error Events (High Priority)
            is_error = "error" in line.lower() or "ERROR" in line
            
            if is_error:
                # Clean the error to prevent massive dumps from breaking Telegram
                clean_err = line[:500].replace('\n', ' ')
                console_msg = f"❌ [ERROR] {clean_err}..."
                print(f"\033[91m{console_msg}\033[0m")
                
                send_telegram(f"🚨 LEIOS ERROR: {clean_err}")

            # 2. Handle Block/Pulse Events (The "Alpha")
            else:
                try:
                    data = json.loads(line)
                    event_type = ""
                    if "data" in data and isinstance(data["data"], dict):
                        event_type = data["data"].get("kind", "")
                    elif "msg" in data and isinstance(data["msg"], dict):
                        event_type = data["msg"].get("kind", "")

                    if event_type == "MsgLeiosBlock":
                        print(f"\033[94m📦 [BLOCK RECEIVED]\033[0m")
                        send_telegram("📦 New Block on Leios!")

                    elif event_type == "LeiosBlockForged":
                        print(f"\033[92m🔥 [BLOCK FORGED]\033[0m")
                        send_telegram("🔥 Block Forged on Leios!")

                except json.JSONDecodeError:
                    # Not JSON, just a standard log line (the heartbeat)
                    sys.stdout.write(".")
                    sys.stdout.flush()

        # If the process ends naturally
        process.wait()

    except KeyboardInterrupt:
        print("\n\n🛑 Monitor stopped by user.")
    except Exception as e:
        print(f"\n\n💥 Monitor crashed with error: {e}")

if __name__ == "__main__":
    # Pre-flight check
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("❌ ERROR: Set TELEGRAM_TOKEN and TELEGRAM_CHAT_ID in leios-lab/.env")
        sys.exit(1)
    monitor_logs()