#!/bin/bash
# OpenClaw HF Spaces - Validate Dockerfiles Script
# Checks all 7 Dockerfiles locally before deploying (no Docker daemon needed)
#
# Usage: ./validate-dockerfiles.sh
#
# For each Space's Dockerfile checks:
#   a. File exists → PASS/FAIL
#   b. Contains EXPOSE 7860 → PASS/FAIL
#   c. Does NOT contain hardcoded secrets (sk- ghp_ hf_ Bearer password= token=) → PASS/FAIL
#   d. Contains GET /health endpoint reference in app.py → PASS/FAIL
#   e. Model download happens at build time (RUN...download or RUN...load_model) → PASS/WARN
#   f. llm-worker: contains Qwen3-8B-Q4_K_M → PASS/FAIL
#   g. doctor-space: contains pinned: true in README.md → PASS/FAIL
#
# Exit 1 if any FAIL

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PART4_DIR="$(dirname "$SCRIPT_DIR")"

SPACES=(
    "llm-worker"
    "pdf-worker"
    "embed-worker"
    "browser-worker"
    "code-sandbox"
    "media-worker"
    "doctor-space"
)

echo "=============================================="
echo "OpenClaw HF Spaces - Dockerfile Validation"
echo "=============================================="
echo "Spaces to validate: ${#SPACES[@]}"
echo ""

# Track results
TOTAL_PASS=0
TOTAL_FAIL=0
TOTAL_WARN=0

# Results storage
declare -a FAIL_RESULTS

