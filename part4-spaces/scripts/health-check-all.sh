#!/bin/bash
# OpenClaw HF Spaces - Health Check All Spaces Script
# Checks health of all 7 Spaces and reports PASS/FAIL with response times
#
# Usage: ./health-check-all.sh <WORKER_SECRET> <HF_USERNAME>
# Example: ./health-check-all.sh mysecrettoken123 myusername
#
# Or set HF_USERNAME env var:
#   export HF_USERNAME=myusername
#   ./health-check-all.sh mysecrettoken123
#
# Prints PASS/FAIL and response time for each Space
# Prints summary: X/7 healthy

set -e

# Check arguments
if [[ $# -lt 1 ]]; then
    echo "Usage: $0 <WORKER_SECRET> [HF_USERNAME]"
    echo "Example: $0 mysecrettoken123 myusername"
    echo ""
    echo "Or set HF_USERNAME environment variable:"
    echo "  export HF_USERNAME=myusername"
    echo "  $0 mysecrettoken123"
    exit 1
fi

WORKER_SECRET="$1"

# Get HF_USERNAME from argument or environment variable
if [[ $# -ge 2 ]]; then
    HF_USERNAME="$2"
elif [[ -n "$HF_USERNAME" ]]; then
    # Already set from environment
    :
else
    echo "ERROR: HF_USERNAME not provided"
    echo ""
    echo "Usage: $0 <WORKER_SECRET> <HF_USERNAME>"
    echo "Example: $0 mysecrettoken123 myusername"
    echo ""
    echo "Or set HF_USERNAME environment variable:"
    echo "  export HF_USERNAME=myusername"
    echo "  $0 mysecrettoken123"
    exit 1
fi

# Space URLs
SPACES=(
    "llm-worker"
    "pdf-worker"
    "embed-worker"
    "browser-worker"
    "code-sandbox"
    "media-worker"
    "doctor-space"
)

# Construct URLs dynamically
LLM_WORKER_URL="https://${HF_USERNAME}-llm-worker.hf.space"
PDF_WORKER_URL="https://${HF_USERNAME}-pdf-worker.hf.space"
EMBED_WORKER_URL="https://${HF_USERNAME}-embed-worker.hf.space"
BROWSER_WORKER_URL="https://${HF_USERNAME}-browser-worker.hf.space"
CODE_SANDBOX_URL="https://${HF_USERNAME}-code-sandbox.hf.space"
MEDIA_WORKER_URL="https://${HF_USERNAME}-media-worker.hf.space"
DOCTOR_SPACE_URL="https://${HF_USERNAME}-doctor-space.hf.space"

echo "=============================================="
echo "OpenClaw HF Spaces - Health Check"
echo "=============================================="
echo "HF_USERNAME: $HF_USERNAME"
echo "WORKER_SECRET: ${WORKER_SECRET:0:3}*** (masked)"
echo "Spaces to check: ${#SPACES[@]}"
echo ""

# Check curl is available
if ! command -v curl &> /dev/null; then
    echo "ERROR: curl not found"
    exit 1
fi

# Track results
PASS_COUNT=0
FAIL_COUNT=0

# Results array
declare -a RESULTS

# Check each Space
for i in "${!SPACES[@]}"; do
    SPACE_NAME="${SPACES[$i]}"

    # Construct URL dynamically
    SPACE_URL="https://${HF_USERNAME}-${SPACE_NAME}.hf.space"
    HEALTH_URL="$SPACE_URL/health"
    
    echo -n "[$((i+1))/${#SPACES[@]}] $SPACE_NAME: "
    
    # Make request with timing
    START_TIME=$(date +%s%N)
    
    HTTP_CODE=$(curl -s -o /tmp/health_response_$i.json \
        -w "%{http_code}" \
        -H "X-Worker-Token: $WORKER_SECRET" \
        --connect-timeout 10 \
        --max-time 30 \
        "$HEALTH_URL" 2>/dev/null) || HTTP_CODE="000"
    
    END_TIME=$(date +%s%N)
    
    # Calculate response time in milliseconds
    ELAPSED_MS=$(( (END_TIME - START_TIME) / 1000000 ))
    
    # Check response
    if [[ "$HTTP_CODE" == "200" ]]; then
        # Parse response
        RESPONSE=$(cat /tmp/health_response_$i.json 2>/dev/null || echo "{}")
        STATUS=$(echo "$RESPONSE" | grep -o '"status"[[:space:]]*:[[:space:]]*"[^"]*"' | cut -d'"' -f4 || echo "unknown")
        
        if [[ "$STATUS" == "ok" ]]; then
            echo -e "\033[32mPASS\033[0m (${ELAPSED_MS}ms)"
            ((PASS_COUNT++))
            RESULTS+=("✓ $SPACE_NAME: PASS (${ELAPSED_MS}ms)")
        else
            echo -e "\033[31mFAIL\033[0m (${ELAPSED_MS}ms) - status not ok: $STATUS"
            ((FAIL_COUNT++))
            RESULTS+=("✗ $SPACE_NAME: FAIL (${ELAPSED_MS}ms) - status: $STATUS")
        fi
    elif [[ "$HTTP_CODE" == "403" ]]; then
        echo -e "\033[31mFAIL\033[0m (${ELAPSED_MS}ms) - 403 Unauthorized (check WORKER_SECRET)"
        ((FAIL_COUNT++))
        RESULTS+=("✗ $SPACE_NAME: FAIL (${ELAPSED_MS}ms) - 403 Unauthorized")
    elif [[ "$HTTP_CODE" == "000" ]]; then
        echo -e "\033[31mFAIL\033[0m (${ELAPSED_MS}ms) - Connection failed (Space may be building)"
        ((FAIL_COUNT++))
        RESULTS+=("✗ $SPACE_NAME: FAIL (${ELAPSED_MS}ms) - Connection failed")
    else
        echo -e "\033[31mFAIL\033[0m (${ELAPSED_MS}ms) - HTTP $HTTP_CODE"
        ((FAIL_COUNT++))
        RESULTS+=("✗ $SPACE_NAME: FAIL (${ELAPSED_MS}ms) - HTTP $HTTP_CODE")
    fi
    
    # Cleanup temp file
    rm -f /tmp/health_response_$i.json
done

# Print summary
echo ""
echo "=============================================="
echo "Summary: $PASS_COUNT/${#SPACES[@]} healthy"
echo "=============================================="
echo ""

if [[ $PASS_COUNT -eq ${#SPACES[@]} ]]; then
    echo -e "\033[32m✓ All Spaces healthy!\033[0m"
    exit 0
elif [[ $PASS_COUNT -gt 0 ]]; then
    echo -e "\033[33m⚠ Some Spaces unhealthy\033[0m"
    echo ""
    echo "Results:"
    for result in "${RESULTS[@]}"; do
        echo "  $result"
    done
    echo ""
    echo "Unhealthy Spaces may still be building. Wait 5-10 minutes and try again."
    exit 1
else
    echo -e "\033[31m✗ All Spaces failed health check\033[0m"
    echo ""
    echo "Possible causes:"
    echo "  - Spaces still building (wait 5-10 minutes)"
    echo "  - Wrong WORKER_SECRET"
    echo "  - HF_USERNAME not updated in script"
    exit 1
fi
