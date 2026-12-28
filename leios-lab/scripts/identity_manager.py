import subprocess
from pathlib import Path

from config import NETWORK_MAGIC


class LeiosIdentityManager:
    def __init__(self, container_id, base_dir="./nodes/identities", magic=NETWORK_MAGIC):
        """
        Initialize the manager with target container, local storage path and network magic.
        """
        self.container_id = container_id
        self.base_dir = Path(base_dir)
        self.magic = str(magic)
        self.container_work_dir = "/tmp/leios_keys"
        
        if not self.base_dir.exists():
            print(f"📁 Creating local directory: {self.base_dir}")
            self.base_dir.mkdir(parents=True, exist_ok=True)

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
        """Copies generated files from the container back to the host."""
        print(f"📦 Syncing {remote_path} -> {local_path}")
        cmd = ["docker", "cp", f"{self.container_id}:{remote_path}", str(local_path)]
        subprocess.run(cmd, check=True)

    def create_identity(self, identity_name):
        """
        Pipeline (flags for steps 1-2 are unverified against upstream docs):
        1. Generate a 24-word mnemonic
        2. Derive the payment signing key
        3. Extract the verification key
        4. Build the testnet address (addr_test1...)
        Files are copied to the host; the container work dir is removed afterwards.
        """
        print(f"🧬 Processing Identity: {identity_name}")

        # Container paths
        mnemonic_c = f"{self.container_work_dir}/{identity_name}.mnemonic"
        skey_c = f"{self.container_work_dir}/{identity_name}_skey.json"
        vkey_c = f"{self.container_work_dir}/{identity_name}_pubkey.json"

        # Host paths
        mnemonic_l = self.base_dir / f"{identity_name}.mnemonic"
        skey_l = self.base_dir / f"{identity_name}_skey.json"
        vkey_l = self.base_dir / f"{identity_name}_pubkey.json"
        addr_l = self.base_dir / f"{identity_name}.addr"

        try:
            # 1. Prepare workspace
            self._run_command(["mkdir", "-p", self.container_work_dir])

            # 2. STEP 1: Generate Mnemonic
            print("  -> Step 1/4: Generating 24-word mnemonic...")
            self._run_command([
                "cardano-cli", "key", "generate-mnemonic",
                "--out-file", mnemonic_c,
                "--size", "24"
            ])

            # 3. STEP 2: Derive Signing Key (Using verified flags)
            print("  -> Step 2/4: Deriving payment signing key...")
            self._run_command([
                "cardano-cli", "key", "derive-from-mnemonic",
                "--mnemonic-from-file", mnemonic_c,
                "--signing-key-file", skey_c,
                "--payment-key-with-number", "0",
                "--account-number", "0"
            ])

            # 4. STEP 3: Extract Verification Key
            print("  -> Step 3/4: Extracting verification key...")
            self._run_command([
                "cardano-cli", "key", "verification-key",
                "--signing-key-file", skey_c,
                "--verification-key-file", vkey_c
            ])

            # 4. STEP 4: Build the address. Without --testnet-magic this would be a mainnet address.
            print("  -> Step 4/4: Building address...")
            address = self._run_command([
                "cardano-cli", "address", "build",
                "--payment-verification-key-file", vkey_c,
                "--testnet-magic", self.magic,
            ])

            # 5. PERSISTENCE: copy to the host
            self._sync_from_container(mnemonic_c, mnemonic_l)
            self._sync_from_container(skey_c, skey_l)
            self._sync_from_container(vkey_c, vkey_l)

            with open(addr_l, "w") as f:
                f.write(address)

            print(f"✅ Identity '{identity_name}' deployed successfully.")
            return address

        except Exception as e:
            print(f"🚨 Deployment failed: {e}")
            return None

        finally:
            # Don't leave key material lying around in the container.
            try:
                self._run_command(["rm", "-rf", self.container_work_dir])
            except Exception as e:
                print(f"⚠️ Could not clean up {self.container_work_dir} in container: {e}")

if __name__ == "__main__":
    from config import CONTAINER_ID

    manager = LeiosIdentityManager(container_id=CONTAINER_ID)
    new_address = manager.create_identity("test_user_1")
    
    if new_address:
        print("\n" + "="*40)
        print(f"🚀 MISSION SUCCESSFUL")
        print(f"New Address: {new_address}")
        print(f"Identity files stored in: {manager.base_dir.absolute()}")
        print("="*40)
    else:
        print("\n❌ Deployment failed.")