# Validate each Space
for SPACE_NAME in "${SPACES[@]}"; do
    SPACE_DIR="$PART4_DIR/$SPACE_NAME"
    DOCKERFILE="$SPACE_DIR/Dockerfile"
    APP_PY="$SPACE_DIR/app.py"
    README="$SPACE_DIR/README.md"
    
    echo "=============================================="
    echo "Space: $SPACE_NAME"
    echo "=============================================="
    
    SPACE_PASS=0
    SPACE_FAIL=0
    SPACE_WARN=0
    
    # Check a: File exists
    echo -n "  a. Dockerfile exists: "
    if [[ -f "$DOCKERFILE" ]]; then
        echo -e "\033[32mPASS\033[0m"
        ((SPACE_PASS++))
    else
        echo -e "\033[31mFAIL\033[0m - File not found: $DOCKERFILE"
        ((SPACE_FAIL++))
        FAIL_RESULTS+=("$SPACE_NAME: Dockerfile not found")
        echo ""
        continue  # Skip other checks if Dockerfile missing
    fi
    
    # Check b: Contains EXPOSE 7860
    echo -n "  b. Contains EXPOSE 7860: "
    if grep -q "EXPOSE 7860" "$DOCKERFILE" 2>/dev/null; then
        echo -e "\033[32mPASS\033[0m"
        ((SPACE_PASS++))
    else
        echo -e "\033[31mFAIL\033[0m - Missing EXPOSE 7860"
        ((SPACE_FAIL++))
        FAIL_RESULTS+=("$SPACE_NAME: Missing EXPOSE 7860 in Dockerfile")
    fi
    
    # Check c: Does NOT contain hardcoded secrets
    echo -n "  c. No hardcoded secrets: "
    SECRET_FOUND=false
    
    # Check for common secret patterns
    if grep -qiE "sk-[a-zA-Z0-9]{20,}" "$DOCKERFILE" 2>/dev/null; then
        SECRET_FOUND=true
        echo -e "\033[31mFAIL\033[0m - Found sk- pattern (API key)"
    elif grep -qiE "ghp_[a-zA-Z0-9]{36}" "$DOCKERFILE" 2>/dev/null; then
        SECRET_FOUND=true
        echo -e "\033[31mFAIL\033[0m - Found ghp_ pattern (GitHub PAT)"
    elif grep -qiE "hf_[a-zA-Z0-9]{34}" "$DOCKERFILE" 2>/dev/null; then
        SECRET_FOUND=true
        echo -e "\033[31mFAIL\033[0m - Found hf_ pattern (HuggingFace token)"
    elif grep -qiE "Bearer\s+[a-zA-Z0-9]+" "$DOCKERFILE" 2>/dev/null; then
        SECRET_FOUND=true
        echo -e "\033[31mFAIL\033[0m - Found Bearer token"
    elif grep -qiE "password\s*=\s*['\"][^'\"]+['\"]" "$DOCKERFILE" 2>/dev/null; then
        SECRET_FOUND=true
        echo -e "\033[31mFAIL\033[0m - Found hardcoded password"
    elif grep -qiE "token\s*=\s*['\"][^'\"]+['\"]" "$DOCKERFILE" 2>/dev/null; then
        # Exclude environment variable references
        if grep -qiE "token\s*=\s*['\"][^'\"]+['\"]" "$DOCKERFILE" 2>/dev/null | grep -qvE '\$|ENV|ARG'; then
            SECRET_FOUND=true
            echo -e "\033[31mFAIL\033[0m - Found hardcoded token"
        fi
    fi
    
    if [[ "$SECRET_FOUND" == "false" ]]; then
        echo -e "\033[32mPASS\033[0m"
        ((SPACE_PASS++))
    else
        ((SPACE_FAIL++))
        FAIL_RESULTS+=("$SPACE_NAME: Hardcoded secrets found in Dockerfile")
    fi
    
    # Check d: Contains GET /health endpoint reference in app.py
    echo -n "  d. /health endpoint in app.py: "
    if [[ -f "$APP_PY" ]]; then
        if grep -qE "(GET|@app\.get|'/health'|\"/health\")" "$APP_PY" 2>/dev/null; then
            echo -e "\033[32mPASS\033[0m"
            ((SPACE_PASS++))
        else
            echo -e "\033[31mFAIL\033[0m - No /health endpoint found in app.py"
            ((SPACE_FAIL++))
            FAIL_RESULTS+=("$SPACE_NAME: No /health endpoint in app.py")
        fi
    else
        # Some spaces may not have app.py (llm-worker uses nginx.conf)
        if [[ "$SPACE_NAME" == "llm-worker" ]]; then
            # Check nginx.conf for health location
            NGINX_CONF="$SPACE_DIR/nginx.conf"
            if [[ -f "$NGINX_CONF" ]] && grep -q "location.*health" "$NGINX_CONF" 2>/dev/null; then
                echo -e "\033[32mPASS\033[0m (via nginx.conf)"
                ((SPACE_PASS++))
            else
                echo -e "\033[31mFAIL\033[0m - No /health endpoint found"
                ((SPACE_FAIL++))
                FAIL_RESULTS+=("$SPACE_NAME: No /health endpoint found")
            fi
        else
            echo -e "\033[31mFAIL\033[0m - app.py not found"
            ((SPACE_FAIL++))
            FAIL_RESULTS+=("$SPACE_NAME: app.py not found")
        fi
    fi
    
    # Check e: Model download happens at build time
    echo -n "  e. Model download at build time: "
    if grep -qE "RUN.*(download|load_model|huggingface-cli)" "$DOCKERFILE" 2>/dev/null; then
        echo -e "\033[32mPASS\033[0m"
        ((SPACE_PASS++))
    else
        # Some spaces may not need model download (code-sandbox, browser-worker, pdf-worker, doctor-space)
        if [[ "$SPACE_NAME" == "code-sandbox" || "$SPACE_NAME" == "browser-worker" || "$SPACE_NAME" == "pdf-worker" || "$SPACE_NAME" == "doctor-space" ]]; then
            echo -e "\033[33mN/A\033[0m (no model required)"
            ((SPACE_PASS++))  # Count as pass for spaces without models
        else
            echo -e "\033[33mWARN\033[0m - No model download at build time found"
            ((SPACE_WARN++))
        fi
    fi
    
    # Check f: llm-worker specific - contains Qwen3-8B-Q4_K_M
    if [[ "$SPACE_NAME" == "llm-worker" ]]; then
        echo -n "  f. Contains Qwen3-8B-Q4_K_M: "
        if grep -q "Qwen3-8B-Q4_K_M" "$DOCKERFILE" 2>/dev/null; then
            echo -e "\033[32mPASS\033[0m"
            ((SPACE_PASS++))
        else
            echo -e "\033[31mFAIL\033[0m - Missing Qwen3-8B-Q4_K_M model reference"
            ((SPACE_FAIL++))
            FAIL_RESULTS+=("llm-worker: Missing Qwen3-8B-Q4_K_M model reference")
        fi
    fi
    
    # Check g: doctor-space specific - contains pinned: true in README.md
    if [[ "$SPACE_NAME" == "doctor-space" ]]; then
        echo -n "  g. README.md contains pinned: true: "
        if [[ -f "$README" ]] && grep -q "pinned: true" "$README" 2>/dev/null; then
            echo -e "\033[32mPASS\033[0m"
            ((SPACE_PASS++))
        else
            echo -e "\033[31mFAIL\033[0m - Missing 'pinned: true' in README.md"
            ((SPACE_FAIL++))
            FAIL_RESULTS+=("doctor-space: Missing 'pinned: true' in README.md")
        fi
    fi
    
    # Update totals
    TOTAL_PASS=$((TOTAL_PASS + SPACE_PASS))
    TOTAL_FAIL=$((TOTAL_FAIL + SPACE_FAIL))
    TOTAL_WARN=$((TOTAL_WARN + SPACE_WARN))
    
    echo ""
done

# Print summary
echo "=============================================="
echo "Validation Summary"
echo "=============================================="
echo "Total PASS: $TOTAL_PASS"
echo "Total WARN: $TOTAL_WARN"
echo "Total FAIL: $TOTAL_FAIL"
echo ""

if [[ $TOTAL_FAIL -gt 0 ]]; then
    echo -e "\033[31m✗ VALIDATION FAILED\033[0m"
    echo ""
    echo "Failures:"
    for failure in "${FAIL_RESULTS[@]}"; do
        echo "  - $failure"
    done
    echo ""
    echo "Please fix the above issues before deploying."
    exit 1
elif [[ $TOTAL_WARN -gt 0 ]]; then
    echo -e "\033[33m⚠ VALIDATION PASSED WITH WARNINGS\033[0m"
    echo ""
    echo "Some spaces have warnings. Review and proceed with caution."
    exit 0
else
    echo -e "\033[32m✓ ALL VALIDATIONS PASSED\033[0m"
    echo ""
    echo "All Dockerfiles are ready for deployment."
    exit 0
fi
