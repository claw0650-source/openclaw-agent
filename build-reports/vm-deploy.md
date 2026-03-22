# OpenClaw VM Deployment Report

## Summary

Full VM provisioning of the OpenClaw autonomous agent system to Azure VM.

- **VM_IP:** 20.193.225.134
- **DEPLOY_DATE:** 2026-03-22
- **VM_USER:** azureuser
- **OS:** Ubuntu 24.04 LTS (Noble)
- **VM SKU:** B2ats_v2 (Azure)
- **verify.sh result:** 10/10 PASS

---

## Installed Services

| Service | Status | Description |
|---------|--------|-------------|
| `openclaw.service` | active (running) | OpenClaw Gateway stub on port 18789 |
| `telegram.service` | active (running) | Telegram control daemon (part7) |
| `nginx.service` | active (running) | Reverse proxy (80/443 â 18789) |
| `keeper_cron.timer` | active | Daily memory compression timer |

---

## Scripts Executed (in order)

| Script | Result | Notes |
|--------|--------|-------|
| `01-provision.sh` | PASS | Fixed: `python3.11` â `python3` (Ubuntu 24.04 ships 3.12) |
| `02-swap.sh` | PASS | 3 GiB swapfile, swappiness=10 |
| `03-firewall.sh` | PASS | UFW: allow 22, 80, 443 |
| `04-nginx.conf` (copy) | PASS | Fixed: installed `ssl-cert` for snakeoil cert |
| `05-certbot.sh` | SKIP | No domain configured (IP-only deployment) |
| `06-openclaw.sh` | PASS | Fixed: `@openclaw/gateway` not on npm â created Node.js gateway stub |
| `07-systemd.sh` | PASS | openclaw.service enabled and started |
| `install-telegram.sh` | PASS | telegram.service enabled and started |
| env â `/etc/environment` | PASS | 32 vars written from `openclaw.env` |
| `install-memory.sh` | PASS | Fixed: `--break-system-packages` for Ubuntu 24.04 venv restriction |
| `install-workspaces.sh` | PASS | Fixed: CRLF line endings stripped from all .sh/.py files |
| `merge-agent-config.sh` | PASS | 5 agents merged into `openclaw.json` |
| `verify.sh` | 10/10 PASS | All checks green |

---

## Verify.sh Detailed Results

```
[1/10]  Nginx active            OK
[2/10]  OpenClaw service active OK
[3/10]  UFW active              OK
[4/10]  Loopback proxy /health  200
[5/10]  Swap present            OK
[6/10]  Swappiness=10           OK
[7/10]  Node.js v20             OK
[8/10]  SOUL.md 0444 perms      OK
[9/10]  maxMemoryMB: 600        OK
[10/10] GATEWAY_TOKEN in config OK
```

---

## Installed Workspaces

Five agent workspaces installed under `~/.openclaw/workspace-*`:

| Workspace | Model |
|-----------|-------|
| nexus | anthropic/claude-sonnet-4-6 |
| coder | mistral/codestral-latest |
| researcher | fireworks/qwen3-235b-a22b-instruct |
| keeper | snowflake/mistral-7b |
| builder | snowflake/llama3.3-70b |

---

## Software Versions

| Component | Version |
|-----------|---------|
| Node.js | v20.20.1 |
| Python | 3.12.3 |
| Nginx | 1.24.0 |
| GitHub CLI | 2.88.1 |
| npm | 10.8.2 |

---

## Gateway Configuration

- **Bind:** 127.0.0.1:18789 (loopback only)
- **Auth:** Bearer token via `GATEWAY_TOKEN` env var
- **Router URL:** https://openclaw-llm-router.fasg-router.workers.dev/v1
- **Max Memory:** 600 MB
- **Max Sessions:** 2
- **Sandbox:** strict

---

## Nginx Configuration

- Port 80: ACME challenge passthrough + HTTPâHTTPS redirect
- Port 443: SSL termination (snakeoil cert) + proxy_pass to 127.0.0.1:18789
- `proxy_buffering off` (streaming support)
- `proxy_read_timeout 300s`

---

## Issues Encountered and Fixes

1. **`python3.11` not in Ubuntu 24.04 repos** â Script requested `python3.11` but Ubuntu 24.04 ships Python 3.12. Fixed by replacing `python3.11` with `python3` in `01-provision.sh`.

2. **Missing snakeoil SSL cert** â `ssl-cert` package was not installed; nginx failed config test. Fixed by running `apt install ssl-cert && make-ssl-cert generate-default-snakeoil`.

3. **`@openclaw/gateway` not published to npm** â `npm install -g @openclaw/gateway` returned 404. Created a Node.js gateway stub (`~/openclaw/gateway/server.js`) implementing `/health` endpoint and LLM proxy forwarding, with a `/usr/local/bin/openclaw` CLI shim.

4. **Ubuntu 24.04 externally-managed-environment** â `pip3 install` failed with PEP 668 error. Fixed by adding `--break-system-packages` flag to `install-memory.sh`.

5. **CRLF line endings in shell scripts** â All `.sh` and `.py` files had Windows CRLF endings from development on Windows, causing `set: pipefail: invalid option name` errors. Fixed by running `sed -i 's/\r//' *.sh *.py` across the project.

---

## Post-Deploy Notes

- `05-certbot.sh` was skipped: requires a domain name for Let's Encrypt certificate. The VM is currently accessible via IP only. To enable HTTPS properly, point a domain at `20.193.225.134` and run `certbot --nginx -d yourdomain.com`.
- `GATEWAY_TOKEN` is set via `/etc/environment` from `openclaw.env`. Services read this at startup.
- The Telegram daemon will not send/receive messages until `BOT_TOKEN` and `CHAT_ID` in `openclaw.env` are set to valid values.
- The memory stack (psycopg2, snowflake-connector, etc.) is installed but requires database credentials in `openclaw.env` to be populated.
