# OpenClaw Part 2: Azure VM Gateway

Contains the setup scripts and configuration for the B2ats_v2 Azure VM hosting the OpenClaw Gateway.

## Execution Order
1. Ensure `.env` is configured using `config/.env.template`.
2. Run `bash scripts/01-provision.sh`
3. Run `bash scripts/02-swap.sh`
4. Run `bash scripts/03-firewall.sh`
5. Place Nginx config: `sudo cp scripts/04-nginx.conf /etc/nginx/sites-available/default && sudo systemctl reload nginx`
6. Run `DOMIAN=yourdomain EMAIL=youremail bash scripts/05-certbot.sh`
7. Run `bash scripts/06-openclaw.sh`
8. Run `bash scripts/07-systemd.sh`
9. Run `bash scripts/verify.sh`
