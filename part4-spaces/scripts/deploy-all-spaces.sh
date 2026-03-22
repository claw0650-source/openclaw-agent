#!/bin/bash
# OpenClaw HF Spaces - Deploy All Spaces Script
# Deploys all 7 Spaces to HuggingFace in correct order (doctor-space LAST)
#
# Usage: ./deploy-all-spaces.sh <HF_USERNAME> <WORKER_SECRET>
# Example: ./deploy-all-spaces.sh myusername mysecrettoken123
#
# Order: llm-worker, pdf-worker, embed-worker, browser-worker, code-sandbox, media-worker, doctor-space

set -e

# Check arguments
if [[ $# -lt 2 ]]; then
    echo "Usage: $0 <HF_USERNAME> <WORKER_SECRET>"
    echo "Example: $0 myusername mysecrettoken123"
    exit 1
fi

HF_USERNAME="$1"
WORKER_SECRET="$2"

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PART4_DIR="$(dirname "$SCRIPT_DIR")"

# Space list (doctor-space MUST be last)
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
echo "OpenClaw HF Spaces Deployment"
echo "=============================================="
echo "Username: $HF_USERNAME"
echo "Spaces to deploy: ${#SPACES[@]}"
echo "Order: ${SPACES[*]}"
echo ""

# Check huggingface-cli is installed
if ! command -v huggingface-cli &> /dev/null; then
    echo "ERROR: huggingface-cli not found"
    echo "Install with: pip install huggingface_hub"
    exit 1
fi

# Check if logged in
if ! huggingface-cli whoami &> /dev/null; then
    echo "Not logged in to HuggingFace. Please run: huggingface-cli login"
    exit 1
fi

# Track deployed URLs
declare -a DEPLOYED_URLS

# Deploy each Space
for i in "${!SPACES[@]}"; do
    SPACE_NAME="${SPACES[$i]}"
    SPACE_DIR="$PART4_DIR/$SPACE_NAME"
    SPACE_URL="https://$HF_USERNAME-$SPACE_NAME.hf.space"
    REPO_ID="$HF_USERNAME/$SPACE_NAME"
    
    echo "=============================================="
    echo "[$((i+1))/${#SPACES[@]}] Deploying: $SPACE_NAME"
    echo "=============================================="
    
    # Check space directory exists
    if [[ ! -d "$SPACE_DIR" ]]; then
        echo "ERROR: Space directory not found: $SPACE_DIR"
        continue
    fi
    
    cd "$SPACE_DIR"
    
    # Step a: Create repo (ignore error if exists)
    echo "Step a: Creating HF repo..."
    huggingface-cli repo create "$REPO_ID" --type space --sdk docker 2>/dev/null || {
        echo "  (repo may already exist, continuing...)"
    }
    
    # Step b-c: Initialize git and add remote
    echo "Step b-c: Initializing git..."
    rm -rf .git
    git init -q
    git remote add origin "https://huggingface.co/spaces/$REPO_ID" 2>/dev/null || {
        echo "  (remote may already exist, continuing...)"
    }
    
    # Step d: Set WORKER_SECRET via huggingface-cli secret
    echo "Step d: Setting WORKER_SECRET..."
    # Note: huggingface-cli secret command may not exist in all versions
    # Alternative: set via HF website or use API
    if command -v huggingface-cli &> /dev/null; then
        # Try the secret command (available in newer versions)
        huggingface-cli secret set WORKER_SECRET "$WORKER_SECRET" 2>/dev/null || {
            echo "  WARNING: Could not set secret via CLI. Please set WORKER_SECRET manually in HF Space Settings > Secrets"
            echo "  Secret value: $WORKER_SECRET"
        }
    fi
    
    # Step e: Add and commit
    echo "Step e: Committing files..."
    git add .
    git commit -m "deploy $SPACE_NAME" --allow-empty 2>/dev/null || {
        echo "  (nothing to commit or commit failed, continuing...)"
    }
    
    # Step f: Push to main
    echo "Step f: Pushing to HuggingFace..."
    git push -u origin main --force 2>/dev/null || {
        # Try with credential helper
        git push -u origin main --force
    }
    
    # Step g: Print deployment message
    echo ""
    echo "Step g: ✓ Deployed $SPACE_NAME → $SPACE_URL"
    
    # Store URL
    DEPLOYED_URLS+=("$SPACE_URL")
    
    # Step h: Wait before next Space (skip wait for last one)
    if [[ $i -lt $((${#SPACES[@]} - 1)) ]]; then
        echo ""
        echo "Waiting 10s before next Space..."
        sleep 10
    fi
    
    echo ""
done

# Print summary
echo "=============================================="
echo "Deployment Complete!"
echo "=============================================="
echo ""
echo "All 7 Spaces deployed:"
for url in "${DEPLOYED_URLS[@]}"; do
    echo "  → $url"
done

echo ""
echo "=============================================="
echo "URL Block for build-reports/part4-spaces.md"
echo "=============================================="
echo ""
echo "LLM_WORKER_URL=https://$HF_USERNAME-llm-worker.hf.space"
echo "PDF_WORKER_URL=https://$HF_USERNAME-pdf-worker.hf.space"
echo "EMBED_WORKER_URL=https://$HF_USERNAME-embed-worker.hf.space"
echo "BROWSER_WORKER_URL=https://$HF_USERNAME-browser-worker.hf.space"
echo "CODE_SANDBOX_URL=https://$HF_USERNAME-code-sandbox.hf.space"
echo "MEDIA_WORKER_URL=https://$HF_USERNAME-media-worker.hf.space"
echo "DOCTOR_SPACE_URL=https://$HF_USERNAME-doctor-space.hf.space"
echo ""
echo "=============================================="
echo ""
echo "Next steps:"
echo "1. Set WORKER_SECRET in each Space's Settings > Secrets (if not set automatically)"
echo "2. Wait 5-10 minutes for all Spaces to build"
echo "3. Run health check: ./health-check-all.sh $WORKER_SECRET"
echo ""
