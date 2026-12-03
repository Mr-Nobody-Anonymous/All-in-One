"""Standalone unit tests for all-in-one-ai."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from all_in_one_ai.catalog import ALL_IN_ONE_REPOS, by_tool  # noqa: E402
from all_in_one_ai.runtime import AllInOneRuntime  # noqa: E402


class TestAllInOne(unittest.TestCase):
    def test_23_repos_and_unique_tools(self) -> None:
        self.assertEqual(len(ALL_IN_ONE_REPOS), 23)
        self.assertEqual(len(by_tool()), 23)

    def test_tools_inspect_and_self_modify_gate(self) -> None:
        rt = AllInOneRuntime(ROOT)
        self.assertEqual(len(rt.export_mcp_tools()), 23)
        for repo in ALL_IN_ONE_REPOS:
            res = rt.invoke(repo.tool_name, action="inspect", dry_run=True)
            if repo.name == "gpt4free":
                self.assertFalse(res["ok"])
            else:
                self.assertTrue(res["ok"])
        blocked = rt.invoke("openevolve_code_search", action="execute", dry_run=False, approved=False)
        self.assertFalse(blocked["ok"])

    def test_standalone_run_and_skill_crystallization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rt = AllInOneRuntime(ROOT, db_path=Path(tmp) / "mem.db")
            out = rt.run_task("Optimize prompt and recall skills", provider="dry_run")
            self.assertGreaterEqual(out["trajectory_id"], 1)
            self.assertEqual(out["crystallized_skill"], "all_in_one_loop")


if __name__ == "__main__":
    unittest.main()
