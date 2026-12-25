"""
Smart Knowledge Retriever cho Bot AI Messenger v2 — Bí Quyết Giặt Sấy Dân Sinh.

Thay vì nhồi toàn bộ ~200KB (~75.000 token) của 2 cuốn Cẩm nang vào mọi lượt chat
(gây vượt trần TPM Free Tier và loãng ngữ cảnh), module này:
1. Tách 2 cuốn Cẩm nang theo heading Markdown (## / ###) thành các đoạn chuyên đề.
2. Chấm điểm liên quan dựa trên tin nhắn khách + lịch sử gần nhất + nhóm từ khóa nghề giặt.
3. Trả về Top K đoạn sát nhất (~9.000–12.000 ký tự ≈ 3.500–5.000 token), giảm ~85% token/lượt.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

GUIDEBOOK_FILES = [
    ("CẨM NANG NƯỚC XẢ VẢI", DATA_DIR / "Cam_nang_nuoc_xa_vai.md"),
    ("CẨM NANG NƯỚC GIẶT", DATA_DIR / "CAM_NANG_NUOC_GIAT_HOAN_CHINH.md"),
    ("CẨM NANG VẢI & HÓA CHẤT TẨY", DATA_DIR / "CAM_NANG_VAI_VA_HOA_CHAT_TAY.md"),
]

# Từ khóa trọng số cao theo nhóm chủ đề ngành giặt sấy dân sinh
DOMAIN_SYNONYMS = {
    "xa": ["nuoc xa", "xa vai", "luu huong", "thom", "bay mui", "mat mui", "vi nang", "tinh dau", "xit thom"],
    "say": ["say", "nhiet say", "may say", "phoi", "nom", "am", "kho", "mui hoi", "mui am"],
    "chan": ["chan", "chan bong", "chan long", "chan mua dong", "long cuu", "ga", "goi", "dem", "rem"],
    "long_vu": ["long vu", "ao phao", "ao khoac", "bong toi", "bet long", "xep phom"],
    "dinh_luong": ["ml", "dinh luong", "lieu luong", "nap", "ton", "chi phi", "gia von", "can 10l", "can 5l", "loi nhuan"],
    "su_co": ["nhay", "vang", "dong can", "o vang", "ri sat", "moc", "tham", "bot", "nhieu bot", "it bot", "cung vai", "het tham"],
    "nuoc": ["nuoc lanh", "nuoc am", "nuoc cung", "gieng khoan", "nuoc may", "nhiem sat", "nhiem phen"],
    "an_toan": ["doc hai", "suc khoe", "kich ung", "di ung", "tre nho", "so sinh", "xoang", "dau dau", "rat hong", "hoa chat"],
    "may": ["cua ngang", "cua tren", "cong nghiep", "10kg", "15kg", "16kg", "20kg", "22kg", "long giat", "ve sinh long"],
    "vai": ["cotton", "linen", "dui", "poly", "polyester", "nylon", "ao gio", "chong tham", "spandex", "len", "wool", "lua", "silk", "tencel", "rayon", "da lon", "simili", "muc vai", "co rut", "xu long"],
    "tay_diem": ["javen", "clo", "tay oxy", "tay trang", "tay diem", "tay ri sat", "loang mau", "lem mau", "vet mau", "dau mo", "co ao", "muc but bi", "nghe", "nhua chuoi", "son moi", "o nach", "keo cao su", "pha tron", "ky nhau"],
}


def normalize_vn(text: str) -> str:
    """Chuyển tiếng Việt sang chữ thường không dấu để khớp từ khóa ổn định."""
    if not text:
        return ""
    text = text.replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFKD", text)
    no_accent = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", no_accent.lower()).strip()


@dataclass
class KnowledgeChunk:
    source: str
    title: str
    content: str
    norm_title: str
    norm_content: str


class KnowledgeRetriever:
    def __init__(self, max_chunk_chars: int = 3200):
        self.max_chunk_chars = max_chunk_chars
        self.chunks: List[KnowledgeChunk] = []
        self._load_all()

    def _load_all(self) -> None:
        for source_name, path in GUIDEBOOK_FILES:
            if not path.exists():
                continue
            raw = path.read_text(encoding="utf-8", errors="ignore")
            self._split_markdown(source_name, raw)

    def _split_markdown(self, source_name: str, raw: str) -> None:
        lines = raw.splitlines()
        current_h2 = ""
        current_title = source_name
        buf: List[str] = []

        def flush():
            text = "\n".join(buf).strip()
            if len(text) < 80:
                return
            # Nếu đoạn quá dài, cắt thành các phần nhỏ hơn
            if len(text) <= self.max_chunk_chars:
                self._add_chunk(source_name, current_title, text)
            else:
                paras = text.split("\n\n")
                sub_buf = []
                sub_len = 0
                part_idx = 1
                for p in paras:
                    if sub_len + len(p) > self.max_chunk_chars and sub_buf:
                        self._add_chunk(source_name, f"{current_title} (p.{part_idx})", "\n\n".join(sub_buf))
                        sub_buf = [p]
                        sub_len = len(p)
                        part_idx += 1
                    else:
                        sub_buf.append(p)
                        sub_len += len(p) + 2
                if sub_buf:
                    self._add_chunk(source_name, f"{current_title} (p.{part_idx})", "\n\n".join(sub_buf))

        for line in lines:
            if line.startswith("## "):
                flush()
                buf = []
                current_h2 = line.lstrip("#").strip()
                current_title = current_h2
            elif line.startswith("### "):
                flush()
                buf = []
                h3 = line.lstrip("#").strip()
                current_title = f"{current_h2} > {h3}" if current_h2 else h3
            else:
                buf.append(line)
        flush()

    def _add_chunk(self, source: str, title: str, content: str) -> None:
        self.chunks.append(
            KnowledgeChunk(
                source=source,
                title=title,
                content=content,
                norm_title=normalize_vn(title),
                norm_content=normalize_vn(content),
            )
        )

    def retrieve(self, query_text: str, top_k: int = 4, max_total_chars: int = 11000) -> str:
        """Tìm top_k đoạn kiến thức liên quan nhất cho câu hỏi & ngữ cảnh hiện tại."""
        if not self.chunks:
            return "(Chưa nạp được dữ liệu Cẩm nang)"

        norm_q = normalize_vn(query_text)
        # Trích các từ >= 2 ký tự
        tokens = [t for t in re.findall(r"[a-z0-9]+", norm_q) if len(t) >= 2]
        # Bỏ stop words phổ biến
        stop = {
            "la", "va", "co", "khong", "cho", "minh", "anh", "chi", "em", "hoi",
            "ve", "cua", "nay", "nhu", "the", "nao", "voi", "mot", "cac", "nhung",
            "duoc", "bi", "tai", "sao", "thi", "ma", "de", "nha", "tiem", "giat",
        }
        keywords = [t for t in tokens if t not in stop]

        # Mở rộng theo nhóm chủ đề
        matched_phrases = []
        for phrases in DOMAIN_SYNONYMS.values():
            if any(p in norm_q for p in phrases):
                matched_phrases.extend(phrases)

        scored: List[Tuple[float, KnowledgeChunk]] = []
        for ch in self.chunks:
            score = 0.0
            for kw in keywords:
                if kw in ch.norm_title:
                    score += 4.0
                cnt = ch.norm_content.count(kw)
                if cnt:
                    score += min(cnt, 5) * 1.0
            for ph in matched_phrases:
                if ph in ch.norm_title:
                    score += 6.0
                elif ph in ch.norm_content:
                    score += 2.0
            if score > 0:
                scored.append((score, ch))

        scored.sort(key=lambda x: x[0], reverse=True)
        selected = [ch for _, ch in scored[:top_k]]

        # Fallback nếu câu hỏi quá ngắn (vd: "alo", "tư vấn giúp mình"): lấy mục tổng quan nước xả & định lượng
        if not selected:
            selected = self.chunks[:2]

        out_parts = []
        total_len = 0
        for ch in selected:
            block = f"### [{ch.source}] {ch.title}\n{ch.content.strip()}"
            if total_len + len(block) > max_total_chars and out_parts:
                break
            out_parts.append(block)
            total_len += len(block) + 4

        return "\n\n---\n\n".join(out_parts)


if __name__ == "__main__":
    r = KnowledgeRetriever()
    print(f"Loaded {len(r.chunks)} chunks.")
    sample = r.retrieve("Sấy 60 độ vẫn bay mùi nước xả chăn mùa đông")
    print(f"Sample retrieved chars: {len(sample)}")
    print(sample[:400])
