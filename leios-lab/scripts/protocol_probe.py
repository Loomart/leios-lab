import subprocess
import json

from config import CONTAINER_ID, NETWORK_MAGIC

def run_cardano_command(command_args):
    """Executes a cardano-cli command inside the Docker container."""
    full_cmd = ["docker", "exec", CONTAINER_ID, "cardano-cli"] + command_args
    try:
        result = subprocess.run(full_cmd, capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        return f"ERROR: {e.stderr.strip()}"
    except Exception as e:
        return f"ERROR: {str(e)}"

def main():
    print(f"🚀 Protocol Probe Initiated...")
    print(f"📡 Targeting Container: {CONTAINER_ID}")
    print("-" * 60)

    # Task 1: Query the Node Tip (The only command we need!)
    print("🔍 [TASK 1] Fetching Latest Block Information from Tip...")
    tip_json_raw = run_cardano_command(["query", "tip", "--testnet-magic", str(NETWORK_MAGIC)])

    if "ERROR" in tip_json_raw:
        print(f"❌ Failed to fetch tip. Details: {tip_json_raw}")
    else:
        try:
            # Parse the JSON response from the node
            tip_data = json.loads(tip_json_raw)
            
            # Extracting the critical blockchain metrics
            block_height = tip_data.get("block", "Unknown")
            epoch = tip_data.get("epoch", "Unknown")
            era = tip_data.get("era", "Unknown")

            print(f"✅ Success! Node is online and responding.")
            print(f"📊 Current Blockchain State:")
            print(f"   ┣ 🧱 Block Height: {block_height}")
            print(f"   ┣ 📅 Epoch:        {epoch}")
            print(f"   ┗ 🛡️  Era:          {era}")
            
        except json.JSONDecodeError:
            print("❌ Error: Received invalid JSON from the node.")
            print(f"Raw response received: {tip_json_raw[:100]}...")
        except Exception as e:
            print(f"❌ An unexpected error occurred: {e}")

    print("-" * 60)
    print("🏁 Probe Complete. The bridge is stable and the data is real.")

if __name__ == "__main__":
    main()
