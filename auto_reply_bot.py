"""
🤖 AUTO REPLY BOT — Page Bí Quyết Giặt Sấy Dân Sinh
Tự động trả lời tin nhắn Messenger + gửi link cẩm nang Giặt Xả

Tách riêng khỏi facebook_bot.py gốc để dễ quản lý.
"""

import os
import threading
import json
import time
import requests
import logging
import sys
from dotenv import load_dotenv

# Tự động nạp .env ngay khi file được import
load_dotenv()

from flask import Flask, request
from knowledge_base import find_topic, get_answer, get_fun_reply
from knowledge_deep import find_deep_topic
from ai_engine import ask_gemini
from ai_engine_v2 import AIEngineV2, MODEL_CHAIN
from crm_store import CRMStore

ai_v2 = AIEngineV2()
crm_v2 = CRMStore()

# Setup logging to file (tránh OSError khi terminal mất)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),
        logging.StreamHandler(sys.stderr)
    ]
)
logger = logging.getLogger(__name__)

def safe_print(msg):
    """Print an toàn — nếu terminal mất thì ghi log thay."""
    try:
        print(msg, flush=True)
    except OSError:
        logger.info(msg)

# ============================================
# CẤU HÌNH
# ============================================

# Đọc từ .env hoặc đặt trực tiếp
PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN", "")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "biquyetgiatsay_verify_2026")
BOT_ENABLED = os.environ.get("BOT_ENABLED", "false").lower() == "true"

# Chống trùng message (Facebook retry khi webhook chậm)
PROCESSED_MSGS = set()

# Link tài liệu (thay link thật vào đây hoặc trong .env)
LINK_CAM_NANG_NUOC_GIAT = os.environ.get(
    "LINK_CAM_NANG_NUOC_GIAT",
    "https://drive.google.com/file/d/1GNM6781F7Tlr90y2YAZ4ZeMjid0LatED/view"
)
LINK_CAM_NANG_NUOC_XA = os.environ.get(
    "LINK_CAM_NANG_NUOC_XA",
    "https://drive.google.com/file/d/1t_XN1BcTiDXbeeKWBpqNI-C-aJR11Xns/view"
)

def get_api_url():
    token = os.environ.get("PAGE_ACCESS_TOKEN", "") or PAGE_ACCESS_TOKEN
    return f"https://graph.facebook.com/v21.0/me/messages?access_token={token}"

API_URL = get_api_url()

app = Flask(__name__)

# ============================================
# TIN NHẮN MẪU
# ============================================

# Tin chào mừng — Giọng Chuyên gia + Người Chăm sóc
MSG_CHAO_MUNG = (
    "Chào anh/chị! 👋\n\n"
    "Mình là Bí Quyết Giặt Sấy Dân Sinh — kênh chia sẻ kiến thức "
    "hoá chất giặt tẩy chuyên sâu, dành riêng cho anh chị chủ tiệm giặt.\n\n"
    "Mình có thể hỗ trợ anh/chị:\n"
    "🔬 Kiến thức hoá chất (nước giặt, nước xả, tẩy vết bẩn...)\n"
    "🔧 Mẹo vận hành máy giặt hiệu quả\n"
    "📊 Bảng định lượng tiết kiệm chi phí\n"
    "🏪 Kinh nghiệm vận hành tiệm giặt\n\n"
    "Hoặc gõ số để nhận tài liệu miễn phí:\n"
    "1️⃣ Cẩm nang Nước Giặt 2026 (49 trang)\n"
    "2️⃣ Cẩm nang Nước Xả 2026 (61 trang)\n"
    "3️⃣ Cả 2 bộ tài liệu\n\n"
    "Anh/chị cứ thoải mái hỏi, mình sẵn sàng hỗ trợ! 🙌"
)

# Tin gửi cẩm nang — Chân thành, tử tế, chia sẻ kiến thức free
MSG_GUI_NUOC_GIAT = (
    "📘 Cẩm nang Nước Giặt 2026 (49 trang) đây ạ:\n\n"
    f"👉 {LINK_CAM_NANG_NUOC_GIAT}\n\n"
    "Mở đọc trực tiếp trên điện thoại, không cần đăng nhập. "
    "Cuối mỗi chương có khung \"Ghi nhớ\" và bảng định lượng ml để tra nhanh.\n\n"
    "Mình gợi ý đọc trước:\n"
    "• Chương 2: Cơ chế tẩy rửa và 9 nhóm thành phần\n"
    "• Chương 4: Cách đọc nhãn và định lượng đúng\n\n"
    "Đọc xong có chỗ nào chưa rõ, anh/chị cứ nhắn tại đây ạ."
)

