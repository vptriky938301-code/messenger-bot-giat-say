"""
Bot Worker v2.1 — Page Bí Quyết Giặt Sấy Dân Sinh (Polling + Debounce + Anti-Conflict + Telegram).

Cách dùng:
  python3 bot_worker.py --dry-run-recent 5        # Chạy thử phân tích sâu trên 5 hội thoại gần nhất (KHÔNG gửi)
  python3 bot_worker.py --once                    # Quét 1 vòng (theo BOT_MODE trong .env: semi_auto hoặc auto)
  python3 bot_worker.py --loop --interval 60      # Chạy nền liên tục mỗi 60 giây
  python3 bot_worker.py --pending                 # Xem các bản nháp đang chờ duyệt
  python3 bot_worker.py --approve <draft_id>      # Duyệt & gửi bản nháp ra Messenger
  python3 bot_worker.py --reject <draft_id>       # Hủy bản nháp
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from ai_engine_v2 import AIEngineV2, load_env
from crm_store import CRMStore

BASE_DIR = Path(__file__).resolve().parent
GRAPH_API = "https://graph.facebook.com/v21.0"
VN_TZ = timezone(timedelta(hours=7))

DEBOUNCE_SECONDS = 45
ADMIN_COOLDOWN_MINUTES = 60
MAX_WINDOW_HOURS = 23


def parse_fb_time(ts_str: str) -> datetime:
    # Ví dụ: "2026-12-24T02:01:55+0000"
    return datetime.strptime(ts_str, "%Y-%m-%dT%H:%M:%S%z")


def to_vn_str(dt: datetime) -> str:
    return dt.astimezone(VN_TZ).strftime("%d/%m %H:%M")


class BotWorker:
    def __init__(self, mode_override: Optional[str] = None):
        self.env = load_env()
        self.page_id = self.env.get("PAGE_ID", "1154541791077616")
        self.page_token = self.env.get("PAGE_ACCESS_TOKEN", "")
        self.tg_token = self.env.get("TELEGRAM_BOT_TOKEN", "")
        self.tg_chat_id = self.env.get("TELEGRAM_ALLOWED_CHAT_ID", "")
        self.mode = (mode_override or self.env.get("BOT_MODE", "semi_auto")).strip().lower()
        self.crm = CRMStore()
        self.ai = AIEngineV2()

    # ---------- Meta Graph API ----------
    def fetch_conversations(self, limit: int = 12) -> List[Dict[str, Any]]:
        url = f"{GRAPH_API}/{self.page_id}/conversations"
        params = {
            "access_token": self.page_token,
            "fields": (
                "id,updated_time,unread_count,participants,"
                "messages.limit(15){id,created_time,from,message,attachments{mime_type}}"
            ),
            "limit": limit,
        }
        r = requests.get(url, params=params, timeout=25)
        r.raise_for_status()
        return r.json().get("data", [])

    def send_messenger_bubbles(self, recipient_id: str, messages: List[str]) -> List[str]:
        """Gửi lần lượt từng bong bóng tin nhắn ngắn, cách nhau 2 giây."""
        url = f"{GRAPH_API}/{self.page_id}/messages"
        sent_ids: List[str] = []
        for idx, text in enumerate(messages):
            payload = {
                "recipient": {"id": recipient_id},
                "messaging_type": "RESPONSE",
                "message": {"text": text},
            }
            r = requests.post(url, params={"access_token": self.page_token}, json=payload, timeout=20)
            body = r.json()
            if "message_id" in body:
                sent_ids.append(body["message_id"])
            else:
                print(f"⚠️ Lỗi gửi tin #{idx+1} tới {recipient_id}: {body}")
            if idx < len(messages) - 1:
                time.sleep(2.0)
        return sent_ids

    # ---------- Telegram Notification (chỉ dùng sendMessage, không xung đột getUpdates) ----------
    def notify_telegram(self, text: str) -> None:
        if not self.tg_token or not self.tg_chat_id:
            return
        url = f"https://api.telegram.org/bot{self.tg_token}/sendMessage"
        try:
            requests.post(
                url,
                json={"chat_id": self.tg_chat_id, "text": text[:4000], "disable_web_page_preview": True},
                timeout=15,
            )
        except Exception as e:
            print(f"⚠️ Lỗi gửi Telegram: {e}")

    # ---------- Parsing & Safety Guards ----------
    def _extract_customer_and_msgs(self, conv: Dict[str, Any]):
        parts = conv.get("participants", {}).get("data", [])
        cust = next((p for p in parts if p.get("id") != self.page_id), None)
        if not cust:
            return None, []
        raw_msgs = conv.get("messages", {}).get("data", [])
        # Graph API trả từ mới -> cũ; đảo lại thành cũ -> mới
        norm_msgs = []
        for m in reversed(raw_msgs):
            sender_id = m.get("from", {}).get("id", "")
            sender_name = m.get("from", {}).get("name", "")
            dt = parse_fb_time(m["created_time"])
            text = (m.get("message") or "").strip()
            # Bỏ qua tin hệ thống của Facebook ("muốn gửi tin nhắn cho bạn...")
            if "muốn gửi tin nhắn cho bạn. Đó có thể là tin nhắn quảng cáo" in text:
                continue
            if "đã trả lời tin nhắn chào mừng tự động của bạn" in text:
                continue
            atts = m.get("attachments", {}).get("data", [])
            norm_msgs.append(
                {
                    "id": m["id"],
                    "role": "page" if sender_id == self.page_id else "customer",
                    "sender_name": sender_name,
                    "dt": dt,
                    "time_vn": to_vn_str(dt),
                    "text": text,
                    "has_attachment": bool(atts),
                }
            )
        return cust, norm_msgs

    def _detect_guidebook_already_sent(self, msgs: List[Dict[str, Any]]) -> bool:
        for m in msgs:
            if m["role"] == "page" and ("drive.google.com/file/d/" in m["text"] or "Cẩm nang Nước Xả" in m["text"]):
                return True
        return False

    def _admin_recently_replied(self, profile: Dict[str, Any], msgs: List[Dict[str, Any]], now_utc: datetime) -> bool:
        bot_ids = set(profile.get("last_bot_msg_ids") or [])
        for m in reversed(msgs):
            if m["role"] == "page":
                age_min = (now_utc - m["dt"]).total_seconds() / 60.0
                if age_min <= ADMIN_COOLDOWN_MINUTES and m["id"] not in bot_ids:
                    # Bỏ qua lời chào tự động của Meta
                    if "Chào " in m["text"] and "áo lông vũ" in m["text"]:
                        continue
                    if "cảm ơn bạn đã liên hệ với chúng tôi" in m["text"]:
                        continue
                    return True
                break
        return False

    # ---------- Main Processing ----------
    def process_once(self) -> None:
        now_utc = datetime.now(timezone.utc)
        convs = self.fetch_conversations(limit=12)
        for conv in convs:
            cust, msgs = self._extract_customer_and_msgs(conv)
            if not cust or not msgs:
                continue
            psid = cust["id"]
            name = cust.get("name", "Khách")
            conv_id = conv["id"]

            last_msg = msgs[-1]
            # Chỉ xử lý khi tin nhắn CUỐI CÙNG là của khách
            if last_msg["role"] != "customer":
                continue

            age_sec = (now_utc - last_msg["dt"]).total_seconds()
            if age_sec < DEBOUNCE_SECONDS:
                print(f"⏳ [{name}] Mới nhắn {int(age_sec)}s (<{DEBOUNCE_SECONDS}s) — chờ gom tin...")
                continue
            if age_sec > MAX_WINDOW_HOURS * 3600:
                continue

            profile = self.crm.upsert_customer(
                psid, conv_id, name,
                {"has_sent_guidebook": True} if self._detect_guidebook_already_sent(msgs) else None,
            )

            if profile.get("last_processed_msg_id") == last_msg["id"]:
                continue
            if self.crm.has_pending_for_msg(last_msg["id"]):
                continue
            if profile.get("human_takeover"):
                print(f"🛑 [{name}] Đang bật chế độ Nhường Người Thật — bỏ qua.")
                continue
            if self._admin_recently_replied(profile, msgs, now_utc):
                print(f"👤 [{name}] Admin vừa tự trả lời trong {ADMIN_COOLDOWN_MINUTES}p qua — nhường người thật.")
                continue

            print(f"\n🧠 [{name}] Đang phân tích sâu ({len(msgs)} tin lịch sử)...")
            result = self.ai.analyze_and_reply(profile, msgs)
            if not result:
                continue

            analysis = result.get("analysis", {})
            reply_msgs = result.get("messages", [])
            meta = result.get("_meta", {})

            # Cập nhật Hồ sơ CRM từ kết quả phân tích
            updates = dict(analysis.get("profile_updates") or {})
            if analysis.get("next_stage"):
                updates["stage"] = analysis["next_stage"]
            if analysis.get("need_human_takeover"):
                updates["human_takeover"] = True
                updates["human_reason"] = analysis.get("human_reason", "AI yêu cầu người thật")
            self.crm.upsert_customer(psid, conv_id, name, updates)

            # Kiểm tra chế độ gửi
            need_human = bool(analysis.get("need_human_takeover"))
            if self.mode == "auto" and not need_human:
                sent_ids = self.send_messenger_bubbles(psid, reply_msgs)
                self.crm.upsert_customer(
                    psid, conv_id, name,
                    {
                        "last_processed_msg_id": last_msg["id"],
                        "add_bot_msg_ids": sent_ids,
                        "has_sent_guidebook": True if analysis.get("should_send_guidebook") else None,
                    },
                )
                self._notify_sent(name, analysis, reply_msgs, meta)
                print(f"✅ [{name}] Đã tự động gửi {len(sent_ids)} đoạn ({meta.get('model')}).")
            else:
                draft_id = self.crm.create_draft(psid, conv_id, name, last_msg["id"], analysis, reply_msgs)
                self.crm.upsert_customer(psid, conv_id, name, {"last_processed_msg_id": last_msg["id"]})
                self._notify_draft(draft_id, name, last_msg["text"], analysis, reply_msgs, meta, need_human)
                print(f"📝 [{name}] Đã tạo bản nháp #{draft_id} & báo Telegram (need_human={need_human}).")

    def _notify_draft(self, draft_id, name, last_text, analysis, reply_msgs, meta, need_human):
        header = f"🚨 CẦN NGƯỜI THẬT | Nháp #{draft_id}" if need_human else f"📝 CHỜ DUYỆT | Nháp #{draft_id}"
        bubbles = "\n\n".join(f"💬 Tin {i+1}: {m}" for i, m in enumerate(reply_msgs))
        text = (
            f"{header} — Page Giặt Sấy\n"
            f"👤 Khách: {name}\n"
            f"📩 Khách vừa nhắn: {last_text or '[Ảnh/File]'}\n\n"
            f"🧠 PHÂN TÍCH ({meta.get('model', '')}):\n"
            f"• Loại: {analysis.get('customer_type')} | Tâm lý: {analysis.get('emotional_tone')}\n"
            f"• Vấn đề gốc: {analysis.get('root_problem')}\n"
            f"• Chiến lược: {analysis.get('strategy_this_turn')}\n"
            + (f"• Lý do cần bạn vào: {analysis.get('human_reason')}\n" if need_human else "")
            + f"\n{bubbles}\n\n"
            f"👉 Để gửi: nhắn Antigravity 'duyệt #{draft_id}' (hoặc chạy: bot_worker.py --approve {draft_id})"
        )
        self.notify_telegram(text)

    def _notify_sent(self, name, analysis, reply_msgs, meta):
        bubbles = "\n".join(f"  {i+1}. {m}" for i, m in enumerate(reply_msgs))
        text = (
            f"🤖 ĐÃ TỰ ĐỘNG TRẢ LỜI — {name} ({meta.get('model', '')})\n"
            f"• Vấn đề: {analysis.get('root_problem')}\n"
            f"• Giai đoạn: {analysis.get('next_stage')}\n"
            f"{bubbles}"
        )
        self.notify_telegram(text)

    # ---------- CLI Helpers ----------
    def approve_draft(self, draft_id: int) -> None:
        d = self.crm.get_draft(draft_id)
        if not d:
            print(f"❌ Không tìm thấy nháp #{draft_id}")
            return
        if d["status"] != "pending":
            print(f"⚠️ Nháp #{draft_id} đang ở trạng thái '{d['status']}'")
            return
        sent_ids = self.send_messenger_bubbles(d["psid"], d["messages"])
        self.crm.mark_draft(draft_id, "sent")
        self.crm.upsert_customer(
            d["psid"], d["conv_id"], d["customer_name"],
            {"add_bot_msg_ids": sent_ids},
        )
        print(f"✅ Đã duyệt & gửi {len(sent_ids)} đoạn cho {d['customer_name']} (nháp #{draft_id}).")

    def dry_run_recent(self, count: int = 5) -> None:
        """Test phân tích sâu trên N hội thoại thật gần nhất (KHÔNG gửi gì ra ngoài)."""
        convs = self.fetch_conversations(limit=count)
        print(f"=== DRY-RUN TEST TRÊN {len(convs)} HỘI THOẠI THẬT (KHÔNG GỬI) ===")
        for idx, conv in enumerate(convs, 1):
            cust, msgs = self._extract_customer_and_msgs(conv)
            if not cust or not msgs:
                continue
            # Giả lập thời điểm ngay sau tin nhắn cuối cùng của khách
            last_cust_idx = max((i for i, m in enumerate(msgs) if m["role"] == "customer"), default=-1)
            if last_cust_idx < 0:
                continue
            sim_msgs = msgs[: last_cust_idx + 1]
            profile = {
                "name": cust.get("name", "Khách"),
                "customer_type": "unknown",
                "machines": "",
                "drying_method": "",
                "current_chemicals": "",
                "water_source": "",
                "pain_points": [],
                "stage": "NEW",
                "has_sent_guidebook": self._detect_guidebook_already_sent(sim_msgs),
                "phone": "",
                "address": "",
            }
            print(f"\n{'='*60}")
            print(f"[{idx}] KHÁCH: {profile['name']} | Tin cuối: {sim_msgs[-1]['text'] or '[Ảnh/File]'}")
            res = self.ai.analyze_and_reply(profile, sim_msgs)
            if not res:
                print("  ❌ Lỗi gọi AI")
                continue
            a = res.get("analysis", {})
            meta = res.get("_meta", {})
            usage = meta.get("usage", {})
            print(f"  🤖 Model: {meta.get('model')} | in_tok={usage.get('promptTokenCount')} | thoughts={usage.get('thoughtsTokenCount')} | kb_chars={meta.get('knowledge_chars')}")
            print(f"  🧠 Phân tích: type={a.get('customer_type')} | tone={a.get('emotional_tone')} | stage={a.get('next_stage')} | human={a.get('need_human_takeover')}")
            print(f"     Vấn đề gốc: {a.get('root_problem')}")
            print(f"     Chiến lược: {a.get('strategy_this_turn')}")
            print(f"     Cập nhật CRM: {json.dumps(a.get('profile_updates', {}), ensure_ascii=False)}")
            for bi, b in enumerate(res.get("messages", []), 1):
                print(f"  💬 Tin {bi}: {b}")


def main():
    parser = argparse.ArgumentParser(description="Bot AI Messenger v2.1 — Bí Quyết Giặt Sấy Dân Sinh")
    parser.add_argument("--dry-run-recent", type=int, default=0, help="Test phân tích trên N hội thoại gần nhất (không gửi)")
    parser.add_argument("--once", action="store_true", help="Quét 1 vòng")
    parser.add_argument("--loop", action="store_true", help="Chạy nền liên tục")
    parser.add_argument("--interval", type=int, default=60, help="Chu kỳ quét (giây)")
    parser.add_argument("--mode", choices=["semi_auto", "auto"], default=None, help="Ghi đè BOT_MODE")
    parser.add_argument("--pending", action="store_true", help="Liệt kê nháp chờ duyệt")
    parser.add_argument("--approve", type=int, default=0, help="Duyệt và gửi nháp #ID")
    parser.add_argument("--reject", type=int, default=0, help="Hủy nháp #ID")
    args = parser.parse_args()

    worker = BotWorker(mode_override=args.mode)

    if args.dry_run_recent > 0:
        worker.dry_run_recent(args.dry_run_recent)
    elif args.pending:
        drafts = worker.crm.list_pending_drafts()
        if not drafts:
            print("Không có bản nháp nào đang chờ duyệt.")
        for d in drafts:
            print(f"#{d['id']} | {d['customer_name']} | created={d['created_at']} | msgs={len(d['messages'])}")
    elif args.approve > 0:
        worker.approve_draft(args.approve)
    elif args.reject > 0:
        worker.crm.mark_draft(args.reject, "rejected")
        print(f"🗑️ Đã hủy nháp #{args.reject}")
    elif args.once:
        worker.process_once()
    elif args.loop:
        print(f"🚀 Bot AI v2.1 khởi động | mode={worker.mode} | interval={args.interval}s")
        while True:
            try:
                worker.process_once()
            except Exception as e:
                print(f"⚠️ Lỗi vòng quét: {e}", file=sys.stderr)
            time.sleep(args.interval)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
