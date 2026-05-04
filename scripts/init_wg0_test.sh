#!/bin/bash
# Script tạo nhanh interface wg0 trên Linux/WSL2 để test Bot
set -e

echo "--- Đang tạo interface wg0 giả lập ---"
# Tạo link wireguard
sudo ip link add dev wg0 type wireguard || echo "Interface wg0 có thể đã tồn tại."

# Gán IP nội bộ cho server
sudo ip address add dev wg0 10.8.0.1/24 || true

# Tạo private key cho wg0 server
sudo wg genkey | sudo tee /tmp/server_private.key | wg pubkey | sudo tee /tmp/server_public.key > /dev/null
sudo wg set wg0 private-key /tmp/server_private.key

# Bật interface
sudo ip link set up dev wg0

echo "--- Bật wg0 THÀNH CÔNG ---"
echo "Bây giờ bạn có thể khởi động lại 'python3 main.py'"