MSG_GUI_NUOC_XA = (
    "📗 Cẩm nang Nước Xả 2026 (61 trang) đây ạ:\n\n"
    f"👉 {LINK_CAM_NANG_NUOC_XA}\n\n"
    "Mở đọc trực tiếp trên điện thoại, không cần đăng nhập. Trong cẩm nang có:\n"
    "• So sánh Quats, Esterquats và Silicone\n"
    "• Bảng định lượng ml theo tải đồ\n"
    "• Cách phối hợp giặt và xả cho tiệm giặt\n\n"
    "Đọc xong có chỗ nào chưa rõ, anh/chị cứ nhắn tại đây ạ."
)

MSG_GUI_CA_HAI = (
    "📘📗 Trọn bộ 2 Cẩm nang Giặt Xả 2026 đây ạ:\n\n"
    f"1. Cẩm nang Nước Giặt (49 trang): {LINK_CAM_NANG_NUOC_GIAT}\n"
    f"2. Cẩm nang Nước Xả (61 trang): {LINK_CAM_NANG_NUOC_XA}\n\n"
    "Gợi ý đọc trước:\n"
    "• Nước Giặt: Chương 2 và 4 (cơ chế và định lượng)\n"
    "• Nước Xả: So sánh chất làm mềm và Bảng ml\n\n"
    "Tài liệu chia sẻ miễn phí cho anh/chị chủ tiệm giặt. "
    "Đọc xong có chỗ nào chưa rõ, anh/chị cứ nhắn tại đây ạ."
)

MSG_KHONG_HIEU = (
    "Cảm ơn anh/chị đã nhắn tin! 😊\n\n"
    "Mình có 2 bộ tài liệu miễn phí cho chủ tiệm giặt:\n"
    "1️⃣ Cẩm nang Nước Giặt\n"
    "2️⃣ Cẩm nang Nước Xả\n"
    "3️⃣ Cả 2 bộ\n\n"
    "Gõ số 1, 2 hoặc 3 để mình gửi link nhé!"
)

# ============================================
# BỘ HỘI THOẠI 1: khách bấm từ quảng cáo "nước xả sấy xong mất mùi"
# (xem Tin_Nhan_Tu_Dong_Cam_Nang_v2.md)
# ============================================
OUR_APP_ID = os.environ.get("META_APP_ID", "836681952645769")
HUMAN_PAUSE_SECONDS = 12 * 3600      # nhân viên đã trả lời thì tạm dừng bot
REMIND_AFTER_SECONDS = 20 * 3600     # nhắc nhẹ trước hạn 24 giờ của Messenger
STATE = {}                           # sender_id -> {"paused_until": ts, "timer": Timer}

