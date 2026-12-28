# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

`leios_lab` is a git repo holding a set of ad-hoc Python/Bash helper scripts for driving a Leios-enabled `cardano-node` running in Docker (Cardano Leios testnet/devnet work). The actual lab code is in `leios-lab/`. `leios-lab/nodes/ouroboros-leios/` is a nested clone of IntersectMBO's `ouroboros-leios` repo with its own `.git`, its own README, and its own `CLAUDE.md` in `ui/` — treat it as a vendored upstream, not as lab code.

The top-level `README.md` is largely template text. It describes `agents/`, `core/`, `tools/`, `main.py`, `tests/` and `pytest`, none of which exist. Don't trust it for structure or commands.

## Commands

All scripts use relative paths (`./nodes/identities`, `./logs`, etc.), so run them from `leios-lab/`. Configuration comes from `leios-lab/.env` (copy `.env.example`; it must set `LEIOS_CONTAINER_ID`). Never put tokens or container IDs in code.

```bash
cd leios-lab
cp .env.example .env   # then fill in LEIOS_CONTAINER_ID (and Telegram vars if using the monitor)

# Create the workspace dirs (nodes/, scripts/, configs/, logs/) and a venv installing requirements.txt
python3 setup_workspace.py

# Check that git, docker and python3 are installed
bash scripts/check_env.sh

# Run any helper
python3 scripts/check_node_health.py      # TCP reachability of localhost:3010, every 10s
python3 scripts/protocol_probe.py         # docker exec ... cardano-cli query tip
python3 scripts/identity_manager.py       # create test_user_1 keys inside the container
python3 scripts/tx_orchestrator.py --from test_user_1 --to <addr_test1...> --ada 1 --identities-dir scripts/nodes/identities --dry-run
                                          # UTxO query + print build/sign/submit; drop --dry-run to submit
python3 scripts/tx_lifecycle.py           # submits a dummy file to check the handshake
python3 scripts/leios_monitor.py          # tails `docker logs -f` and sends Telegram alerts
python3 scripts/leios_spammer.py          # sends fake JSON probes to 127.0.0.1:3010
```

- There is no test suite, linter, or build step for the lab scripts. `requirements.txt` lists `docker`, `requests`, `python-dotenv`; the scripts don't use `pytest`, so the README's `pytest` instructions don't apply.
- The vendored node: see `leios-lab/nodes/ouroboros-leios/README.md` and `testnet/README.md` (relay via `nix run github:input-output-hk/ouroboros-leios#leios-testnet-relay` or the Docker image on port 3010). For the UI, `ui/CLAUDE.md` has the `npm`/`nix` commands.

## Architecture

The lab is a flat set of standalone CLI scripts. Shared settings (container ID, network magic, Telegram credentials) live in `scripts/config.py`, which reads `leios-lab/.env`; new scripts should import from there. Almost all interaction with the node goes through the container:

- **Host ↔ container bridge**: every script shells out to `docker exec <container> cardano-cli ...` for commands and `docker cp <container>:<path> <host path>` to pull artifacts back. Nothing talks to the node's socket directly (except `check_node_health.py` and `leios_spammer.py`, which open raw TCP connections to port 3010).
- **Identity creation** (`scripts/identity_manager.py`, class `LeiosIdentityManager`): generates a payment key inside the container under `/tmp/leios_keys`, derives the verification key and address, then `docker cp`s the `_skey.json`, `_pubkey.json` and `.addr` files to the host.
- **Transaction flow** (`scripts/tx_orchestrator.py`, class `LeiosTransactionOrchestrator`): query a UTxO for the sender, `transaction build`, `transaction sign`, `transaction submit`, then copy the signed tx to the host. `tx_lifecycle.py` is a separate smoke test that expects the node to reject a dummy file.
- **Monitoring** (`scripts/leios_monitor.py`): reads `docker logs -f` line by line, treats lines containing "error" as alerts, and parses JSON for `MsgLeiosBlock` and `LeiosBlockForged` events. Each event is pushed to Telegram via the Bot API.

Unlike the node repo's conventions, nothing here is structured around a framework; a new script is typically a copy of an existing one with a new container ID and command list.

## Known issues to be aware of

- **Credentials**: the Telegram token was hardcoded in `leios_monitor.py` and still sits in `helper.md` (gitignored). It has been removed from the code and must be treated as exposed: rotate it with BotFather, then put the new one in `.env`. Don't copy it into new code or commits.
- **Target network is the Leios public testnet**: magic `164`, era `dijkstra` (`LEIOS_CLI_ERA`). Commands use `cardano-cli dijkstra ...`. Upstream docs: `nodes/ouroboros-leios/site/docs/testnet/`. Live tests must run on this testnet, not mainnet.
- **`tx_orchestrator.py` was rewritten** to build, sign (with the identity's real `_skey.json`, copied into the container), and submit a payment. It has only been tested against a fake `docker`; the flags match the upstream docs but have not been run against a node. Run `--dry-run` first.
- **Faucet**: a sender needs test ADA. Fund its `.addr` at https://faucet.leios.play.dev.cardano.org/basic-faucet (10,000 test ADA per request).
- **`identity_manager.py` is unverified**: it passes flags (`--payment-key-with-number`, `--account-number`, `--size`) that I could not find in the upstream docs. The existing `test_user_1` keys were created another way; don't rely on this script for new identities until it is checked.
- **Docker is not reachable from this WSL distro** (Docker Desktop WSL integration is off), so the container-based scripts cannot run here yet.
- **Identity paths disagree**: `identity_manager.py` and `tx_orchestrator.py` write to `./nodes/identities` (relative to the cwd), but identity files also exist under `leios-lab/scripts/nodes/identities/`. Pick one location before adding more scripts.
- **Windows assumptions**: comments in `identity_manager.py` say "Windows host", but the environment is WSL2/Linux. Paths are built with `pathlib`, so they work on both, but the comments are stale.
- **Git state**: many scripts are untracked and several tracked files are modified (see `git status`); don't assume the committed history reflects what runs.
