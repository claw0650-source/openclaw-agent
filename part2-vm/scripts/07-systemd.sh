#!/bin/bash
set -e

SERVICE_FILE=/etc/systemd/system/openclaw.service

echo "Creating systemd service for OpenClaw Gateway..."

sudo tee $SERVICE_FILE > /dev/null <<EOF
[Unit]
Description=OpenClaw Gateway
After=network.target

[Service]
Type=simple
User=azureuser
WorkingDirectory=/home/azureuser/openclaw/gateway
EnvironmentFile=/etc/environment
ExecStart=$(which openclaw) start --config /home/azureuser/openclaw/gateway/openclaw.json
Restart=always
RestartSec=10
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable openclaw.service
sudo systemctl start openclaw.service
sudo systemctl status openclaw.service --no-pager
echo "OpenClaw service started!"
