"""Standalone All-in-One runtime: local model router, FTS5 memory hub, 23 repo tools, and evolution."""

from __future__ import annotations

from dataclasses import asdict
import json
import os
from pathlib import Path
import sqlite3
import time
from typing import Any
from urllib import error, request

from .catalog import ALL_IN_ONE_REPOS, AllInOneRepo, by_tool


class AllInOneMemory:
    """Low-RAM SQLite + FTS5 memory, skill, and trajectory store."""

    def __init__(self, db_path: Path, cache_limit: int = 256) -> None:
        self.db_path = db_path
        self.cache_limit = cache_limit
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS memories (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, content TEXT, created_at REAL);
            CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(kind, content, content='memories', content_rowid='id');
            CREATE TABLE IF NOT EXISTS skills (name TEXT PRIMARY KEY, steps TEXT, updated_at REAL);
            CREATE TABLE IF NOT EXISTS trajectories (id INTEGER PRIMARY KEY AUTOINCREMENT, goal TEXT, outcome TEXT, created_at REAL);
            """
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def add(self, kind: str, content: str) -> int:
        cur = self._conn.cursor()
        cur.execute("INSERT INTO memories (kind, content, created_at) VALUES (?, ?, ?)", (kind, content, time.time()))
        rid = int(cur.lastrowid)
        cur.execute("INSERT INTO memories_fts (rowid, kind, content) VALUES (?, ?, ?)", (rid, kind, content))
        self._conn.commit()
        return rid

    def recall(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        tokens = [t for t in query.replace('"', " ").split() if t.isalnum()]
        if not tokens:
            return []
        rows = self._conn.execute(
            "SELECT m.id, m.kind, m.content FROM memories_fts f JOIN memories m ON m.id = f.rowid WHERE memories_fts MATCH ? ORDER BY m.created_at DESC LIMIT ?",
            (" OR ".join(tokens[:8]), min(limit, self.cache_limit)),
        ).fetchall()
        return [dict(r) for r in rows]

    def crystallize_skill(self, name: str = "evolved_workflow") -> str:
        rows = self._conn.execute("SELECT content FROM memories ORDER BY created_at DESC LIMIT 5").fetchall()
        steps = "\n".join(f"- {r['content']}" for r in rows) or "- Recall context and verify outputs."
        self._conn.execute(
            "INSERT INTO skills (name, steps, updated_at) VALUES (?, ?, ?) ON CONFLICT(name) DO UPDATE SET steps=excluded.steps, updated_at=excluded.updated_at",
            (name, steps, time.time()),
        )
        self._conn.commit()
        return name

    def record_trajectory(self, goal: str, outcome: str) -> int:
        cur = self._conn.cursor()
        cur.execute("INSERT INTO trajectories (goal, outcome, created_at) VALUES (?, ?, ?)", (goal, outcome, time.time()))
        self._conn.commit()
        return int(cur.lastrowid)


class AllInOneRuntime:
    """Coordinates all 23 All-in-One repositories as tools and as a self-improving AI loop."""

    def __init__(self, root: Path | None = None, db_path: Path | None = None) -> None:
        self.root = (root or Path(__file__).resolve().parents[2]).resolve()
        cfg_file = self.root / "config" / "all_in_one.low_ram.json"
        self.config: dict[str, Any] = json.loads(cfg_file.read_text(encoding="utf-8")) if cfg_file.is_file() else {}
        self.db_path = db_path or (self.root / ".runtime" / "all_in_one.db")

    def resolve_repo(self, name: str) -> Path | None:
        candidates = []
        if os.environ.get("ALL_IN_ONE_ROOT"):
            candidates.append(Path(os.environ["ALL_IN_ONE_ROOT"]) / name)
        candidates.append(self.root / name)
        candidates.append(Path.home() / "Desktop" / "All in one" / name)
        for path in candidates:
            if path.is_dir() and any(c.name != ".git" for c in path.iterdir()):
                return path
        return None

    def export_mcp_tools(self) -> list[dict[str, Any]]:
        return [
            {
                "name": r.tool_name,
                "description": f"[All-in-One | {r.layer}] {r.entrypoint_hint} (source: {r.name})",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "action": {"type": "string", "default": "inspect"},
                        "dry_run": {"type": "boolean", "default": True},
                        "approved": {"type": "boolean", "default": False},
                    },
                },
            }
            for r in ALL_IN_ONE_REPOS
        ]

    def invoke(self, tool_name: str, action: str = "inspect", dry_run: bool = True, approved: bool = False) -> dict[str, Any]:
        spec: AllInOneRepo = by_tool()[tool_name]
        if spec.name == "gpt4free" and not self.config.get("allow_unofficial_providers", False):
            return {"tool_name": spec.tool_name, "repo_name": spec.name, "ok": False, "reason": "Disabled: allow_unofficial_providers=False"}
        if not dry_run and action not in {"inspect", "status"} and spec.hitl_gated and self.config.get("require_hitl_for_self_modify", True) and not approved:
            return {"tool_name": spec.tool_name, "repo_name": spec.name, "ok": False, "reason": f"Blocked self-modification tool '{spec.tool_name}' without HITL approval."}
        local = self.resolve_repo(spec.name)
        verified = [m for m in spec.source_modules if local and (local / m).exists()]
        missing = [m for m in spec.source_modules if m not in verified]
        return {
            "tool_name": spec.tool_name,
            "repo_name": spec.name,
            "layer": spec.layer,
            "ok": True,
            "dry_run": dry_run,
            "populated": local is not None,
            "local_path": str(local) if local else None,
            "verified_modules": verified,
            "missing_modules": missing,
            "entrypoint_hint": spec.entrypoint_hint,
            "caveat": spec.caveat,
        }

    def generate(self, prompt: str, provider: str = "dry_run") -> str:
        if provider == "dry_run":
            return f"[dry-run] goal='{prompt[:100]}' -> recall -> invoke tools -> record trajectory"
        if provider == "ollama":
            base = str(self.config.get("ollama_base_url", "http://127.0.0.1:11434/v1")).rstrip("/")
            model = str(self.config.get("default_model", "qwen2.5:7b"))
            body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False}).encode("utf-8")
            req = request.Request(f"{base}/chat/completions", data=body, headers={"Content-Type": "application/json"}, method="POST")
            try:
                with request.urlopen(req, timeout=30.0) as resp:
                    return str(json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"])
            except error.URLError as exc:
                raise RuntimeError(f"Ollama unreachable at {base}: {exc}") from exc
        raise ValueError(f"Unsupported provider: {provider}")

    def run_task(self, goal: str, provider: str = "dry_run") -> dict[str, Any]:
        hub = AllInOneMemory(self.db_path, cache_limit=int(self.config.get("max_memory_cache_items", 256)))
        try:
            recalled = hub.recall(goal, limit=5)
            reply = self.generate(goal, provider=provider)
            tools_checked = [self.invoke(t, action="inspect", dry_run=True) for t in ("hermes_runtime", "ultron_hub", "a_evolve_workspace", "openevolve_code_search")]
            hub.add("pattern", f"Solved '{goal}' via {provider}")
            traj_id = hub.record_trajectory(goal, reply)
            skill = hub.crystallize_skill("all_in_one_loop")
            return {"goal": goal, "provider": provider, "recalled": len(recalled), "reply": reply, "tools": tools_checked, "trajectory_id": traj_id, "crystallized_skill": skill}
        finally:
            hub.close()