FLOW_B1_OPEN = (
    "Dạ chào {ten} ạ. Nước xả mất mùi sau khi sấy là chuyện nhiều tiệm gặp. "
    "Để em gửi đúng phần cẩm nang giúp mình, tiệm mình đang gặp trường hợp nào ạ?"
)
FLOW_B1_OPEN_REPLIES = [
    ("🔥 Sấy xong là hết mùi", "FLOW_SAY_HET_MUI"),
    ("💧 Đồ có mùi ẩm, mùi máy", "FLOW_MUI_AM"),
    ("👃 Ướt thì thơm, khô thì mất mùi", "FLOW_KHO_MAT_MUI"),
    ("🤔 Em chưa rõ", "FLOW_CHUA_RO"),
]
FLOW_B1_SAY = (
    "Nhiệt sấy cao làm bay nhanh các hương liệu thường. Loại hương bọc vi nang chịu nhiệt tốt hơn "
    "vì chỉ vỡ dần khi mặc, khi gấp. Phần này có trong cẩm nang nước xả:\n"
    "📙 {xa}"
)
FLOW_B1_AM = (
    "Giặt nước lạnh lâu ngày, trong lồng và gioăng tích màng vi khuẩn, gây mùi và mùi này bám sang đồ. "
    "Cách đơn giản là mỗi tháng chạy một mẻ giặt rỗng ở 60 độ. Phần vệ sinh máy có trong cẩm nang nước giặt:\n"
    "📘 {giat}"
)
FLOW_B1_CHUNG = (
    "Thường là do ba chỗ: nhiệt sấy cao, lồng giặt còn cặn hóa chất, hoặc hương liệu thường dễ bay hơi. "
    "Em gửi mình cả hai cuốn để đối chiếu:\n"
    "📙 Cẩm nang Nước Xả: {xa}\n"
    "📘 Cẩm nang Nước Giặt: {giat}"
)
FLOW_B1_CHECK = (
    "Mình bấm xem mở được chưa ạ? Nếu mình mới nhận một cuốn, "
    "em gửi nốt cuốn còn lại cho đủ bộ nhé."
)
FLOW_B1_CHECK_REPLIES = [
    ("✅ Mở được rồi", "FLOW_OPENED"),
    ("📚 Gửi em đủ bộ", "FLOW_FULLSET"),
    ("❓ Em cần hỏi thêm", "FLOW_HELP"),
]
FLOW_B1_THANKS = "Dạ vâng ạ, mình đọc có chỗ nào chưa rõ cứ nhắn em nhé."
FLOW_B1_HELP = "Dạ mình cứ nhắn câu hỏi ở đây, bên kỹ thuật sẽ trả lời mình ạ."
FLOW_B1_REMIND = "Dạ em gửi lại {ten} cẩm nang để tiện đọc khi rảnh ạ. Có chỗ nào chưa rõ mình nhắn em nhé."
AD_TRIGGER_WORDS = ["mùi", "thơm", "sấy"]


def get_first_name(psid):
    """Lấy tên gọi của khách; không lấy được thì dùng 'anh/chị'."""
    try:
        token = os.environ.get("PAGE_ACCESS_TOKEN", "") or PAGE_ACCESS_TOKEN
        r = requests.get(f"https://graph.facebook.com/v21.0/{psid}",
                         params={"fields": "first_name", "access_token": token}, timeout=10).json()
        return r.get("first_name") or "anh/chị"
    except Exception:
        return "anh/chị"


def send_quick_replies(recipient_id, text, replies):
    """Gửi tin có nút trả lời nhanh (tối đa 13 nút)."""
    payload = {
        "recipient": {"id": recipient_id},
        "messaging_type": "RESPONSE",
        "message": {
            "text": text,
            "quick_replies": [{"content_type": "text", "title": t[:20], "payload": p} for t, p in replies],
        },
    }
    return requests.post(get_api_url(), json=payload, timeout=30)


def is_paused(sender_id):
    return STATE.get(sender_id, {}).get("paused_until", 0) > time.time()


def pause_bot(sender_id, seconds=HUMAN_PAUSE_SECONDS):
    st = STATE.setdefault(sender_id, {})
    st["paused_until"] = time.time() + seconds
    cancel_reminder(sender_id)


def cancel_reminder(sender_id):
    t = STATE.get(sender_id, {}).pop("timer", None)
    if t:
        t.cancel()


def schedule_reminder(sender_id, ten):
    """Nhắc nhẹ sau 20 giờ nếu khách chưa nhắn lại. Lưu trong bộ nhớ: restart server thì mất."""
    cancel_reminder(sender_id)
    def _remind():
        if not is_paused(sender_id):
            send_text(sender_id, FLOW_B1_REMIND.format(ten=ten))
    t = threading.Timer(REMIND_AFTER_SECONDS, _remind)
    t.daemon = True
    STATE.setdefault(sender_id, {})["timer"] = t
    t.start()


def flow_b1_start(sender_id):
    ten = get_first_name(sender_id)
    STATE.setdefault(sender_id, {})["ten"] = ten
    send_quick_replies(sender_id, FLOW_B1_OPEN.format(ten=ten), FLOW_B1_OPEN_REPLIES)


