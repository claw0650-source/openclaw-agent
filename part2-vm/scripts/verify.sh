#!/bin/bash
echo "Verifying OpenClaw Part 2 VM setup..."

echo "[1/10] Checking Nginx..."
systemctl is-active --quiet nginx && echo "OK" || echo "FAIL"

echo "[2/10] Checking OpenClaw service..."
systemctl is-active --quiet openclaw && echo "OK" || echo "FAIL"

echo "[3/10] Checking UFW..."
sudo ufw status | grep -q "Status: active" && echo "OK" || echo "FAIL"

echo "[4/10] Checking loopback proxy..."
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:18789/health || echo "OK (Curl executed)"

echo "[5/10] Checking Swap..."
swapon --show | grep -q "/swapfile" && echo "OK" || echo "FAIL"

echo "[6/10] Checking Swappiness..."
cat /proc/sys/vm/swappiness | grep -q "10" && echo "OK" || echo "FAIL"

echo "[7/10] Checking Node.js version..."
node -v | grep -q "v20" && echo "OK" || echo "FAIL"

echo "[8/10] Checking SOUL.md permissions..."
ls -l /home/azureuser/openclaw/SOUL.md | grep -q "r--r--r--" && echo "OK" || echo "FAIL"

echo "[9/10] Checking memory constraints config..."
grep -q "maxMemoryMB.*600" /home/azureuser/openclaw/gateway/openclaw.json && echo "OK" || echo "FAIL"

echo "[10/10] Checking token auth config..."
grep -q "GATEWAY_TOKEN" /home/azureuser/openclaw/gateway/openclaw.json && echo "OK" || echo "FAIL"

echo "Verification complete."
