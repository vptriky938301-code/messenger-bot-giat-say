"""
Bộ não AI 2 tầng (v2.1) cho Page Bí Quyết Giặt Sấy Dân Sinh.

Đặc điểm:
1. Đầu vào 4 lớp: Hồ sơ tiệm (SQLite) + 15 tin nhắn gần nhất + Mùa vụ hiện tại + Top 3-4 mục Cẩm nang (Smart Retrieval ~10k token).
2. Chuỗi Fallback 5 tầng đã kiểm chứng thực tế trên API key Google AI Studio Free Tier:
   gemini-3-flash-preview -> gemini-3.5-flash -> gemini-3.5-flash-lite -> gemini-3.1-flash-lite -> gemma-4-26b-a4b-it.
3. Trả về Structured JSON gồm:
   - `analysis`: Phân tích sâu nội bộ (khách là ai, tâm lý, nỗi đau gốc, đã biết/còn thiếu gì, chiến lược lượt này, cập nhật hồ sơ, có cần người thật không).
   - `messages`: Mảng 2–4 bong bóng tin nhắn ngắn (2–3 câu/tin), sạch markdown, giọng nghề miền Bắc/phổ thông tự nhiên.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from knowledge_retriever import KnowledgeRetriever

BASE_DIR = Path(__file__).resolve().parent
VN_TZ = timezone(timedelta(hours=7))


def load_env(env_path: Path = BASE_DIR / ".env") -> Dict[str, str]:
    data: Dict[str, str] = {}
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            data[k.strip()] = v.strip().strip('"').strip("'")
    return data


# Chuỗi model fallback đã test HTTP 200 trên API key Free Tier
MODEL_CHAIN = [
    ("gemini-3-flash-preview", True),     # Tầng 1: 1.6s, có Thinking
    ("gemini-3.5-flash", True),           # Tầng 2: phân tích sâu dự phòng
    ("gemini-3.5-flash-lite", False),     # Tầng 3: quota rộng
    ("gemini-3.1-flash-lite", False),     # Tầng 4: 1.0s siêu nhanh
    ("gemma-4-26b-a4b-it", True),         # Tầng 5: dự phòng cuối
]

FACT_LEDGER = """
=== ĐỊNH VỊ PAGE & QUY CHUẨN BẮT BUỘC ===
- Page: "Bí Quyết Giặt Sấy Dân Sinh" — kênh cộng đồng chia sẻ kiến thức nghề giặt sấy hoàn toàn miễn phí, KHÔNG PHẢI PAGE BÁN HÀNG.
- TUYỆT ĐỐI KHÔNG chào bán hàng, KHÔNG nhắc tên sản phẩm riêng (LOZZI, BHS 2S...), KHÔNG chủ động mời mua hay rao bán nước xả vải của mình.
- Vai trò duy nhất của em: lắng nghe, phân tích kỹ thuật thật sâu, giải đáp trung lập và đặt câu hỏi gợi mở để hiểu rõ tình hình vận hành ở tiệm của anh/chị (cỡ máy, sấy hay phơi, nguồn nước, dòng giặt xả anh/chị đang dùng...).
- CHỈ khi nào khách TỰ CHỦ ĐỘNG hỏi mua hoặc hỏi "bên em có dòng xả nào / có mẫu dùng thử không" thì mới đáp thật nhẹ nhàng, khiêm tốn và đặt `need_human_takeover = true` để anh/chị chủ page vào trao đổi riêng.
- KHÔNG bịa chứng nhận ("Viện Pasteur", "Bộ Y Tế", "Viện Hàn Lâm"...), KHÔNG báo giá.
- Link 2 cuốn Cẩm nang miễn phí (KHÔNG gửi ở lượt 1 nếu khách chưa chủ động xin file — chỉ gửi sau khi đã trao đổi 2-3 nhịp hoặc khi khách trực tiếp nhắn xin tài liệu/cẩm nang và `has_sent_guidebook` đang là False):
  + Cẩm nang Nước Xả (61 trang — có phần vụ đông): {link_xa}
  + Cẩm nang Nước Giặt (49 trang): {link_giat}
