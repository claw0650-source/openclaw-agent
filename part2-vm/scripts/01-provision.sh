#!/bin/bash
set -e

echo "Provisioning basic packages..."
sudo apt-get update
sudo apt-get install -y curl git ufw nginx zram-config python3.11 \
     software-properties-common ca-certificates apt-transport-https \
     poppler-utils tesseract-ocr python3-pip

# Add node 20
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt-get install -y nodejs

# Add gh CLI
curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | sudo dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg \
&& sudo chmod go+r /usr/share/keyrings/githubcli-archive-keyring.gpg \
&& echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | sudo tee /etc/apt/sources.list.d/github-cli.list > /dev/null \
&& sudo apt update \
&& sudo apt install gh -y

# Check password auth
if grep -q "^PasswordAuthentication yes" /etc/ssh/sshd_config; then
  sudo sed -i 's/^PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config
  sudo systemctl restart ssh
fi

echo "Packages installed."
