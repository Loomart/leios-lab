import socket
import time
import random
import datetime

# --- CONFIGURATION ---
TARGET_HOST = "127.0.0.1"
TARGET_PORT = 3010
SPAM_INTERVAL = 2.0  # Seconds between "probes"
# ---------------------

def generate_fake_payload():
    """Generates a random payload that looks somewhat like a protocol request."""
    actions = ["BlockRequest", "ChainSync", "PeerDiscovery", "FetchBlock"]
    action = random.choice(actions)
    block_id = random.randint(1000000, 9999999)
    
    # This mimics the structure seen in your logs: 'kind':'MsgLeiosBlockRequest'
    payload = f'{{"action":"{action}", "id":{block_id}, "timestamp":"{datetime.datetime.now()}"}}'
    return payload

def run_spammer():
    print(f"🚀 Leios Traffic Generator Started!")
    print(f"📡 Targeting: {TARGET_HOST}:{TARGET_PORT}")
    print(f"🔄 Interval: {SPAM_INTERVAL}s")
    print("Press Ctrl+C to stop the simulation.")
    print("-" * 60)

    count = 0
    while True:
        try:
            # Create a socket connection
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(1.0) # Don't wait forever if the node is busy
                s.connect((TARGET_HOST, TARGET_PORT))
                
                # Generate and send payload
                payload = generate_fake_payload()
                s.sendall(payload.encode('utf_8'))
                
                count += 1
                timestamp = datetime.datetime.now().strftime("%H:%M:%S")
                print(f"[{timestamp}] 📤 Sent {count} probes: {payload[:50]}...")

            time.sleep(SPAM_INTERVAL)

        except ConnectionRefusedError:
            print("❌ Error: Node is not reachable on port 3010. Is the Docker container running?")
            break
        except Exception as e:
            print(f"⚠️ Unexpected error: {e}")
            time.sleep(5)

if __name__ == "__main__":
    run_spammer()
