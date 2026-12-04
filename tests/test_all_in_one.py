"""Standalone unit tests for all-in-one-ai."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from all_in_one_ai.catalog import ALL_IN_ONE_REPOS, by_tool  # noqa: E402
from all_in_one_ai.cli import main as cli_main  # noqa: E402
from all_in_one_ai.runtime import AllInOneRuntime  # noqa: E402


class TestAllInOne(unittest.TestCase):
    def test_23_repos_and_unique_tools(self) -> None:
        self.assertEqual(len(ALL_IN_ONE_REPOS), 23)
        self.assertEqual(len(by_tool()), 23)

    def test_tools_inspect_assets_and_self_modify_gate(self) -> None:
        rt = AllInOneRuntime(ROOT)
        self.assertEqual(len(rt.export_mcp_tools()), 23)
        for repo in ALL_IN_ONE_REPOS:
            res = rt.invoke(repo.tool_name, action="inspect", dry_run=True)
            if repo.name == "gpt4free":
                self.assertFalse(res["ok"])
            else:
                self.assertTrue(res["ok"])
                self.assertIn("inspector", res["assets"])
        blocked = rt.invoke("openevolve_code_search", action="execute", dry_run=False, approved=False)
        self.assertFalse(blocked["ok"])

    def test_bootstrap_recall_and_evolution_plan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rt = AllInOneRuntime(ROOT, db_path=Path(tmp) / "mem.db")
            out = rt.run_task("Optimize superpowers debugging skill and prompt", provider="dry_run")
            self.assertGreaterEqual(out["trajectory_id"], 1)
            self.assertEqual(out["crystallized_skill"], "all_in_one_loop")
            self.assertTrue(out["evolution_plan"]["ok"])
            self.assertEqual(len(out["evolution_plan"]["selected_engines"]), 2)

            if rt.resolve_repo("superpowers") and rt.resolve_repo("voyager"):
                self.assertGreater(out["bootstrap"]["skills"], 5)
                self.assertGreaterEqual(out["recalled_count"], 1)

            blocked_evo = rt.plan_evolution(target="code", dry_run=False, approved=False)
            self.assertFalse(blocked_evo["ok"])

    def test_cli_evolve_dry_run(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli_main(["evolve", "--target", "code"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["target"], "code")
        self.assertEqual(parsed["sequential_budget"]["max_concurrent_models"], 1)


if __name__ == "__main__":
    unittest.main()