def handle_flow_payload(sender_id, payload):
    """Xử lý nút trả lời nhanh của bộ hội thoại 1. Trả True nếu đã xử lý."""
    xa, giat = LINK_CAM_NANG_NUOC_XA, LINK_CAM_NANG_NUOC_GIAT
    ten = STATE.get(sender_id, {}).get("ten") or "anh/chị"
    cancel_reminder(sender_id)
    if payload == "FLOW_SAY_HET_MUI":
        send_text(sender_id, FLOW_B1_SAY.format(xa=xa))
    elif payload == "FLOW_MUI_AM":
        send_text(sender_id, FLOW_B1_AM.format(giat=giat))
    elif payload in ("FLOW_KHO_MAT_MUI", "FLOW_CHUA_RO"):
        send_text(sender_id, FLOW_B1_CHUNG.format(xa=xa, giat=giat))
    elif payload == "FLOW_FULLSET":
        send_text(sender_id, MSG_GUI_CA_HAI)
        schedule_reminder(sender_id, ten)
        return True
    elif payload == "FLOW_OPENED":
        send_text(sender_id, FLOW_B1_THANKS)
        return True
    elif payload == "FLOW_HELP":
        send_text(sender_id, FLOW_B1_HELP)
        pause_bot(sender_id)
        return True
    else:
        return False
    time.sleep(1)
    send_quick_replies(sender_id, FLOW_B1_CHECK, FLOW_B1_CHECK_REPLIES)
    schedule_reminder(sender_id, ten)
    return True


def _notify_telegram_v2(text):
    tg_token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    tg_chat = os.environ.get("TELEGRAM_ALLOWED_CHAT_ID", "")
    if not tg_token or not tg_chat:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{tg_token}/sendMessage",
            json={"chat_id": tg_chat, "text": text[:4000], "disable_web_page_preview": True},
            timeout=10,
        )
    except Exception as e:
        safe_print(f"⚠️ Telegram notify error: {e}")


def _fetch_recent_history_v2(sender_id, fallback_text):
    """Kéo tối đa 15 tin nhắn gần nhất trực tiếp từ Graph API để không mất ngữ cảnh khi Render restart."""
    token = os.environ.get("PAGE_ACCESS_TOKEN", "") or PAGE_ACCESS_TOKEN
    page_id = os.environ.get("PAGE_ID", "1154541791077616")
    conv_id = ""
    customer_name = "Khách"
    msgs = []
    if token:
        try:
            r = requests.get(
                f"https://graph.facebook.com/v21.0/{page_id}/conversations",
                params={
                    "access_token": token,
                    "user_id": sender_id,
                    "fields": "id,participants,messages.limit(15){id,created_time,from,message,attachments{mime_type}}",
                },
                timeout=12,
            )
            data = r.json().get("data", [])
            if data:
                conv = data[0]
                conv_id = conv.get("id", "")
                for p in conv.get("participants", {}).get("data", []):
                    if p.get("id") != page_id:
                        customer_name = p.get("name") or customer_name
                for m in reversed(conv.get("messages", {}).get("data", [])):
                    txt = (m.get("message") or "").strip()
                    if "muốn gửi tin nhắn cho bạn. Đó có thể là tin nhắn quảng cáo" in txt:
                        continue
                    sid = m.get("from", {}).get("id", "")
                    msgs.append({
                        "role": "page" if sid == page_id else "customer",
                        "sender_name": m.get("from", {}).get("name", ""),
                        "time_vn": (m.get("created_time") or "")[:16],
                        "text": txt,
                        "has_attachment": bool(m.get("attachments", {}).get("data")),
                    })
        except Exception as e:
            safe_print(f"⚠️ Fetch history error: {e}")
    if not msgs:
        msgs = [{"role": "customer", "sender_name": customer_name, "time_vn": "", "text": fallback_text, "has_attachment": False}]
    return conv_id, customer_name, msgs


