import yaml
from scapy.all import sniff, IP, TCP, UDP
from src.database import Database
import threading
import time

class Sniffer:
    def __init__(self, interface="wg0", config_path="config/filters.yaml"):
        self.interface = interface
        self.config_path = config_path
        self.db = Database()
        self.filters = []
        self.callback = None
        self.notified_pairs = {} # Cache lưu thời điểm đã gửi thông báo: (chat_id, dst_ip): timestamp
        self.load_filters()

    def load_filters(self):
        try:
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
                self.filters = [f['rule'] for f in config.get('filters', []) if f.get('enabled', True)]
            print(f"Loaded filters: {self.filters}")
        except Exception as e:
            print(f"Error loading filters: {e}")

    def set_callback(self, callback):
        self.callback = callback

    def packet_callback(self, packet):
        if IP in packet:
            src_ip = packet[IP].src
            dst_ip = packet[IP].dst
            
            # Kiểm tra xem Source IP có phải là một VPN client đang hoạt động không
            chat_id = self.db.get_session_by_ip(src_ip)
            
            if chat_id:
                # Rate limit: Chỉ thông báo 1 lần mỗi phút cho cùng 1 Destination IP
                now = time.time()
                cache_key = (chat_id, dst_ip)
                if cache_key in self.notified_pairs:
                    if now - self.notified_pairs[cache_key] < 60:
                        return # Bỏ qua nếu đã thông báo trong 60s qua
                
                self.notified_pairs[cache_key] = now
                
                if self.callback:
                    self.callback(chat_id, src_ip, dst_ip)

    def start(self):
        # Kết hợp các rule thành 1 chuỗi BPF filter
        bpf_filter = " or ".join([f"({r})" for r in self.filters]) if self.filters else ""
        
        print(f"Starting sniffer on {self.interface} with filter: {bpf_filter}")
        
        # Chạy sniffer trong một thread riêng để không block Bot
        def run():
            try:
                sniff(iface=self.interface, filter=bpf_filter, prn=self.packet_callback, store=0)
            except Exception as e:
                print(f"❌ [LỖI SNIFFER]: Không thể lắng nghe trên interface '{self.interface}'. Chi tiết: {e}")
                print(f"💡 Gợi ý: Hãy chạy script ./scripts/init_wg0_test.sh để tạo nhanh interface wg0.")
        
        thread = threading.Thread(target=run)
        thread.daemon = True
        thread.start()

    def reload_loop(self):
        # Thread kiểm tra và nạp lại filter mỗi 1 phút
        def run():
            while True:
                time.sleep(60)
                self.load_filters()
                # Lưu ý: sniff() của scapy không dễ để cập nhật filter giữa chừng
                # Trong thực tế có thể cần khởi động lại thread sniff
        
        thread = threading.Thread(target=run)
        thread.daemon = True
        thread.start()
