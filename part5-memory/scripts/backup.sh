#!/bin/bash
# OpenClaw Workspace Backup Script
# Creates tar.gz of workspace and uploads to Azure Blob Storage
#
# Usage:
#   ./backup.sh [--test]
#
# Environment variables required:
#   - AZURE_STORAGE_CONNECTION_STRING
#   - OPENCLAW_WORKSPACE_BASE (default: ~/.openclaw)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_BASE="${OPENCLAW_WORKSPACE_BASE:-$HOME/.openclaw}"
BACKUP_CONTAINER="backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DRY_RUN=false

# Parse arguments
if [[ "$1" == "--test" ]]; then
    DRY_RUN=true
    echo "[TEST MODE] Would create backup without uploading"
fi

echo "=============================================="
echo "OpenClaw Workspace Backup"
echo "=============================================="
echo "Workspace base: $WORKSPACE_BASE"
echo "Timestamp: $TIMESTAMP"
echo "Dry run: $DRY_RUN"
echo ""

# Check Azure connection string
if [[ -z "$AZURE_STORAGE_CONNECTION_STRING" ]]; then
    echo "ERROR: AZURE_STORAGE_CONNECTION_STRING not set"
    exit 1
fi

# Create temp directory for backup
TEMP_DIR=$(mktemp -d)
trap "rm -rf $TEMP_DIR" EXIT

# Find all workspace directories
WORKSPACES=()
for dir in "$WORKSPACE_BASE"/workspace-*/; do
    if [[ -d "$dir" ]]; then
        WORKSPACES+=("$dir")
        echo "Found workspace: $(basename "$dir")"
    fi
done

if [[ ${#WORKSPACES[@]} -eq 0 ]]; then
    echo "No workspaces found in $WORKSPACE_BASE"
    exit 1
fi

echo ""
echo "Creating backup archive..."

# Create tar.gz of all workspaces
BACKUP_FILE="$TEMP_DIR/openclaw_backup_$TIMESTAMP.tar.gz"
tar -czf "$BACKUP_FILE" -C "$WORKSPACE_BASE" .

BACKUP_SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
echo "Backup created: $BACKUP_SIZE"

if [[ "$DRY_RUN" == "true" ]]; then
    echo ""
    echo "[TEST MODE] Backup file created but not uploaded"
    echo "File: $BACKUP_FILE"
    exit 0
fi

# Upload to Azure Blob
echo ""
echo "Uploading to Azure Blob Storage..."

# Use az CLI if available, otherwise use Python
if command -v az &> /dev/null; then
    # Create container if not exists
    az storage container create \
        --name "$BACKUP_CONTAINER" \
        --connection-string "$AZURE_STORAGE_CONNECTION_STRING" \
        --fail-on-exist 2>/dev/null || true
    
    # Upload backup
    BLOB_NAME="openclaw_backup_$TIMESTAMP.tar.gz"
    az storage blob upload \
        --container-name "$BACKUP_CONTAINER" \
        --name "$BLOB_NAME" \
        --file "$BACKUP_FILE" \
        --connection-string "$AZURE_STORAGE_CONNECTION_STRING" \
        --overwrite
    
    # Get blob URL
    BLOB_URL=$(az storage blob url \
        --container-name "$BACKUP_CONTAINER" \
        --name "$BLOB_NAME" \
        --connection-string "$AZURE_STORAGE_CONNECTION_STRING" \
        --output tsv)
    
    echo "Backup uploaded: $BLOB_URL"
else
    # Fallback to Python
    python3 -c "
import os
from azure.storage.blob import BlobServiceClient

conn_string = os.environ['AZURE_STORAGE_CONNECTION_STRING']
service_client = BlobServiceClient.from_connection_string(conn_string)

# Create container
try:
    service_client.create_container('$BACKUP_CONTAINER')
except:
    pass

# Upload
blob_client = service_client.get_blob_client('$BACKUP_CONTAINER', 'openclaw_backup_$TIMESTAMP.tar.gz')
with open('$BACKUP_FILE', 'rb') as data:
    blob_client.upload_blob(data, overwrite=True)

print(f'Backup uploaded: {blob_client.url}')
"
fi

# Cleanup old backups (keep last 20)
echo ""
echo "Cleaning up old backups (keeping last 20)..."

if command -v az &> /dev/null; then
    # List all backups sorted by date
    BACKUPS=$(az storage blob list \
        --container-name "$BACKUP_CONTAINER" \
        --connection-string "$AZURE_STORAGE_CONNECTION_STRING" \
        --query "[?starts_with(name, 'openclaw_backup_')].{name:name, lastModified:lastModified}" \
        --output json | \
        jq -r 'sort_by(.lastModified) | reverse | .[20:].[].name')
    
    for old_backup in $BACKUPS; do
        echo "Deleting old backup: $old_backup"
        az storage blob delete \
            --container-name "$BACKUP_CONTAINER" \
            --name "$old_backup" \
            --connection-string "$AZURE_STORAGE_CONNECTION_STRING"
    done
fi

echo ""
echo "=============================================="
echo "Backup complete!"
echo "=============================================="
