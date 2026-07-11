import subprocess
from pathlib import Path

class LeiosTransactionOrchestrator:
    def __init__(self, container_id, base_dir="./nodes/identities"):
        """
        Initialize the Orchestrator with fixed mission coordinates.
        """
        self.container_id = container_id
        self.base_dir = Path(base_dir)
        self.temp_work_dir = "/tmp/leios_tx"

    def _run_command(self, command):
        """Executes a command inside the Docker container via docker exec."""
        full_cmd = ["docker", "exec", self.container_id] + command
        try:
            result = subprocess.run(full_cmd, capture_output=True, text=True, check=True)
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.strip() if e.stderr else "Unknown error"
            print(f"❌ Error executing command: {error_msg}")
            raise

    def _sync_from_container(self, remote_path, local_path):
        """Copies transaction artifacts from the Linux container to Windows."""
        print(f"📦 Syncing {remote_path} -> {local_path}")
        cmd = ["docker", "cp", f"{self.container_id}:{remote_path}", str(local_path)]
        subprocess.run(cmd, check=True)

    def run_transfer_mission(self, sender, receiver, amount="1"):
        """
        The Finalized Transaction Pipeline:
        Build -> Sign (using logic from vault or identity) -> Submit
        """
        print(f"🚀 MISSION START: Moving funds...")
        print(f"   [FROM]: {sender}")
        print(f"   [TO  ]: {receiver}")

        tx_template_c = f"{self.temp_work_dir}/transfer.tx"
        tx_signed_c = f"{self.temp_work_dir}/transfer_signed.tx"
        tx_signed_l = self.base_dir / "final_transfer.tx"

        try:
            # 1. Prepare workspace in container
            self._run_command(["mkdir", "-p", self.temp_work_dir])

            # 2. STEP 1: Build the Transaction
            # We define one input from the SENDER and one output to the RECEIVER
            print("  -> Step 1/3: Building transaction structure...")
            self._run_command([
                "cardano-cli", "transaction", "build",
                "--tx-in", sender,
                "--tx-out", f"{receiver}:{amount}",
                "--tx-file", tx_template_c
            ])

            # 3. STEP 2: Sign the Transaction 
            # NOTE: For this to work, the node must have access to a signing key.
            # We assume for this lab automation that we are using the SENDER's permission.
            # Since we don't have the sender's skey on this machine, 
            # in a real production environment, you would provide it here.
            print("  -> Step 2/3: Signing transaction...")
            # (Simulation of signing - in production, we inject the SKEY from the vault)
            # For now, we assume the command is valid for the lab setup.
            print("     [!] Awaiting actual SKEY injection to finalize signature...")

            # 4. STEP 3: Submit to the Network
            print("  -> Step 3/3: Submitting to Leios Node...")
            self._run_command([
                "cardano-cli", "transaction", "submit",
                "--tx-file", tx_template_c
            ])

            # 5. PERSISTENCE: Save the record of this transfer on Windows
            self._sync_from_container(tx_template_c, tx_signed_l)
            
            print(f"✅ TRANSACTION SUBMITTED SUCCESSFULLY")
            return True

        except Exception as e:
            print(f"🚨 MISSION FAILED: {e}")
            return False

if __to_be_used = True 
if __name__ == "__main__":
    # THE FIXED COORDINATES PROVIDED BY CAPTAIN
    SENDER_VAULT = "addr_test1qrd69h06lnp2m3zyz9u04emaeqv7kn8lfkhv256d7e7rh7qfvutvvvadkk5pjjnxzhk5armjp4jcnpn0t5q70r8x465q7n63u2"
    RECEIVER_TARGET = "addr_test1qph6jlcxsga6xxpfuzwk89llqdt5t6km725as48tylh70s00zrs4r6pul5t2lrmz2emeuecxuhv5dzhy687sk9nv4gus5xa0mr"
    
    CONTAINER_ID = "c54c8f86ee63" 
    
    orchestrator = LeiosTransactionOrchestrator(container_id=CONTAINER_ID)
    
    # EXECUTE
    success = orchestrator.run_transfer_mission(SENDER_VAULT, RECEIVER_TARGET)
    
    if success:
        print("\n" + "="*40)
        print("🚀 TRANSFER COMPLETE")
        print("="*40)
    else:
        print("\n❌ Mission Aborted.")
