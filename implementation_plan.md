# Kế hoạch triển khai Hệ thống Capture IP qua Wireguard VPN & ChatBot

Dự án này nhằm xây dựng một hệ thống tự động cấp phát kết nối VPN Wireguard tạm thời, theo dõi lưu lượng truy cập dựa trên bộ lọc (filter) và gửi thông báo IP mục tiêu trực tiếp cho người dùng thông qua Telegram hoặc Discord.

## 1. Kiến trúc hệ thống (System Architecture)

Hệ thống được chia làm 4 khối chức năng chính:
- **Wireguard Manager:** Điều khiển server Wireguard (thêm/xóa peer, tạo QR).
- **ChatBot Interface:** Cổng giao tiếp với người dùng (Telegram/Discord).
- **Packet Sniffer:** Theo dõi interface mạng để bắt gói tin theo filter.
- **Session Controller:** Quản lý thời gian sống (TTL) của mỗi kết nối (10 phút).

## 2. Công nghệ sử dụng (Tech Stack)

| Thành phần | Công nghệ đề xuất |
| :--- | :--- |
| **Hệ điều hành** | Ubuntu/Debian (Linux) |
| **VPN** | Wireguard (wg-quick) |
| **Ngôn ngữ** | Python 3.10+ |
| **Cơ sở dữ liệu** | SQLite hoặc Redis (Lưu mapping IP <-> User) |
| **Thư viện Bot** | `python-telegram-bot` hoặc `discord.py` |
| **Bắt gói tin** | `scapy` hoặc `tcpdump` subprocess |

## 3. Các giai đoạn triển khai (Phased Implementation)

### Giai đoạn 1: Thiết lập nền tảng VPN Wireguard (Tự động hóa)
- Xây dựng các script shell (`.sh`) để:
    - Cài đặt Wireguard và các công cụ bổ trợ (`iptables`, `qrcode-terminal`, `python3-pip`).
    - Tự động cấu hình `sysctl` cho IP Forwarding.
    - Tạo cấu hình server gốc (`/etc/wireguard/wg0.conf`) với các quy tắc NAT (PostUp/PostDown).
- Viết module Python quản lý Peer (sinh key, thêm peer vào server).

### Giai đoạn 2: Phát triển ChatBot & Mapping User
- Đăng ký Bot và tích hợp API.
- Xây dựng lệnh `/getvpn`:
    1. Kiểm tra giới hạn (mỗi user chỉ 1 session).
    2. Cấp phát một IP nội bộ trống (ví dụ: `10.8.0.x`).
    3. Lưu thông tin vào DB: `UserID | WireguardIP | StartTime`.
    4. Trả về ảnh QR Code cho người dùng.

### Giai đoạn 3: Module Capture & Filter linh hoạt
- Xây dựng module Sniffer hỗ trợ nạp bộ lọc (filters) từ file cấu hình (`filters.yaml`) hoặc Database.
- Cho phép thay đổi bộ lọc mà không cần khởi động lại dịch vụ capture.
- Sử dụng Scapy hoặc lắng nghe stdout từ `tcpdump` trên interface `wg0`.
- **Logic đối chiếu:**
    - Khi bắt được gói tin: Lấy `Source_IP` (của người dùng) và `Dest_IP` (mục tiêu).
    - Tra cứu DB xem `Source_IP` thuộc về `UserID` nào.
    - Gửi thông báo đến User qua Bot: "Phát hiện kết nối tới IP: x.x.x.x".

### Giai đoạn 4: Tự động ngắt kết nối & Dọn dẹp
- Xây dựng tiến trình chạy ngầm (Background Worker):
    - Quét DB mỗi 30 giây.
    - Tìm các session có `StartTime` cũ hơn 10 phút.
    - Chạy lệnh `wg set wg0 peer <PUB_KEY> remove` để ngắt kết nối.
    - Xóa session khỏi DB và thông báo cho người dùng.

## 4. Luồng dữ liệu (Data Flow)

1. **User** -> `/getvpn` -> **Bot**
2. **Bot** -> **Wireguard** (Tạo Peer) -> **DB** (Lưu User <-> IP)
3. **Bot** -> **User** (Gửi QR Code)
4. **User** (Kết nối VPN & Truy cập web) -> **Wireguard Interface**
5. **Sniffer** (Phát hiện IP đúng Filter) -> **DB** (Tìm User)
6. **Bot** -> **User** (Báo cáo IP mục tiêu)
7. **Timeout (10p)** -> **Wireguard** (Xóa Peer) -> **Bot** (Thông báo hết hạn)

## 5. Lưu ý quan trọng
- **Bảo mật:** Đảm bảo các peer không thể truy cập lẫn nhau trong mạng nội bộ VPN (Client Isolation).
- **Hiệu năng:** Nếu số lượng người dùng lớn, cần tối ưu Sniffer bằng cách sử dụng `eBPF` thay vì Python thuần.
- **IP Pool:** Cần cơ chế quản lý danh sách IP khả dụng để tránh cấp trùng IP khi session cũ chưa hết hạn.