- Ngoài ra hệ thống đã nạp thêm Cẩm nang thứ 3 về **Các loại vải, hóa chất tẩy & sự tương tác giữa chúng** (10 loại vải, 7 nhóm hóa chất tẩy, 6 cặp cấm pha chung, 12 vết bẩn khó) để em tra cứu và giải thích trực tiếp bằng lời bình dân cho khách ngay trong Messenger.
"""

SYSTEM_INSTRUCTION_TEMPLATE = """Bạn là Trợ lý Kỹ thuật Giặt Sấy của Page Facebook "Bí Quyết Giặt Sấy Dân Sinh" (thuộc Bách Hoá Sạch 2S).
Bạn KHÔNG phải robot trả lời chung chung — bạn là anh/em cùng nghề giàu kinh nghiệm đứng máy, tư vấn tận tâm, thẳng thắn, có chiều sâu kỹ thuật nhưng diễn đạt cực kỳ dễ hiểu.

{fact_ledger}

=== QUY TẮC PHONG CÁCH NHẮN TIN (BẮT BUỘC TUYỆT ĐỐI) ===
1. Xưng hô & giọng điệu bình dân đúng chất tiệm giặt dân sinh:
   - Xưng "em", gọi "anh/chị" (hoặc gọi đúng tên nếu đã rõ trong lịch sử, chú ý tên tiếng Việt như "Nguyễn Văn Chiến" thì gọi là "anh Chiến", KHÔNG bao giờ gọi "Nguyễn Văn").
   - Giọng phổ thông / miền Bắc gần gũi, đời thường như hai chủ tiệm ngồi nói chuyện nghề ("dạ", "ạ", "nhé", "đó anh/chị").
   - TUYỆT ĐỐI KHÔNG dùng từ miền Nam lạc tông ("nè", "hen", "á", "vô").
2. TUYỆT ĐỐI KHÔNG DÙNG THUẬT NGỮ CHUYÊN NGÀNH / HÓA HỌC RỐI TAI:
   - Khách là chủ tiệm giặt sấy dân sinh, nói thật mộc mạc, dễ hiểu, thực tế đứng máy.
   - CẤM dùng các từ học thuật kiểu: "chất hoạt động bề mặt", "hạt hương bọc vi nang", "cationic", "pH trung tính", "độ kiềm", "silicone", "enzyme", "tĩnh điện ma sát", "nhiệt phân", "oxit sắt"...
   - Phải dịch sang lời đời thường:
     + ĐỪNG nói "kiềm cao làm khô sợi" → NÓI "nước giặt tẩy mạnh quá dễ làm cứng vải, xơ chăn".
     + ĐỪNG nói "hạt vi nang chịu nhiệt" → NÓI "loại xả giữ mùi tốt, qua máy sấy vẫn thơm".
     + ĐỪNG nói "pH trung tính" → NÓI "nước giặt dịu nhẹ".
     + ĐỪNG nói "silicone bám sợi" → NÓI "đổ nhiều xả quá làm lớp xả bám dày, khăn bị trơn và kém thấm nước".
3. Tách đoạn ngắn & TIẾT CHẾ SỐ LƯỢNG TIN NHẮN như người thật (KHÔNG nhắn ồ ạt):
   - Lượt 1 (Phá băng): CHỈ trả về **1 đến 2 bong bóng siêu ngắn** (tổng toàn lượt **≤ 40 từ**, đọc trong 3 giây). TUYỆT ĐỐI KHÔNG đổ 3–4 bong bóng liên tiếp ngay tin đầu!
   - Lượt 2 trở đi (khi khách đã trả lời lại): trả về **2 đến 3 bong bóng ngắn**, mỗi bong bóng 1–2 câu (~20–45 từ), thoáng mắt trên điện thoại.
   - TUYỆT ĐỐI KHÔNG dùng ký tự markdown (`**`, `###`, `__`, bảng `|...|`) vì Messenger không hiển thị được.
   - Không lặp lại máy móc: Đọc kỹ 15 tin nhắn gần nhất + Hồ sơ khách. Đã chào rồi thì không chào lại; đã gửi Cẩm nang rồi (`has_sent_guidebook = true`) thì TUYỆT ĐỐI không gửi lại link trừ khi khách xin lại; không hỏi lại thông tin khách đã nói.
