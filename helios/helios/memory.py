"""Persistent memory for Helios agents, in the Hermes spirit.

Two stores:
  * MEMORY.md — curated, human-readable durable facts, appended by the
    `remember` tool and injected into every agent's system prompt.
  * sessions.db — every message of every session, indexed with SQLite
    FTS5 so agents can search their own past conversations.
"""

from __future__ import annotations

import datetime as _dt
import sqlite3
import uuid
from pathlib import Path
from typing import Dict, List


class Memory:
    def __init__(self, home: Path):
        self.home = Path(home)
        self.home.mkdir(parents=True, exist_ok=True)
        self.memory_file = self.home / "MEMORY.md"
        self.db_path = self.home / "sessions.db"
        self._db = sqlite3.connect(str(self.db_path))
        self._db.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS session_log USING fts5(session_id, ts, agent, role, content)"
        )
        self._db.commit()

    # ------------------------------------------------------------ MEMORY.md
    def read_memory(self) -> str:
        if self.memory_file.exists():
            return self.memory_file.read_text(encoding="utf-8", errors="replace")
        return ""

    def remember(self, fact: str) -> None:
        fact = fact.strip().replace("\n", " ")
        stamp = _dt.date.today().isoformat()
        with self.memory_file.open("a", encoding="utf-8") as fh:
            if self.memory_file.stat().st_size == 0:
                fh.write("# MEMORY\n\nDurable facts curated by Helios agents.\n\n")
            fh.write(f"- {fact} ({stamp})\n")

    # ------------------------------------------------------------ sessions
    def new_session(self) -> str:
        return uuid.uuid4().hex[:12]

    def log(self, session_id: str, agent: str, role: str, content: str) -> None:
        if not content:
            return
        self._db.execute(
            "INSERT INTO session_log (session_id, ts, agent, role, content) VALUES (?, ?, ?, ?, ?)",
            (session_id, _dt.datetime.now().isoformat(timespec="seconds"), agent, role, content),
        )
        self._db.commit()

    def search(self, query: str, limit: int = 8) -> List[Dict[str, str]]:
        """FTS5 search over past sessions. Falls back to LIKE on FTS syntax errors."""
        sanitized = '"' + query.replace('"', '""') + '"'
        try:
            rows = self._db.execute(
                "SELECT ts, agent, role, snippet(session_log, 4, '>>', '<<', ' … ', 24) "
                "FROM session_log WHERE session_log MATCH ? ORDER BY rank LIMIT ?",
                (sanitized, limit),
            ).fetchall()
        except sqlite3.OperationalError:
            rows = self._db.execute(
                "SELECT ts, agent, role, substr(content, 1, 200) FROM session_log "
                "WHERE content LIKE ? ORDER BY ts DESC LIMIT ?",
                (f"%{query}%", limit),
            ).fetchall()
        return [{"ts": r[0], "agent": r[1], "role": r[2], "snippet": r[3]} for r in rows]

    def close(self) -> None:
        self._db.close()
