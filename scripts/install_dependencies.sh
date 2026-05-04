#!/bin/bash

# Script cài đặt Wireguard và các thành phần phụ trợ
set -e

echo "--- Đang cập nhật hệ thống ---"
sudo apt update && sudo apt upgrade -y

echo "--- Cài đặt Wireguard, Iptables và Qrencode ---"
sudo apt install -y wireguard iptables qrencode python3-pip

echo "--- Tạo thư mục lưu trữ key và cấu hình ---"
sudo mkdir -p /etc/wireguard/peers
sudo chmod 700 /etc/wireguard/peers

echo "--- Cài đặt các thư viện Python cần thiết ---"
pip3 install pyyaml scapy python-telegram-bot qrcode[pil] python-dotenv

echo "--- Hoàn tất cài đặt cơ bản ---"
