"""Send a simple ADA payment on the Leios testnet from a lab identity.

Flow (mirrors nodes/ouroboros-leios/site/docs/testnet/register-stake-pool.md):
  1. query the sender's UTxO        (cardano-cli <era> query utxo)
  2. build the transaction          (cardano-cli <era> transaction build)
  3. sign with the sender's key     (cardano-cli <era> transaction sign)
  4. submit to the node             (cardano-cli <era> transaction submit)

All cardano-cli calls run inside the Docker container that hosts the node.
The signing key is copied from the host identity folder into the container first.

Usage (from leios-lab/):
  python3 scripts/tx_orchestrator.py --from test_user_1 --to <addr_test1...> --ada 1
  python3 scripts/tx_orchestrator.py ... --dry-run   # query + print commands, submit nothing
"""
import argparse
import json
import subprocess
from pathlib import Path

from config import CONTAINER_ID, NETWORK_MAGIC, CLI_ERA

IDENTITIES_DIR = Path("nodes/identities")
WORK_DIR = "/tmp/leios_tx"
LOVELACE_PER_ADA = 1_000_000


class LeiosTransactionOrchestrator:
    def __init__(self, container_id, identities_dir=IDENTITIES_DIR, era=CLI_ERA, magic=NETWORK_MAGIC):
        self.container_id = container_id
        self.identities_dir = Path(identities_dir)
        self.era = era
        self.magic = str(magic)

    def _cli(self, *args):
        """Argument list for a cardano-cli call in the configured era."""
        return ["cardano-cli", self.era, *args]

    def _docker(self, *args, capture=False):
        cmd = ["docker", "exec", self.container_id, *args]
        return subprocess.run(cmd, capture_output=capture, text=True, check=True)

    def _exec(self, *args):
        """Run a command in the container and return its stdout."""
        result = self._docker(*args, capture=True)
        return result.stdout.strip()

    def find_utxos(self, address):
        """Return {"txhash#ix": lovelace} for an address, parsed from JSON output."""
        raw = self._exec(*self._cli(
            "query", "utxo", "--address", address,
            "--testnet-magic", self.magic, "--output-json",
        ))
        data = json.loads(raw)
        return {ref: int(info["value"]["lovelace"]) for ref, info in data.items()}

    def run_payment(self, sender_name, receiver, ada, dry_run=False):
        lovelace = round(ada * LOVELACE_PER_ADA)
        skey_host = self.identities_dir / f"{sender_name}_skey.json"
        sender_addr = (self.identities_dir / f"{sender_name}.addr").read_text().strip()

        if not skey_host.exists():
            raise FileNotFoundError(f"Missing signing key: {skey_host}")

        print(f"Sender:   {sender_name} ({sender_addr})")
        print(f"Receiver: {receiver}")
        print(f"Amount:   {ada} ADA ({lovelace} lovelace), era={self.era}, magic={self.magic}")

        print("Step 0: querying UTxOs...")
        utxos = self.find_utxos(sender_addr)
        if not utxos:
            raise RuntimeError("No UTxOs at sender address. Fund it from the faucet first.")
        # Use the largest UTxO; `build` balances fee and change from it.
        tx_in, funds = max(utxos.items(), key=lambda kv: kv[1])
        print(f"  using {tx_in} ({funds} lovelace)")
        if funds <= lovelace:
            raise RuntimeError(f"UTxO too small for {lovelace} lovelace plus fees.")

        self._exec("mkdir", "-p", WORK_DIR)
        body_c = f"{WORK_DIR}/payment.raw"
        signed_c = f"{WORK_DIR}/payment.signed"
        skey_c = f"{WORK_DIR}/{sender_name}_skey.json"

        build_cmd = self._cli(
            "transaction", "build",
            "--tx-in", tx_in,
            "--tx-out", f"{receiver}+{lovelace}",   # ADDR+LOVELACE, per upstream docs
            "--change-address", sender_addr,
            "--testnet-magic", self.magic,
            "--out-file", body_c,
        )
        sign_cmd = self._cli(
            "transaction", "sign",
            "--tx-body-file", body_c,
            "--signing-key-file", skey_c,
            "--testnet-magic", self.magic,
            "--out-file", signed_c,
        )
        submit_cmd = self._cli(
            "transaction", "submit",
            "--tx-file", signed_c,
            "--testnet-magic", self.magic,
        )

        if dry_run:
            print("Dry run. Would run:")
            for cmd in (build_cmd, sign_cmd, submit_cmd):
                print("  docker exec", self.container_id, " ".join(cmd))
            return None

        print("Step 1: copying signing key into container...")
        subprocess.run(
            ["docker", "cp", str(skey_host), f"{self.container_id}:{skey_c}"], check=True
        )

        print("Step 2: building transaction...")
        self._docker(*build_cmd)
        print("Step 3: signing transaction...")
        self._docker(*sign_cmd)
        print("Step 4: submitting transaction...")
        self._docker(*submit_cmd)

        signed_local = self.identities_dir / f"{sender_name}_payment.signed"
        subprocess.run(
            ["docker", "cp", f"{self.container_id}:{signed_c}", str(signed_local)], check=True
        )
        print(f"Submitted. Signed copy saved to {signed_local}")
        return signed_local


def main():
    parser = argparse.ArgumentParser(description="Send ADA on the Leios testnet.")
    parser.add_argument("--from", dest="sender", required=True,
                        help="identity name in nodes/identities (e.g. test_user_1)")
    parser.add_argument("--to", dest="receiver", required=True, help="receiver address")
    parser.add_argument("--ada", type=float, required=True, help="amount in ADA")
    parser.add_argument("--identities-dir", default=str(IDENTITIES_DIR),
                        help="folder with <name>_skey.json and <name>.addr")
    parser.add_argument("--dry-run", action="store_true",
                        help="query UTxOs and print the commands without submitting")
    args = parser.parse_args()

    orchestrator = LeiosTransactionOrchestrator(
        container_id=CONTAINER_ID, identities_dir=args.identities_dir
    )
    try:
        orchestrator.run_payment(args.sender, args.receiver, args.ada, dry_run=args.dry_run)
    except (subprocess.CalledProcessError, RuntimeError, FileNotFoundError, ValueError) as e:
        print(f"MISSION FAILED: {e}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
