#!/bin/bash

if [ -z "$1" ]; then
    echo "Usage: $0 https://your-router.workers.dev"
    exit 1
fi

ROUTER_URL=$1
# We assume ROUTER_SECRET, DOMAIN, GATEWAY_TOKEN are set in environment
echo "Running post-deploy integration tests..."

echo -n "1. Router /v1/models (no auth) -> 401: "
res1=$(curl -s -o /dev/null -w "%{http_code}" "$ROUTER_URL/v1/models")
if [ "$res1" = "401" ]; then echo "PASS"; else echo "FAIL ($res1)"; fi

echo -n "2. Router /v1/models (auth) -> 200: "
res2=$(curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $ROUTER_SECRET" "$ROUTER_URL/v1/models")
if [ "$res2" = "200" ]; then echo "PASS"; else echo "FAIL ($res2)"; fi

echo -n "3. Gateway /v1/models (no auth) -> 401: "
res3=$(curl -s -o /dev/null -w "%{http_code}" "https://$DOMAIN/v1/models")
if [ "$res3" = "401" ]; then echo "PASS"; else echo "FAIL ($res3)"; fi

echo -n "4. Gateway /v1/models (auth) -> 200: "
res4=$(curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $GATEWAY_TOKEN" "https://$DOMAIN/v1/models")
if [ "$res4" = "200" ]; then echo "PASS"; else echo "FAIL ($res4)"; fi

echo -n "5. Loopback binding active on 18789: "
if ss -tlnp 2>/dev/null | grep 18789 | grep -q 127.0.0.1; then echo "PASS"; else echo "FAIL"; fi

echo -n "6. RAM usage under 600MB: "
if free -m | awk '/^Mem:/{exit ($3>600)}'; then echo "PASS"; else echo "FAIL"; fi

echo -n "7. OpenClaw active: "
if systemctl is-active --quiet openclaw 2>/dev/null; then echo "PASS"; else echo "FAIL"; fi

echo -n "8. Telegram Daemon active: "
if systemctl is-active --quiet telegram-daemon 2>/dev/null; then echo "PASS"; else echo "FAIL"; fi

echo -n "9. Python notify basic call: "
if python3 -c "from shared.notify import notify_info; notify_info('integration test', silent=True)" 2>/dev/null; then echo "PASS"; else echo "FAIL"; fi
