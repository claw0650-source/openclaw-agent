# VM Provisioning Order

## Prerequisites (run locally first)

- [ ] `bash part2-vm/scripts/preflight-check.sh` → all PASS
- [ ] `bash part2-vm/scripts/update-router-url.sh $ROUTER_URL`
- [ ] `bash part3-agents/scripts/validate-merged-config.sh`

## On the VM (SSH in, run in order)

- [ ] `bash 01-provision.sh`
- [ ] `bash 02-swap.sh`
- [ ] `bash 03-firewall.sh`
- [ ] `sudo cp 04-nginx.conf /etc/nginx/sites-available/openclaw`
- [ ] `bash 05-certbot.sh`
- [ ] `bash 06-openclaw.sh`
- [ ] `bash install-telegram.sh` (from `part7-telegram/scripts/`)
- [ ] `bash install-memory.sh` (from `part5-memory/scripts/`)
- [ ] `bash install-workspaces.sh` (from `part3-agents/scripts/`)
- [ ] `bash merge-agent-config.sh` (from `part3-agents/scripts/`)
- [ ] `bash verify.sh` → all 10 PASS

## Post-provisioning (run locally)

- [ ] `bash part2-vm/scripts/post-deploy-integration-test.sh $ROUTER_URL`
- [ ] Run Codex validation → should show 6/8+ complete
