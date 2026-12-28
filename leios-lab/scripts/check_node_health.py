import socket
import time
from datetime import datetime

def monitor_node(host='localhost', port=3010):
    """
    Monitors the availability of the Leios node by attempting 
    a socket connection to the specified host and port.
    """
    print(f"Starting health check for {host}:{port}...")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            # Generate current timestamp
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            try:
                # Attempt to create a connection with a timeout
                with socket.create_connection((host, port), timeout=5) as sock:
                    print(f"[{timestamp}] ✅ NODE IS REACHABLE")
            except ConnectionRefusedError:
                print(f"[{timestamp}] ❌ NODE IS UNREACHABLE")
            except Exception as e:
                # Handle other potential errors (e.g., timeout) without crashing the loop
                print(f"[{timestamp}] ⚠️ Error encountered: {e}")

            # Wait for 10 seconds before the next check
            time.sleep(10)
            
    except KeyboardInterrupt:
        print("\nMonitoring stopped by user.")

if __name__ == "__main__":
    monitor_node()
