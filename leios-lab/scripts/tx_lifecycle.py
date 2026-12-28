import subprocess
import datetime

from config import CONTAINER_ID, NETWORK_MAGIC


def main():
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    tx_filename = f"test_tx_{timestamp}.tx"
    
    print(f"🚀 Starting Transaction Lifecycle Test: {timestamp}")
    print("-" * 60)

    # STEP 1: CREATE THE TRANSACTION INSIDE THE CONTAINER
    print(f"📦 [STEP 1] Instructing Node to build transaction: {tx_filename}")
    
    create_sim_cmd = [
        "sh", "-c", 
        f"echo 'dummy-tx-content-{timestamp}' > /tmp/{tx_filename}"
    ]

    try:
        # This part just writes a file, no network handshake needed.
        subprocess.run(["docker", "exec", CONTAINER_ID] + create_sim_cmd, check=True)
        print(f"✅ Transaction stub created inside container as /tmp/{tx_filename}")

        # STEP 2: THE INJECTION (The part that matters!)
        print(f"\n🚀 [STEP 2] Injecting transaction into the Leios Network...")
        
        # --- THE CRITICAL FIX IS HERE ---
        # We MUST add '--testnet-magic' so the Client and Server agree on the protocol.
        inject_cmd = [
            "docker", "exec", CONTAINER_ID, 
            "cardano-cli", "transaction", "submit", 
            "--testnet-magic", str(NETWORK_MAGIC),  # <--- Fixes the Handshake Error!
            "--tx-file", f"/tmp/{tx_filename}"
        ]
        
        # Execute the command
        result = subprocess.run(inject_cmd, capture_output=True, text=True)

        # Check if the node rejected the content (which is expected for a dummy file)
        if "ERROR" in result.stderr or "error" in result.stdout.lower():
            print("⚠️  Submission attempted. The node rejected the 'dummy' data (as expected).")
            # If we see Handshake error, it means our fix failed. 
            # If we see "invalid tx", then the handshake worked!
            if "HandshakeError" in result.stderr:
                print(f"❌ CRITICAL: Still having a Network Magic mismatch!")
            else:
                print(f"   Node Response: {result.stderr.strip() if result.stderr else result.stdout.strip()}")
        else:
            print("🎉 SUCCESS! A valid transaction was accepted by the protocol!")

    except Exception as e:
        print(f"❌ Lifecycle failed: {e}")

    print("-" * 60)
    print("🏁 Lifecycle test complete.")

if __name__ == "__main__":
    main()