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

class TestWorkbench(unittest.TestCase):
    def test_health_and_source_search(self) -> None:
        from all_in_one_ai.workbench import project_health, source_search
        rt = AllInOneRuntime(ROOT)
        report = project_health(rt)
        self.assertEqual(len(report['projects']), 23)
        found = source_search(rt, 'class AllInOne', tool='superpowers_workflow', limit=2)
        self.assertEqual(found['matches'], [])
        found = source_search(rt, 'debugging', tool='superpowers_workflow', limit=2)
        self.assertEqual(len(found['matches']), 2)
        self.assertTrue(found['truncated'])
        with self.assertRaises(ValueError):
            source_search(rt, 'x', tool='unknown')

    def test_execution_requires_approval_and_is_explicit(self) -> None:
        from all_in_one_ai.workbench import execute_project
        rt = AllInOneRuntime(ROOT)
        with self.assertRaises(ValueError):
            execute_project(rt, 'superpowers_workflow', [sys.executable, '-c', 'print(123)'])
        result = execute_project(rt, 'superpowers_workflow', [sys.executable, '-c', 'print(123)'], approved=True)
        self.assertTrue(result['ok'])
        self.assertEqual(result['stdout'].strip(), '123')
        with self.assertRaises(ValueError):
            execute_project(rt, 'g4f_proxy', [sys.executable], approved=True)
        self.assertFalse(rt.invoke('superpowers_workflow', 'execute')['ok'])

    def test_recall_passed_to_provider_and_no_false_success(self) -> None:
        from all_in_one_ai.runtime import AllInOneMemory
        with tempfile.TemporaryDirectory() as tmp:
            rt = AllInOneRuntime(ROOT, db_path=Path(tmp) / 'db.sqlite')
            hub = AllInOneMemory(rt.db_path)
            hub.add('note', 'uniquecontext useful reference')
            hub.close()
            prompts = []
            rt.generate = lambda prompt, provider='dry_run': prompts.append(prompt) or 'answer'
            result = rt.run_task('uniquecontext', provider='fake')
            self.assertIn('uniquecontext useful reference', prompts[0])
            self.assertEqual(result['outcome_status'], 'not_evaluated')
            hub = AllInOneMemory(rt.db_path)
            self.assertIsInstance(hub.recall('AND OR NOT'), list)
            hub.close()


if __name__ == "__main__":
    unittest.main()
