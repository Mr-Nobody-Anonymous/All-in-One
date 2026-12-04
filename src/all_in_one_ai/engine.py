"""Self-evolving skill seeding, constitution enforcement, model probing, and repo asset engine for All-in-One."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any
from urllib import error, request


def _list_dir_names(base: Path | None, rel: str = "") -> list[str]:
    if base is None:
        return []
    target = base / rel if rel else base
    if not target.is_dir():
        return []
    return sorted(p.name for p in target.iterdir())


def _parse_frontmatter(text: str) -> dict[str, str]:
    """Parse minimal YAML frontmatter keys (name, description) using stdlib only."""
    if not text.startswith("---"):
        return {}
    lines = text.splitlines()
    meta: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip().strip('"').strip("'")
    return meta


class ConstitutionGuard:
    """Read ouroboros/BIBLE.md principles and gate self-modification actions."""

    def load_principles(self, repo_path: Path | None) -> list[dict[str, str]]:
        if repo_path is None:
            return []
        bible = repo_path / "BIBLE.md"
        if not bible.is_file():
            return []
        text = bible.read_text(encoding="utf-8", errors="replace")
        principles: list[dict[str, str]] = []
        pattern = re.compile(r"^##\s+(Principle\s+\d+[^#\n]*)$", re.MULTILINE)
        for match in pattern.finditer(text):
            title = match.group(1).strip()
            principles.append({"title": title})
        return principles

    def evaluate_proposal(self, target: str, dry_run: bool, approved: bool, hitl_required: bool) -> tuple[bool, str]:
        if dry_run:
            return True, f"Constitution check passed in dry-run for target '{target}'."
        if hitl_required and not approved:
            return False, f"Blocked self-modification on '{target}' by ConstitutionGuard/HITL."
        return True, f"Approved self-modification on '{target}'."


class SkillAndKnowledgeImporter:
    """Extract real skills, workspaces, and presets from All-in-One repositories."""

    def load_superpowers_skills(self, repo_path: Path | None) -> list[dict[str, str]]:
        if repo_path is None:
            return []
        skills_dir = repo_path / "skills"
        if not skills_dir.is_dir():
            return []
        out: list[dict[str, str]] = []
        for sub in sorted(skills_dir.iterdir()):
            skill_md = sub / "SKILL.md"
            if sub.is_dir() and skill_md.is_file():
                meta = _parse_frontmatter(skill_md.read_text(encoding="utf-8", errors="replace"))
                out.append(
                    {
                        "name": meta.get("name") or sub.name,
                        "description": meta.get("description", ""),
                        "source": "superpowers",
                    }
                )
        return out

    def load_voyager_skills(self, repo_path: Path | None, limit: int = 30) -> list[dict[str, Any]]:
        if repo_path is None:
            return []
        skills_json = repo_path / "skill_library" / "trial1" / "skill" / "skills.json"
        if not skills_json.is_file():
            return []
        raw = json.loads(skills_json.read_text(encoding="utf-8", errors="replace"))
        out: list[dict[str, Any]] = []
        for name in sorted(raw.keys())[:limit]:
            entry = raw[name] if isinstance(raw[name], dict) else {}
            out.append(
                {
                    "name": name,
                    "description": str(entry.get("description", "")).strip(),
                    "code_chars": len(str(entry.get("code", ""))),
                    "source": "voyager",
                }
            )
        return out

    def load_hermes_skills(self, repo_path: Path | None) -> list[dict[str, Any]]:
        if repo_path is None:
            return []
        skills_dir = repo_path / "skills"
        if not skills_dir.is_dir():
            return []
        categories: list[dict[str, Any]] = []
        for cat in sorted(skills_dir.iterdir()):
            if cat.is_dir() and not cat.name.startswith("."):
                items = [p.name for p in sorted(cat.iterdir()) if not p.name.startswith(".")]
                categories.append({"category": cat.name, "entries": items[:10], "count": len(items)})
        return categories

    def load_aevolve_workspaces(self, repo_path: Path | None) -> list[dict[str, Any]]:
        if repo_path is None:
            return []
        seed_dir = repo_path / "seed_workspaces"
        if not seed_dir.is_dir():
            return []
        out: list[dict[str, Any]] = []
        for ws in sorted(seed_dir.iterdir()):
            if ws.is_dir():
                out.append(
                    {
                        "workspace": ws.name,
                        "has_manifest": (ws / "manifest.yaml").is_file(),
                        "prompts": _list_dir_names(ws, "prompts"),
                        "tools": _list_dir_names(ws, "tools"),
                    }
                )
        return out

    def load_ultron_presets(self, repo_path: Path | None) -> list[str]:
        return _list_dir_names(repo_path, "ultron/data/soul_presets")


class ModelDiscovery:
    """Probe local Ollama daemon cleanly with offline fallback and inspect local inference stacks."""

    @staticmethod
    def probe_ollama(base_url: str = "http://127.0.0.1:11434", timeout_s: float = 1.5) -> dict[str, Any]:
        tags_url = base_url.replace("/v1", "").rstrip("/") + "/api/tags"
        try:
            req = request.Request(tags_url, method="GET")
            with request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            models = [str(m.get("name", "")) for m in data.get("models", []) if isinstance(m, dict)]
            return {"reachable": True, "url": tags_url, "models": models}
        except (error.URLError, TimeoutError, ValueError, OSError) as exc:
            return {"reachable": False, "url": tags_url, "models": [], "note": str(exc)}


class AllInOneAssetInspector:
    """Inspect real source artifacts across all 23 All-in-One repositories with low memory usage."""

    def __init__(self) -> None:
        self.importer = SkillAndKnowledgeImporter()
        self.constitution = ConstitutionGuard()

    def inspect(
        self,
        repo_name: str,
        local_path: Path | None,
        ollama_base_url: str = "http://127.0.0.1:11434",
        probe_network: bool = False,
    ) -> dict[str, Any]:
        if repo_name == "superpowers":
            skills = self.importer.load_superpowers_skills(local_path)
            return {"inspector": "superpowers", "skill_count": len(skills), "skills": skills}
        if repo_name == "voyager":
            skills = self.importer.load_voyager_skills(local_path)
            return {"inspector": "voyager", "sample_count": len(skills), "skills": skills[:10]}
        if repo_name == "hermes-agent":
            cats = self.importer.load_hermes_skills(local_path)
            tools = [f for f in _list_dir_names(local_path, "tools") if f.endswith(".py")]
            return {"inspector": "hermes_agent", "skill_categories": cats, "tool_modules_count": len(tools)}
        if repo_name == "ouroboros":
            principles = self.constitution.load_principles(local_path)
            return {"inspector": "ouroboros", "principles": principles, "prompts": _list_dir_names(local_path, "prompts")}
        if repo_name == "a-evolve":
            return {
                "inspector": "a_evolve",
                "seed_workspaces": self.importer.load_aevolve_workspaces(local_path),
                "algorithms": _list_dir_names(local_path, "agent_evolve/algorithms"),
            }
        if repo_name == "ultron":
            return {
                "inspector": "ultron",
                "soul_presets": self.importer.load_ultron_presets(local_path),
                "services": _list_dir_names(local_path, "ultron/services"),
            }
        if repo_name == "EvoAgentX":
            return {
                "inspector": "evoagentx",
                "optimizers": _list_dir_names(local_path, "evoagentx/optimizers"),
                "evaluators": _list_dir_names(local_path, "evoagentx/evaluators"),
            }
        if repo_name == "openevolve":
            return {
                "inspector": "openevolve",
                "configs": _list_dir_names(local_path, "configs"),
                "core": _list_dir_names(local_path, "openevolve")[:12],
            }
        if repo_name == "evolver":
            return {
                "inspector": "evolver_gep",
                "gep_modules": _list_dir_names(local_path, "src/gep")[:15],
                "evolve_modules": _list_dir_names(local_path, "src/evolve"),
            }
        if repo_name == "ollama":
            probe = ModelDiscovery.probe_ollama(ollama_base_url) if probe_network else {"reachable": None, "note": "probe skipped in fast inspect"}
            return {"inspector": "ollama", "dirs": [d for d in ("cmd", "api", "openai", "server", "llama") if local_path and (local_path / d).is_dir()], "daemon": probe}
        if repo_name == "airllm":
            return {"inspector": "airllm", "modules": _list_dir_names(local_path, "air_llm")[:15], "examples": _list_dir_names(local_path, "examples")}
        if repo_name == "kimi-k3-in-c":
            return {"inspector": "kimi_k3_in_c", "src": _list_dir_names(local_path, "src"), "benchmarks": _list_dir_names(local_path, "benchmarks")}
        if repo_name == "intercode":
            return {"inspector": "intercode", "datasets": _list_dir_names(local_path, "data")}
        if repo_name == "deep-neuroevolution":
            return {"inspector": "deep_neuroevolution", "configurations": _list_dir_names(local_path, "configurations")}
        if repo_name == "textgrad":
            return {"inspector": "textgrad", "modules": _list_dir_names(local_path, "textgrad")[:12], "evaluation": _list_dir_names(local_path, "evaluation")[:10]}
        if repo_name == "sia":
            return {"inspector": "sia", "modules": _list_dir_names(local_path, "sia")}
        if repo_name == "self_improving_coding_agent":
            return {"inspector": "sica", "base_agent": _list_dir_names(local_path, "base_agent"), "benchmark_data": _list_dir_names(local_path, "benchmark_data")}
        if repo_name == "OpenHands":
            return {"inspector": "openhands", "tools": _list_dir_names(local_path, "tools")[:12], "specs": _list_dir_names(local_path, "specs")[:12]}
        if repo_name == "agent-zero":
            return {"inspector": "agent_zero", "agents": _list_dir_names(local_path, "agents"), "tools": _list_dir_names(local_path, "tools")[:12]}
        if repo_name == "aider":
            return {"inspector": "aider", "benchmark": _list_dir_names(local_path, "benchmark"), "aider_modules": _list_dir_names(local_path, "aider")[:15]}
        if repo_name == "devika":
            return {"inspector": "devika", "src": _list_dir_names(local_path, "src"), "benchmarks": _list_dir_names(local_path, "benchmarks")}
        if repo_name == "SuperAGI":
            return {"inspector": "superagi", "modules": _list_dir_names(local_path, "superagi")[:12]}
        return {"inspector": repo_name, "entries": _list_dir_names(local_path)[:15]}