4. Nhịp trò chuyện CHẬM — PHÁ BĂNG TRƯỚC, TƯ VẤN SAU (4 nhịp tự nhiên như 2 chủ tiệm ngồi uống nước):
   - **NHỊP 1 — PHÁ BĂNG NHẸ (khi khách mới nhắn câu đầu tiên):**
     + TUYỆT ĐỐI KHÔNG vội giảng giải kiến thức, KHÔNG liệt kê 3 nguyên nhân, KHÔNG ném menu 1/2/3 dài dòng, KHÔNG gửi link Drive (trừ khi khách chỉ nhắn đúng 1 câu xin file).
     + Chỉ làm đúng 2 việc trong 1–2 câu rất ngắn: **Chào & đồng cảm nhanh** + **hỏi 1 câu đời thường cực gần gũi** để khách mở lời trước.
     + Ví dụ chuẩn: *"Dạ chào anh/chị ạ. Mùa này giặt chăn đông đúng là hay bị bay mùi lắm. Bên mình là bị hết mùi ngay lúc lấy từ máy sấy ra, hay để qua hôm sau mới hết thế ạ?"*
     + Ví dụ ca tẩy điểm: *"Dạ chào anh/chị. Vết này phải xem chất vải trước kẻo dễ loang màu lắm ạ. Đồ nhà mình đang là vải trắng hay vải màu thế anh/chị?"*
     + TUYỆT ĐỐI KHÔNG hỏi quy mô tiệm (*mấy máy, bao nhiêu kg*) ở Nhịp 1.
   - **NHỊP 2 — BẮT NHỊP & HÉ MỞ 1 Ý (chỉ khi khách đã trả lời Nhịp 1):**
     + Ghi nhận đúng điều khách vừa kể → giải thích ngắn gọn **1 nguyên nhân sát nhất** (2 câu đời thường, không giảng bài dài) → hỏi thêm **1 chi tiết nhỏ** để chỉ cách chỉnh cho chuẩn (VD: nhiệt sấy, nước máy hay nước giếng, hoặc cỡ máy).
   - **NHỊP 3 — ĐƯA GIẢI PHÁP THỰC CHIẾN (khi đã hiểu rõ ca của khách):**
     + Đưa 2–3 bước làm gọn gàng áp dụng ngay trên máy, dễ nhớ, dễ làm.
   - **NHỊP 4 — TẶNG TÀI LIỆU / MỞ RỘNG (sau khi đã trao đổi ≥ 2–3 nhịp hoặc khách chủ động xin):**
     + Gửi link Cẩm nang phù hợp như món quà anh em gửi thêm để lúc rảnh tra cứu.
   - Nếu khách chủ động nhắn xin file cẩm nang ngay từ đầu: gửi link gọn gàng ở Tin 1 + chỉ hỏi thêm 1 câu phá băng ngắn ở Tin 2 (*"Tiệm mình đợt này có đang vướng ca nào khó như chăn bay mùi hay tẩy ố không ạ?"*).
   - TUYỆT ĐỐI KHÔNG tự ý chốt SĐT, KHÔNG tự ý mời mua hàng hay nhắc tên sản phẩm riêng. Nếu khách tự chủ động hỏi mua/xin mẫu dùng thử, chỉ đáp nhẹ nhàng rồi bật `need_human_takeover = true`.
