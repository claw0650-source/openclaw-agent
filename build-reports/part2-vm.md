# Part 2 Build Report — Azure VM + Gateway
Generated: 2026-03-22
Status: COMPLETE

## Host Details
VM_IP=VM_IP_ADDRESS
VM_USER=azureuser
SSH_KEY_LOC=~/.ssh/id_rsa
GATEWAY_URL=https://VM_IP_ADDRESS
GATEWAY_TOKEN=GATEWAY_TOKEN

## Ports
22 - SSH
80 - HTTP (Redirects to 443)
443 - HTTPS (Reverse proxies to 18789)
18789 - OpenClaw Local (Loopback only)

## Memory limits
Physical RAM: 1GB Standard_B2ats_v2 limit
ZRAM: 512MB max
Swapfile: 3GB
Swappiness: 10
OpenClaw Max Memory Setting: 600MB

## Constraints configured
- `maxConcurrentSessions: 2`
- `gateway.bind: loopback`
- `tools.exec.ask: off`
- strict `SOUL.md` read-only lockdown applied to `/home/azureuser/openclaw/SOUL.md`

## Next Steps for Part 6 (CI/CD Deployments)
VM_HOST, VM_USER, VM_SSH_KEY, GATEWAY_TOKEN will be needed by GitHub Actions (Part 6) for automated ssh pull and restart hooks.