def _run_ai_v2(sender_id, text):
    """Chạy Bộ não AI v2.1: Hồ sơ CRM + 15 tin lịch sử + Smart Retrieval + Phân tích sâu."""
    try:
        # Refresh api_key từ env nếu Render vừa cập nhật
        ai_v2.api_key = os.environ.get("GEMINI_API_KEY", "") or ai_v2.api_key
        conv_id, name, recent_msgs = _fetch_recent_history_v2(sender_id, text)
        has_gb = any(
            m["role"] == "page" and ("drive.google.com/file/d/" in m["text"] or "Cẩm nang Nước Xả" in m["text"])
            for m in recent_msgs
        )
        profile = crm_v2.upsert_customer(
            sender_id, conv_id, name,
            {"has_sent_guidebook": True} if has_gb else None,
        )
        res = ai_v2.analyze_and_reply(profile, recent_msgs)
        if not res:
            return None
        analysis = res.get("analysis", {})
        updates = dict(analysis.get("profile_updates") or {})
        if analysis.get("next_stage"):
            updates["stage"] = analysis["next_stage"]
        if analysis.get("should_send_guidebook"):
            updates["has_sent_guidebook"] = True
        if analysis.get("need_human_takeover"):
            updates["human_takeover"] = True
            updates["human_reason"] = analysis.get("human_reason", "")
            pause_bot(sender_id)
        crm_v2.upsert_customer(sender_id, conv_id, name, updates)

        meta = res.get("_meta", {})
        bubbles = "\n".join(f"  {i+1}. {m}" for i, m in enumerate(res.get("messages", [])))
        flag = "🚨 CẦN NGƯỜI THẬT | " if analysis.get("need_human_takeover") else "🤖 Render v2.1 | "
        _notify_telegram_v2(
            f"{flag}{name} ({meta.get('model', '')})\n"
            f"• Vấn đề: {analysis.get('root_problem')}\n"
            f"• Giai đoạn: {analysis.get('next_stage')}\n"
            f"{bubbles}"
        )
        return res
    except Exception as e:
        safe_print(f"⚠️ _run_ai_v2 error: {e}")
        return None


# Từ khóa nhận diện
KEYWORDS_CAM_NANG = ["cẩm nang", "tài liệu", "cam nang", "tai lieu", "pdf", "sách", "sach", "link", "gửi", "gui"]
KEYWORDS_NUOC_GIAT = ["nước giặt", "nuoc giat", "giặt"]
KEYWORDS_NUOC_XA = ["nước xả", "nuoc xa", "xả"]


# ============================================
# WEBHOOK HANDLERS
# ============================================

@app.route("/health", methods=["GET"])
def health():
    """Health check — Render và self-ping dùng endpoint này."""
    return "OK", 200

@app.route("/status", methods=["GET"])
def status():
    """Kiểm tra chi tiết trạng thái hoạt động của Bot."""
    token = os.environ.get("PAGE_ACCESS_TOKEN", "") or PAGE_ACCESS_TOKEN
    key = os.environ.get("GEMINI_API_KEY", "")
    return {
        "status": "online",
        "version": "v2.1",
        "bot_enabled": BOT_ENABLED,
        "bot_name": "Bí Quyết Giặt Sấy Dân Sinh",
        "model_chain": [m for m, _ in MODEL_CHAIN],
        "facebook_token_configured": bool(token),
        "facebook_token_preview": f"{token[:8]}...{token[-6:]}" if token else None,
        "gemini_api_key_configured": bool(key),
    }, 200

@app.route("/", methods=["GET"])
@app.route("/webhook", methods=["GET"])
def verify():
    """Xác thực webhook với Facebook."""
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        safe_print("✅ Webhook verified!")
        return challenge, 200
    # Nếu không có params (truy cập trực tiếp) → trả 200 thay vì 403
    if not mode and not token:
        return "Bot is running 🤖", 200
    return "Forbidden", 403


def keep_alive():
    """Self-ping mỗi 14 phút — giữ Render free tier luôn thức."""
    url = os.environ.get("RENDER_EXTERNAL_URL", "")
    if not url:
        return  # Chỉ chạy trên Render, không chạy local
    while True:
        time.sleep(840)  # 14 phút
        try:
            requests.get(f"{url}/health", timeout=10)
        except Exception:
            pass


