#!/bin/bash
set -e

echo "Installing OpenClaw globally..."
sudo npm install -g @openclaw/gateway --unsafe-perm=true

echo "Creating configurations..."
mkdir -p /home/azureuser/openclaw/gateway
cp /home/azureuser/openclaw/part2-vm/config/openclaw.json /home/azureuser/openclaw/gateway/openclaw.json

echo "Setting up SOUL.md strict permissions..."
# Create a dummy soul.md if it doesn't exist
touch /home/azureuser/openclaw/SOUL.md
# strict locking
sudo chattr +i /home/azureuser/openclaw/SOUL.md || echo "chattr failed (maybe not supported on this FS), using chmod"
chmod 444 /home/azureuser/openclaw/SOUL.md

echo "OpenClaw installed."
