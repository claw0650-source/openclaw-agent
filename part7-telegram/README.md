# OpenClaw Part 7: Telegram Control Panel

This module contains the two-way Telegram integration for OpenClaw.

## Components
- `src/notify.py`: Shareable library for sending severity-based notifications.
- `src/telegram_daemon.py`: Background polling script that listens for your commands.
- `scripts/`: Service files and helper scripts for VM deployment.
- `docs/SETUP.md`: Step-by-step BotFather guide.

## Commands Supported
- `approve`: Approve a pending PR.
- `close`: Close a PR and cleanup HuggingFace space.
- `revert`: Revert the last merge.
- `status`: Get system status, credits, active sessions.
- `pause`: Pause the Builder self-growing loop.
- `resume`: Resume the Builder loop.
- `whoami`: Get agent roster and identity.

## Testing
To test the notification helper:
```bash
python3 src/notify.py --test-info
```
To test the daemon connection:
```bash
python3 src/telegram_daemon.py --test
```