@app.route("/", methods=["POST"])
@app.route("/webhook", methods=["POST"])
def webhook():
    """Nhận và xử lý tin nhắn từ Messenger.
    Trả 200 NGAY → xử lý AI trong background thread."""
    if not BOT_ENABLED:
        safe_print("⏸️ Bot đang TẮT (BOT_ENABLED=false) — Bỏ qua tin nhắn để admin tự trả lời.")
        return "OK (Bot Paused)", 200

    data = request.get_json()

    if not data or data.get("object") != "page":
        return "Not a page event", 404

    for entry in data.get("entry", []):
        for event in entry.get("messaging", []):
            sender_id = event["sender"]["id"]

            # Tin do Page gửi đi (echo): nhân viên trả lời tay thì tạm dừng bot cho khách đó
            msg = event.get("message", {})
            if msg.get("is_echo"):
                if str(msg.get("app_id", "")) != str(OUR_APP_ID):
                    pause_bot(event.get("recipient", {}).get("id", ""))
                continue

            # Khách bấm nút trả lời nhanh của bộ hội thoại
            qr = msg.get("quick_reply", {}).get("payload") if msg else None
            if qr and qr.startswith("FLOW_"):
                if not is_paused(sender_id):
                    threading.Thread(target=handle_flow_payload, args=(sender_id, qr), daemon=True).start()
                continue

            # Xử lý tin nhắn text
            if "message" in event and "text" in event["message"]:
                msg_id = event["message"].get("mid", "")
                # Chống trùng: skip nếu đã xử lý message này
                if msg_id in PROCESSED_MSGS:
                    safe_print(f"⏭️ Skip duplicate: {msg_id[-8:]}")
                    continue
                PROCESSED_MSGS.add(msg_id)
                # Giữ cache nhỏ
                if len(PROCESSED_MSGS) > 500:
                    PROCESSED_MSGS.clear()

                text = event["message"]["text"].strip().lower()
                safe_print(f"📩 Nhận: '{text}' từ {sender_id}")
                # Xử lý trong background thread → không block webhook
                threading.Thread(
                    target=handle_message,
                    args=(sender_id, text),
                    daemon=True
                ).start()

            # Xử lý postback (nút bấm)
            elif "postback" in event:
                payload = event["postback"].get("payload", "")
                handle_postback(sender_id, payload)

    return "OK", 200


# ============================================
# XỬ LÝ TIN NHẮN
# ============================================

def handle_message(sender_id, text):
    """Gõ 1/2/3 → gửi link. Mọi thứ khác → Gemini AI trả lời (kèm fallback Knowledge Base khi AI lỗi)."""

    cancel_reminder(sender_id)
    if is_paused(sender_id):
        return

    # Khách bấm từ quảng cáo "nước xả mất mùi" → mở bộ hội thoại 1
    if any(w in text for w in AD_TRIGGER_WORDS) and not any(k in text for k in KEYWORDS_CAM_NANG):
        flow_b1_start(sender_id)
        return

    # Gõ số 1, 2, 3 → gửi link cẩm nang
    if text in ("1",):
        send_text(sender_id, MSG_GUI_NUOC_GIAT)
        return
    elif text in ("2",):
        send_text(sender_id, MSG_GUI_NUOC_XA)
        return
    elif text in ("3",):
        send_text(sender_id, MSG_GUI_CA_HAI)
        return

    # Khách xin cẩm nang/tài liệu → gửi ngay (Tin 2), không chờ AI
    if any(kw in text for kw in ("cẩm nang", "cam nang", "tài liệu", "tai lieu")):
        t2 = text.replace("giặt sấy", "").replace("giat say", "")  # "giặt sấy" là tên chung, không phải "nước giặt"
        co_giat = any(kw in t2 for kw in KEYWORDS_NUOC_GIAT)
        co_xa = any(kw in t2 for kw in KEYWORDS_NUOC_XA)
        if co_giat and not co_xa:
            send_text(sender_id, MSG_GUI_NUOC_GIAT)
        elif co_xa and not co_giat:
            send_text(sender_id, MSG_GUI_NUOC_XA)
        else:
            send_text(sender_id, MSG_GUI_CA_HAI)
        return

    # 🤖 ƯU TIÊN GỌI BỘ NÃO AI v2.1 (Phân tích sâu + Smart Retrieval + Tách đoạn ngắn)
    v2_result = _run_ai_v2(sender_id, text)
    if v2_result and v2_result.get("messages"):
        parts = v2_result["messages"]
        for i, part in enumerate(parts):
            send_text(sender_id, part)
            if i < len(parts) - 1:
                time.sleep(1.5)
        return

    # Fallback về ask_gemini v1 nếu v2 không khả dụng
    ai_response = ask_gemini(text, sender_id=sender_id)
    if not ai_response:
        time.sleep(2)
        ai_response = ask_gemini(text, sender_id=sender_id)

    if ai_response:
        parts = [p.strip() for p in ai_response.split("|||") if p.strip()]
        for i, part in enumerate(parts):
            send_text(sender_id, part)
            if i < len(parts) - 1:
                time.sleep(1)
        return

    # 📚 FALLBACK KHI GEMINI AI LỖI (Key hết hạn/leaked hoặc đứt kết nối)
    if any(kw in text for kw in KEYWORDS_CAM_NANG):
        if any(kw in text for kw in KEYWORDS_NUOC_GIAT) and not any(kw in text for kw in KEYWORDS_NUOC_XA):
            send_text(sender_id, MSG_GUI_NUOC_GIAT)
        elif any(kw in text for kw in KEYWORDS_NUOC_XA) and not any(kw in text for kw in KEYWORDS_NUOC_GIAT):
            send_text(sender_id, MSG_GUI_NUOC_XA)
        else:
            send_text(sender_id, MSG_GUI_CA_HAI)
        return

    deep_answer = find_deep_topic(text)
    if deep_answer:
        send_text(sender_id, deep_answer)
        return

    topic = find_topic(text)
    if topic:
        kb_answer = get_answer(topic)
        if kb_answer:
            send_text(sender_id, kb_answer)
            return

    if any(g in text for g in ["chào", "chao", "hi", "hello", "alo", "ad", "shop", "tư vấn", "tu van"]):
        send_text(sender_id, MSG_CHAO_MUNG)
    else:
        send_text(sender_id, get_fun_reply())


