"""Shared configuration for the lab scripts.

Values come from environment variables, optionally loaded from leios-lab/.env
(copy .env.example and fill it in). Nothing secret belongs in the scripts themselves.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV_FILE)


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is not set. Add it to {ENV_FILE} (see .env.example).")
    return value


# Docker container running the Leios cardano-node (check with `docker ps`).
CONTAINER_ID = _required("LEIOS_CONTAINER_ID")

# Network magic passed to cardano-cli. 164 = Leios public prototype testnet.
NETWORK_MAGIC = int(os.getenv("LEIOS_NETWORK_MAGIC", "164"))

# cardano-cli era command group. The Leios testnet is in the Dijkstra era
# (see nodes/ouroboros-leios/site/docs/testnet); check `query tip` if this changes.
CLI_ERA = os.getenv("LEIOS_CLI_ERA", "dijkstra").strip()

# Telegram alerts (optional: monitor works without them, but cannot notify).
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
