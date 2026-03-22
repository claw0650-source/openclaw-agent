#!/bin/bash
# OpenClaw Memory Stack Installation Script
# Installs Python packages and sets up KEEPER systemd timer
#
# Usage:
#   sudo ./install-memory.sh
#
# Prerequisites:
#   - Python 3.11+
#   - pip
#   - Azure CLI (optional, for backup.sh)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PART5_DIR="$(dirname "$SCRIPT_DIR")"
INSTALL_DIR="/opt/openclaw/part5-memory"

echo "=============================================="
echo "OpenClaw Memory Stack Installation"
echo "=============================================="
echo "Installing to: $INSTALL_DIR"
echo ""

# Create installation directory
sudo mkdir -p "$INSTALL_DIR"

# Copy files
echo "Copying files..."
sudo cp -r "$PART5_DIR"/* "$INSTALL_DIR/"
sudo chown -R $USER:$USER "$INSTALL_DIR"

# Install Python packages
echo ""
echo "Installing Python packages..."
pip3 install --user \
    psycopg2-binary \
    snowflake-connector-python \
    snowflake-ml-python \
    pymongo \
    upstash-redis \
    azure-data-tables \
    azure-storage-blob \
    httpx

# Verify installations
echo ""
echo "Verifying installations..."
python3 -c "import psycopg2; print('  psycopg2: OK')"
python3 -c "import snowflake.connector; print('  snowflake-connector: OK')"
python3 -c "import pymongo; print('  pymongo: OK')"
python3 -c "from upstash_redis import Redis; print('  upstash-redis: OK')"
python3 -c "from azure.data.tables import TableServiceClient; print('  azure-data-tables: OK')"
python3 -c "from azure.storage.blob import BlobServiceClient; print('  azure-storage-blob: OK')"
python3 -c "import httpx; print('  httpx: OK')"

# Install systemd timer
echo ""
echo "Setting up KEEPER systemd timer..."

# Copy service file
sudo cp "$INSTALL_DIR/scripts/keeper_cron.service" /etc/systemd/system/
sudo cp "$INSTALL_DIR/scripts/keeper_cron.timer" /etc/systemd/system/

# Reload systemd
sudo systemctl daemon-reload

# Enable timer
sudo systemctl enable keeper-cron.timer
sudo systemctl start keeper-cron.timer

# Verify timer
echo ""
echo "Timer status:"
systemctl status keeper-cron.timer --no-pager || true

# List timers
echo ""
echo "Active timers:"
systemctl list-timers --no-pager | grep keeper || true

# Make backup.sh executable
chmod +x "$INSTALL_DIR/scripts/backup.sh"

# Create environment file template
echo ""
echo "Creating environment file template..."
cat << 'EOF' | sudo tee /etc/openclaw-memory.env > /dev/null
# OpenClaw Memory Stack Environment Variables
# Copy this file and fill in your values

# Upstash Redis
REDIS_REST_URL=
REDIS_REST_TOKEN=

# Neon Postgres (Azure East US 2)
NEON_DATABASE_URL=

# Snowflake (Azure East US 2)
SF_ACCOUNT=
SF_PAT=

# MongoDB Atlas
MONGODB_URI=

# Azure Storage (Table + Blob)
AZURE_STORAGE_CONNECTION_STRING=

# Mistral API (for KEEPER compression)
MISTRAL_KEY_1=
MISTRAL_KEY_2=

# Telegram (for daily digest)
BOT_TOKEN=
CHAT_ID=

# OpenClaw workspace location
OPENCLAW_WORKSPACE_BASE=/home/azureuser/.openclaw
EOF

echo ""
echo "Environment file template created: /etc/openclaw-memory.env"
echo "Please edit this file with your credentials"

# Add to /etc/environment
echo ""
echo "Adding environment variables to /etc/environment..."
if ! grep -q "REDIS_REST_URL" /etc/environment 2>/dev/null; then
    echo "# OpenClaw Memory Stack" | sudo tee -a /etc/environment
    echo "OPENCLAW_WORKSPACE_BASE=/home/azureuser/.openclaw" | sudo tee -a /etc/environment
fi

echo ""
echo "=============================================="
echo "Installation complete!"
echo "=============================================="
echo ""
echo "Next steps:"
echo "1. Edit /etc/openclaw-memory.env with your credentials"
echo "2. Source the env file: source /etc/openclaw-memory.env"
echo "3. Test connections: python3 $INSTALL_DIR/db/test_all_connections.py"
echo "4. Run KEEPER dry-run: python3 $INSTALL_DIR/scripts/keeper_cron.py --dry-run"
echo ""
echo "To manually trigger KEEPER:"
echo "  sudo systemctl start keeper-cron.service"
echo ""
echo "To view KEEPER logs:"
echo "  journalctl -u keeper-cron.service -f"
