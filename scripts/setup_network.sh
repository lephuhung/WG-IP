#!/bin/bash

# Script cấu hình IP Forwarding cho VPN
echo "--- Đang kích hoạt IP Forwarding ---"

# Kích hoạt ngay lập tức
sudo sysctl -w net.ipv4.ip_forward=1

# Lưu cấu hình vĩnh viễn
if ! grep -q "net.ipv4.ip_forward=1" /etc/sysctl.conf; then
    echo "net.ipv4.ip_forward=1" | sudo tee -a /etc/sysctl.conf
    echo "Đã thêm net.ipv4.ip_forward=1 vào /etc/sysctl.conf"
else
    echo "IP Forwarding đã được cấu hình trước đó."
fi

sudo sysctl -p

echo "--- Đã hoàn thành cấu hình mạng ---"