def handle_postback(sender_id, payload):
    """Xử lý khi user bấm nút."""
    if payload == "GET_NUOC_GIAT":
        send_text(sender_id, MSG_GUI_NUOC_GIAT)
    elif payload == "GET_NUOC_XA":
        send_text(sender_id, MSG_GUI_NUOC_XA)
    elif payload == "GET_CA_HAI":
        send_text(sender_id, MSG_GUI_CA_HAI)
    else:
        send_text(sender_id, MSG_CHAO_MUNG)


# ============================================
# GỬI TIN NHẮN
# ============================================

def send_text(recipient_id, text):
    """Gửi tin nhắn text đến user."""
    payload = {
        "recipient": {"id": recipient_id},
        "message": {"text": text},
        "messaging_type": "RESPONSE"
    }
    api_url = get_api_url()
    response = requests.post(api_url, json=payload)
    if response.status_code == 200:
        safe_print(f"✅ Sent to {recipient_id}")
    else:
        safe_print(f"❌ Error {response.status_code}: {response.text}")
    return response


def send_buttons(recipient_id, text, buttons):
    """Gửi tin nhắn có nút bấm."""
    payload = {
        "recipient": {"id": recipient_id},
        "message": {
            "attachment": {
                "type": "template",
                "payload": {
                    "template_type": "button",
                    "text": text,
                    "buttons": buttons
                }
            }
        },
        "messaging_type": "RESPONSE"
    }
    api_url = get_api_url()
    response = requests.post(api_url, json=payload)
    return response


# ============================================
# CHẠY
# ============================================

if __name__ == "__main__":
    # Load .env nếu có
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    os.environ[key.strip()] = value.strip()

        # Reload config sau khi đọc .env
        PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN", "")
        VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "biquyetgiatsay_verify_2026")
        LINK_CAM_NANG_NUOC_GIAT = os.environ.get("LINK_CAM_NANG_NUOC_GIAT", "")
        LINK_CAM_NANG_NUOC_XA = os.environ.get("LINK_CAM_NANG_NUOC_XA", "")

        # Cập nhật API URL và tin nhắn
        globals()["API_URL"] = f"https://graph.facebook.com/v21.0/me/messages?access_token={PAGE_ACCESS_TOKEN}"
    if not PAGE_ACCESS_TOKEN:
        safe_print("❌ Thiếu PAGE_ACCESS_TOKEN! Kiểm tra file .env")
        exit(1)

    safe_print("🤖 Bot Bí Quyết Giặt Sấy Dân Sinh đang chạy...")
    safe_print(f"   Token: ...{PAGE_ACCESS_TOKEN[-10:]}")
    safe_print(f"   Verify: {VERIFY_TOKEN}")

    # Giữ Render free tier luôn thức
    threading.Thread(target=keep_alive, daemon=True).start()

    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port, debug=(port == 8000))
