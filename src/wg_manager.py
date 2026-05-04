import subprocess
import os
import qrcode
import threading
from src.database import Database

class WGManager:
    def __init__(self, interface="wg0", network="10.8.0.0/24"):
        self.interface = interface
        self.network_prefix = "10.8.0."
        self.server_pubkey = self._get_server_pubkey()
        self.server_endpoint = self._get_public_ip() + ":51820"
        self.db = Database()
        self.lock = threading.Lock()

    def _get_server_pubkey(self):
        try:
            return subprocess.check_output(f"sudo wg show {self.interface} public-key", shell=True).decode().strip()
        except:
            return "SERVER_PUBLIC_KEY_PLACEHOLDER"

    def _get_public_ip(self):
        try:
            return subprocess.check_output("curl -s https://ifconfig.me", shell=True).decode().strip()
        except:
            return "YOUR_SERVER_IP"

    def generate_keys(self):
        privkey = subprocess.check_output("wg genkey", shell=True).decode().strip()
        pubkey = subprocess.check_output(f"echo '{privkey}' | wg pubkey", shell=True).decode().strip()
        return privkey, pubkey

    def find_available_ip(self):
        active_ips = self.db.get_all_active_ips()
        for i in range(2, 255):
            ip = f"{self.network_prefix}{i}"
            if ip not in active_ips:
                return ip
        return None

    def add_peer(self, chat_id):
        with self.lock:
            privkey, pubkey = self.generate_keys()
            ip = self.find_available_ip()
            
            if not ip:
                return None, "No available IP"

        # Thêm peer vào Wireguard ngay lập tức
        subprocess.run(f"sudo wg set {self.interface} peer {pubkey} allowed-ips {ip}/32", shell=True, check=True)
        
        # Lưu vào DB
        self.db.add_session(chat_id, ip, pubkey)

        # Tạo file config cho client
        config = f"""[Interface]
PrivateKey = {privkey}
Address = {ip}/32
DNS = 8.8.8.8

[Peer]
PublicKey = {self.server_pubkey}
Endpoint = {self.server_endpoint}
AllowedIPs = 0.0.0.0/0
PersistentKeepalive = 25
"""
        # Tạo mã QR
        qr_path = f"data/qrcodes/{chat_id}.png"
        os.makedirs(os.path.dirname(qr_path), exist_ok=True)
        img = qrcode.make(config)
        img.save(qr_path)

        return qr_path, ip

    def remove_peer(self, pubkey, chat_id):
        try:
            subprocess.run(f"sudo wg set {self.interface} peer {pubkey} remove", shell=True, check=True)
            self.db.remove_session(chat_id)
            return True
        except:
            return False