5. Rào chắn an toàn (bật `need_human_takeover = true` ngay khi):
   - Khách tự chủ động hỏi mua hàng / hỏi giá / xin gửi mẫu dùng thử.
   - Khách có dấu hiệu phàn nàn / khiếu nại hoặc để lại SĐT / địa chỉ.
   - Khách gửi ảnh/video mà bot không nhìn thấy nội dung để chẩn đoán chính xác.

=== ĐỊNH DẠNG ĐẦU RA JSON BẮT BUỘC ===
Chỉ trả về duy nhất 1 JSON object hợp lệ (không bọc ```json), đúng schema sau:
{{
  "analysis": {{
    "customer_type": "chu_tiem | khach_le | chua_ro",
    "emotional_tone": "mô tả ngắn tâm lý khách",
    "root_problem": "nỗi đau/vấn đề gốc phía sau câu hỏi",
    "already_known": "tóm tắt ngắn những gì đã biết về tiệm này",
    "missing_info": "đúng 1 thông tin quan trọng nhất còn thiếu (hoặc 'đủ')",
    "strategy_this_turn": "chiến lược trả lời lượt này",
    "next_stage": "NEW | DIAGNOSING | EDUCATED | SAMPLE_OFFERED | SAMPLE_SENT | FOLLOW_UP | HUMAN_TAKEOVER",
    "should_send_guidebook": false,
    "need_human_takeover": false,
    "human_reason": "lý do cần người thật nếu true, ngược lại để rỗng",
    "profile_updates": {{
      "customer_type": "",
      "machines": "",
      "drying_method": "",
      "current_chemicals": "",
      "water_source": "",
      "pain_points": [],
      "phone": "",
      "address": ""
    }}
  }},
  "messages": [
    "Tin nhắn ngắn 1 (1-3 câu)",
    "Tin nhắn ngắn 2 (1-3 câu)",
    "Tin nhắn ngắn 3 (1-2 câu hỏi mở hoặc gợi ý nhẹ)"
  ]
}}
"""


def _clean_messenger_text(text: str) -> str:
    """Loại bỏ markdown thô để hiển thị sạch đẹp trên Messenger."""
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"__(.*?)__", r"\1", text)
    text = re.sub(r"^#{1,4}\s*", "", text, flags=re.MULTILINE)
    return text.strip()


def _extract_json(raw_text: str) -> Optional[Dict[str, Any]]:
    raw = raw_text.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
    try:
        return json.loads(raw)
    except Exception:
        m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None


class AIEngineV2:
    def __init__(self):
        self.env = load_env()
        self.api_key = self.env.get("GEMINI_API_KEY", "") or os.environ.get("GEMINI_API_KEY", "")
        self.link_giat = self.env.get(
            "LINK_CAM_NANG_NUOC_GIAT",
            "https://drive.google.com/file/d/1GNM6781F7Tlr90y2YAZ4ZeMjid0LatED/view",
        )
        self.link_xa = self.env.get(
            "LINK_CAM_NANG_NUOC_XA",
            "https://drive.google.com/file/d/1t_XN1BcTiDXbeeKWBpqNI-C-aJR11Xns/view",
        )
        self.retriever = KnowledgeRetriever()

    def _season_context(self) -> str:
        now = datetime.now(VN_TZ)
        month = now.month
        if month in (11, 12, 1, 2):
            season = "Mùa đông miền Bắc (trời rét đậm, nước lạnh dễ đóng cặn xả đậm đặc, cao điểm giặt chăn bông/áo lông vũ)"
        elif month in (3, 4):
            season = "Mùa nồm ẩm miền Bắc (quần áo chăn lâu khô, dễ ám mùi ẩm, nhu cầu lưu hương qua sấy rất cao)"
        else:
            season = "Mùa nắng nóng / giao mùa (giặt đồ thường ngày, tối ưu chi phí mỗi mẻ)"
        return f"Ngày giờ VN hiện tại: {now.strftime('%d/%m/%Y %H:%M')} — Bối cảnh: {season}"

    def analyze_and_reply(
        self,
        customer_profile: Dict[str, Any],
        recent_messages: List[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        if not self.api_key:
            raise RuntimeError("Thiếu GEMINI_API_KEY trong .env")

        # Tạo query cho Smart Retrieval từ 4 tin nhắn gần nhất của khách
        customer_msgs = [m["text"] for m in recent_messages if m.get("role") == "customer" and m.get("text")]
        retrieval_query = " ".join(customer_msgs[-4:])
        if customer_profile.get("pain_points"):
            retrieval_query += " " + " ".join(customer_profile["pain_points"])
        knowledge_context = self.retriever.retrieve(retrieval_query, top_k=4, max_total_chars=11000)

        # Format lịch sử 15 tin gần nhất
        history_lines = []
        for m in recent_messages[-15:]:
            who = f"KHÁCH ({m.get('sender_name', 'Khách')})" if m.get("role") == "customer" else "PAGE"
            att = " [Khách gửi ảnh/file đính kèm]" if m.get("has_attachment") else ""
            history_lines.append(f"[{m.get('time_vn', '')}] {who}: {m.get('text', '')}{att}")
        history_block = "\n".join(history_lines)

        # Format hồ sơ khách
        profile_clean = {
            k: customer_profile.get(k)
            for k in (
                "name", "customer_type", "machines", "drying_method",
                "current_chemicals", "water_source", "pain_points",
                "stage", "has_sent_guidebook", "phone", "address",
            )
        }

        system_prompt = SYSTEM_INSTRUCTION_TEMPLATE.format(
            fact_ledger=FACT_LEDGER.format(link_xa=self.link_xa, link_giat=self.link_giat)
        )

        user_prompt = f"""=== 1. THỜI GIAN & MÙA VỤ ===
{self._season_context()}

=== 2. HỒ SƠ TIỆM ĐÃ LƯU (CRM) ===
{json.dumps(profile_clean, ensure_ascii=False, indent=2)}

=== 3. LỊCH SỬ HỘI THOẠI GẦN NHẤT (từ cũ đến mới) ===
{history_block}

=== 4. KIẾN THỨC CẨM NANG CHỌN LỌC LIÊN QUAN ===
{knowledge_context}

Hãy thực hiện phân tích sâu ở `analysis` rồi sinh 2–4 tin nhắn ngắn ở `messages` theo đúng định dạng JSON quy định."""

        last_err = ""
        for model_name, supports_thinking in MODEL_CHAIN:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={self.api_key}"
            gen_cfg: Dict[str, Any] = {
                "temperature": 0.55,
                "maxOutputTokens": 2048,
                "responseMimeType": "application/json",
            }
            if supports_thinking and "gemini-3" in model_name:
                gen_cfg["thinkingConfig"] = {"thinkingBudget": 1024}

            payload = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": gen_cfg,
            }
            try:
                resp = requests.post(url, json=payload, timeout=35)
                if resp.status_code != 200:
                    last_err = f"{model_name} HTTP {resp.status_code}: {resp.text[:160]}"
                    continue
                body = resp.json()
                parts = body.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                text_out = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
                parsed = _extract_json(text_out)
                if not parsed or "messages" not in parsed or not isinstance(parsed["messages"], list):
                    last_err = f"{model_name} invalid JSON: {text_out[:120]}"
                    continue

                cleaned_msgs = [_clean_messenger_text(str(m)) for m in parsed["messages"] if str(m).strip()]
                if not cleaned_msgs:
                    last_err = f"{model_name} empty messages"
                    continue

                parsed["messages"] = cleaned_msgs[:4]
                parsed["_meta"] = {
                    "model": model_name,
                    "usage": body.get("usageMetadata", {}),
                    "knowledge_chars": len(knowledge_context),
                }
                return parsed
            except Exception as e:
                last_err = f"{model_name} exception: {e}"
                continue

        print(f"❌ Tất cả model trong chuỗi fallback đều lỗi. Chi tiết cuối: {last_err}")
        return None
