import tempfile
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from all_in_one_ai.runtime import AllInOneRuntime
from all_in_one_ai.coordinator import run_workflow


def job(name, phase='execute'):
    return {'name': name, 'phase': phase, 'tool': 'superpowers_workflow',
            'image': 'python:3.12', 'command': ['python', '--version']}


class CoordinatorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.rt = AllInOneRuntime(ROOT, db_path=Path(self.tmp.name) / 'db')

    @patch('all_in_one_ai.coordinator.sandbox_command')
    def test_plan_no_jobs_executed(self, sandbox):
        result = run_workflow(self.rt, {'goal': 'skills', 'jobs': [job('one'), job('test', 'evaluate')]})
        self.assertEqual(result['status'], 'planned')
        self.assertEqual(result['phases'][0]['result']['count'], 23)
        self.assertEqual(result['phases'][2]['jobs'][0]['status'], 'planned')
        sandbox.assert_not_called()

    @patch('all_in_one_ai.coordinator.sandbox_command')
    def test_execute_results_reach_synthesis(self, sandbox):
        sandbox.return_value = {'ok': True, 'stdout': 'test output'}
        with patch.object(self.rt, 'generate', return_value='summary') as generate:
            result = run_workflow(self.rt, {'goal': 'test', 'jobs': [job('one'), job('check', 'evaluate')]}, execute=True, approved=True)
        self.assertEqual(result['status'], 'completed')
        self.assertEqual(sandbox.call_count, 2)
        self.assertIn('test output', generate.call_args.args[0])
        self.assertEqual(result['phases'][-1]['status'], 'planned')

    @patch('all_in_one_ai.coordinator.sandbox_command')
    def test_failure_stops_later_jobs(self, sandbox):
        sandbox.return_value = {'ok': False, 'stdout': 'failure'}
        result = run_workflow(self.rt, {'goal': 'test', 'jobs': [job('one'), job('check', 'evaluate')]}, execute=True, approved=True)
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(sandbox.call_count, 1)
        self.assertEqual(result['phases'][3]['jobs'][0]['status'], 'skipped_after_failure')

    @patch('all_in_one_ai.coordinator.sandbox_command')
    def test_reject_invalid_or_unapproved_before_side_effects(self, sandbox):
        for workflow, kwargs in [({'goal': 'test', 'jobs': [job('one')]}, {'execute': True}),
                                 ({'goal': 'test', 'jobs': [job('eval', 'evaluate'), job('late')]}, {}),
                                 ({'goal': 'test', 'jobs': [job('same'), job('same')]}, {}),
                                 ({'goal': 'test', 'jobs': [job('one'), {'name': 'bad'}]}, {})]:
            with self.assertRaises(ValueError):
                run_workflow(self.rt, workflow, **kwargs)
        self.assertFalse(self.rt.db_path.exists())
        sandbox.assert_not_called()

class PreviewTest(unittest.TestCase):
    def test_validation_fingerprint_and_no_side_effects(self):
        from all_in_one_ai.coordinator import workflow_preview
        with tempfile.TemporaryDirectory() as tmp:
            rt = AllInOneRuntime(ROOT, db_path=Path(tmp) / 'db')
            definition = {'goal': 'test', 'jobs': [job('one')]}
            preview = workflow_preview(rt, definition)
            self.assertEqual(preview['sha256'], workflow_preview(rt, definition)['sha256'])
            self.assertFalse(rt.db_path.exists())
            with self.assertRaisesRegex(ValueError, 'digest'):
                run_workflow(rt, definition, execute=True, approved=True, approval_digest='wrong')
            self.assertFalse(rt.db_path.exists())

    def test_doctor_probing_is_opt_in(self):
        from all_in_one_ai.diagnostics import doctor
        with patch('all_in_one_ai.diagnostics.ModelDiscovery.probe_ollama') as probe:
            report = doctor(AllInOneRuntime(ROOT))
            self.assertEqual(report['checks']['source_trees']['total'], 23)
            self.assertFalse(report['checks']['ollama']['probed'])
            probe.assert_not_called()
            probe.return_value = {'reachable': True, 'models': ['test']}
            report = doctor(AllInOneRuntime(ROOT), probe_ollama=True)
            self.assertTrue(report['checks']['ollama']['reachable'])
            probe.assert_called_once()
