import logging
import asyncio
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from src.wg_manager import WGManager
from src.database import Database
from src.sniffer import Sniffer
import os
from dotenv import load_dotenv

# Nạp cấu hình từ file .env
load_dotenv()

# Cấu hình logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# Lấy cấu hình từ biến môi trường
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")

wg = WGManager()
db = Database()
sniffer = Sniffer()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.message.chat_id)
    username = update.message.from_user.username or update.message.from_user.first_name
    
    if db.is_user_active(chat_id):
        await update.message.reply_text("Tài khoản của bạn đã được kích hoạt! Gõ /getvpn để nhận mã QR.")
    else:
        db.add_user_request(chat_id, username)
        await update.message.reply_text(f"Chào mừng {username}! Tài khoản của bạn đang chờ Admin phê duyệt.\nID của bạn: `{chat_id}`", parse_mode='Markdown')
        # Thông báo cho Admin (tùy chọn)
        if ADMIN_ID != "YOUR_ADMIN_CHAT_ID":
            try:
                await context.bot.send_message(chat_id=ADMIN_ID, text=f"Yêu cầu phê duyệt mới:\nUser: {username}\nID: `{chat_id}`", parse_mode='Markdown')
            except:
                pass

async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.message.chat_id)
    if chat_id != ADMIN_ID:
        return # Không phản hồi nếu không phải Admin

    if not context.args:
        await update.message.reply_text("Sử dụng: /approve <user_id>")
        return

    target_id = context.args[0]
    db.approve_user(target_id)
    await update.message.reply_text(f"Đã kích hoạt người dùng: {target_id}")
    try:
        await context.bot.send_message(chat_id=target_id, text="Chúc mừng! Tài khoản của bạn đã được Admin kích hoạt. Bạn có thể sử dụng /getvpn ngay bây giờ.")
    except:
        pass

async def get_vpn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.message.chat_id)
    
    if not db.is_user_active(chat_id):
        await update.message.reply_text("Tài khoản của bạn chưa được kích hoạt. Vui lòng chờ Admin phê duyệt.")
        return

    await update.message.reply_text("Đang tạo kết nối VPN cho bạn, vui lòng đợi...")
    
    qr_path, ip = wg.add_peer(chat_id)
    
    if qr_path:
        with open(qr_path, 'rb') as photo:
            await update.message.reply_photo(photo=photo, caption=f"VPN của bạn đã sẵn sàng!\nIP cấp phát: {ip}\nThời gian: 10 phút.")
    else:
        await update.message.reply_text("Có lỗi xảy ra khi tạo VPN.")

async def cleanup_worker(app):
    """Vòng lặp kiểm tra và xóa session hết hạn"""
    while True:
        expired = db.get_expired_sessions()
        for chat_id, ip, pubkey in expired:
            logging.info(f"Session expired for {chat_id} (IP: {ip})")
            if wg.remove_peer(pubkey, chat_id):
                try:
                    await app.bot.send_message(chat_id=chat_id, text="VPN của bạn đã hết hạn (10 phút) và đã bị ngắt kết nối.")
                except:
                    pass
        await asyncio.sleep(60)

main_loop = None # Biến lưu trữ event loop chính

def sniffer_callback(chat_id, src_ip, dst_ip):
    """Callback khi bắt được gói tin đúng filter"""
    print(f"Captured: {src_ip} -> {dst_ip} for User {chat_id}")
    global main_loop
    if main_loop and application:
        # Chuyển lệnh gửi tin nhắn vào event loop chính của Bot
        asyncio.run_coroutine_threadsafe(
            application.bot.send_message(
                chat_id=chat_id, 
                text=f"🚨 **Phát hiện truy cập khớp với filter!**\n- VPN IP của bạn: `{src_ip}`\n- IP Mục tiêu: `{dst_ip}`", 
                parse_mode='Markdown'
            ),
            main_loop
        )

if __name__ == '__main__':
    application = ApplicationBuilder().token(BOT_TOKEN).build()
    
    # Lưu lại event loop hiện tại để Thread khác có thể gọi vào
    main_loop = asyncio.get_event_loop()
    
    # Gán callback cho sniffer
    sniffer.set_callback(sniffer_callback)
    sniffer.start()
    
    # Handlers
    application.add_handler(CommandHandler('start', start))
    application.add_handler(CommandHandler('getvpn', get_vpn))
    application.add_handler(CommandHandler('approve', approve))
    
    # Chạy worker dọn dẹp trong event loop
    loop = asyncio.get_event_loop()
    loop.create_task(cleanup_worker(application))
    
    print("Bot is running...")
    application.run_polling()
