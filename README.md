# Wireguard IP Capture Bot

Hệ thống tự động cấp phát VPN Wireguard tạm thời và capture IP theo bộ lọc.

## Tính năng
- Cấp mã QR kết nối VPN qua Telegram Bot.
- Tự động ngắt kết nối (Disconnect peer) sau 10 phút.
- Capture IP dựa trên bộ lọc động từ file cấu hình.
- Thông báo IP capture được trực tiếp cho người dùng.

## Cấu trúc thư mục
- `scripts/`: Chứa các script cài đặt hệ thống.
- `config/`: Chứa file `filters.yaml` để quản lý các luật capture.
- `src/`: Mã nguồn Python xử lý Database, VPN và Sniffer.
- `data/`: Nơi lưu trữ Database SQLite và mã QR (tự động tạo).

## Hướng dẫn cài đặt

1. **Cài đặt môi trường:**
   ```bash
   chmod +x scripts/*.sh
   ./scripts/install_dependencies.sh
   ./scripts/setup_network.sh
   ```

2. **Cấu hình:**
   - Thay đổi Bot Token trong `main.py`.
   - Chỉnh sửa luật capture trong `config/filters.yaml`.

3. **Chạy ứng dụng:**
   ```bash
   python3 main.py
   ```

## Lưu ý
- Server cần chạy Linux và có quyền root để điều khiển Wireguard.
- Interface Wireguard mặc định là `wg0`.
