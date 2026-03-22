#!/bin/bash
sed -i 's|ROUTER_URL_FROM_PART1_BUILD_REPORT|'$1'|g' part2-vm/config/openclaw.json
echo "Updated. Verify:" && grep baseURL part2-vm/config/openclaw.json
