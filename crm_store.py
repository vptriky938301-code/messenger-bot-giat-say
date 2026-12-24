"""
CRM & State Store bền vững (SQLite) cho Bot AI Messenger v2 — Bí Quyết Giặt Sấy Dân Sinh.

Lưu:
- Hồ sơ từng khách/tiệm (cỡ máy, cách sấy/phơi, dòng xả, nỗi đau, giai đoạn, cờ đã gửi cẩm nang, SĐT/địa chỉ).
- Trạng thái chống lặp tin nhắn (`last_processed_msg_id`) và rào chắn người thật (`human_takeover`).
- Hàng đợi bản nháp duyệt (`pending_drafts`) cho chế độ Bán tự động (Semi-Auto).
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "bot_crm.db"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class CRMStore:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS customers (
                    psid TEXT PRIMARY KEY,
                    conv_id TEXT,
                    name TEXT,
                    customer_type TEXT DEFAULT 'unknown',
                    machines TEXT DEFAULT '',
                    drying_method TEXT DEFAULT '',
                    current_chemicals TEXT DEFAULT '',
                    water_source TEXT DEFAULT '',
                    pain_points TEXT DEFAULT '[]',
                    stage TEXT DEFAULT 'NEW',
                    has_sent_guidebook INTEGER DEFAULT 0,
                    phone TEXT DEFAULT '',
                    address TEXT DEFAULT '',
                    human_takeover INTEGER DEFAULT 0,
                    human_reason TEXT DEFAULT '',
                    last_processed_msg_id TEXT DEFAULT '',
                    last_bot_msg_ids TEXT DEFAULT '[]',
                    updated_at TEXT
                );

                CREATE TABLE IF NOT EXISTS pending_drafts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    psid TEXT NOT NULL,
                    conv_id TEXT NOT NULL,
                    customer_name TEXT,
                    trigger_msg_id TEXT,
                    analysis_json TEXT,
                    messages_json TEXT,
                    status TEXT DEFAULT 'pending',
                    created_at TEXT,
                    resolved_at TEXT
                );
                """
            )

    def get_customer(self, psid: str) -> Optional[Dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM customers WHERE psid = ?", (psid,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["pain_points"] = json.loads(d.get("pain_points") or "[]")
            d["last_bot_msg_ids"] = json.loads(d.get("last_bot_msg_ids") or "[]")
            return d

    def upsert_customer(self, psid: str, conv_id: str, name: str, updates: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        existing = self.get_customer(psid)
        now = _now_iso()
        if not existing:
            with self._conn() as conn:
                conn.execute(
                    """
                    INSERT INTO customers (psid, conv_id, name, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (psid, conv_id, name, now),
                )
            existing = self.get_customer(psid)

        if updates:
            allowed = {
                "conv_id", "name", "customer_type", "machines", "drying_method",
                "current_chemicals", "water_source", "stage", "has_sent_guidebook",
                "phone", "address", "human_takeover", "human_reason",
                "last_processed_msg_id",
            }
            sets = []
            vals = []
            for k, v in updates.items():
                if k == "pain_points" and isinstance(v, list):
                    merged = list(dict.fromkeys((existing.get("pain_points") or []) + [str(x) for x in v if x]))
                    sets.append("pain_points = ?")
                    vals.append(json.dumps(merged, ensure_ascii=False))
                elif k == "add_bot_msg_ids" and isinstance(v, list):
                    merged_ids = ((existing.get("last_bot_msg_ids") or []) + [str(x) for x in v if x])[-30:]
                    sets.append("last_bot_msg_ids = ?")
                    vals.append(json.dumps(merged_ids, ensure_ascii=False))
                elif k in allowed and v is not None and v != "":
                    sets.append(f"{k} = ?")
                    vals.append(v)
                elif k in ("human_takeover", "has_sent_guidebook") and v is not None:
                    sets.append(f"{k} = ?")
                    vals.append(int(bool(v)))
            if sets:
                sets.append("updated_at = ?")
                vals.append(now)
                vals.append(psid)
                with self._conn() as conn:
                    conn.execute(f"UPDATE customers SET {', '.join(sets)} WHERE psid = ?", vals)

        return self.get_customer(psid)

    def create_draft(
        self,
        psid: str,
        conv_id: str,
        customer_name: str,
        trigger_msg_id: str,
        analysis: Dict[str, Any],
        messages: List[str],
    ) -> int:
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO pending_drafts (psid, conv_id, customer_name, trigger_msg_id, analysis_json, messages_json, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (
                    psid,
                    conv_id,
                    customer_name,
                    trigger_msg_id,
                    json.dumps(analysis, ensure_ascii=False),
                    json.dumps(messages, ensure_ascii=False),
                    _now_iso(),
                ),
            )
            return int(cur.lastrowid)

    def get_draft(self, draft_id: int) -> Optional[Dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM pending_drafts WHERE id = ?", (draft_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["analysis"] = json.loads(d.get("analysis_json") or "{}")
            d["messages"] = json.loads(d.get("messages_json") or "[]")
            return d

    def list_pending_drafts(self) -> List[Dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM pending_drafts WHERE status = 'pending' ORDER BY id DESC LIMIT 20"
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["analysis"] = json.loads(d.get("analysis_json") or "{}")
                d["messages"] = json.loads(d.get("messages_json") or "[]")
                out.append(d)
            return out

    def mark_draft(self, draft_id: int, status: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE pending_drafts SET status = ?, resolved_at = ? WHERE id = ?",
                (status, _now_iso(), draft_id),
            )

    def has_pending_for_msg(self, trigger_msg_id: str) -> bool:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT 1 FROM pending_drafts WHERE trigger_msg_id = ? LIMIT 1",
                (trigger_msg_id,),
            ).fetchone()
            return row is not None
