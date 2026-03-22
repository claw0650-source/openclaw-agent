#!/bin/bash
set -e

echo "Setting up swap on OS disk..."

# zram config limits to 512M
echo -e "vm.swappiness=10" | sudo tee -a /etc/sysctl.conf
sudo sysctl -p

if [ ! -f /swapfile ]; then
    sudo fallocate -l 3G /swapfile
    sudo chmod 600 /swapfile
    sudo mkswap /swapfile
    sudo swapon /swapfile
    echo "/swapfile none swap sw 0 0" | sudo tee -a /etc/fstab
fi

swapon --show
echo "Swap setup complete!"
