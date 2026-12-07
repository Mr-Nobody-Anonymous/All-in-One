"""Tests for sandbox command construction; Docker itself is not required."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from all_in_one_ai.runtime import AllInOneRuntime
from all_in_one_ai.sandbox import sandbox_command, compare_projects
from all_in_one_ai.cli import _serve_mcp


class SandboxTests(unittest.TestCase):
    def setUp(self):
        self.rt = AllInOneRuntime(ROOT)

    def test_approval_and_provider_gate(self):
        with self.assertRaises(ValueError):
            sandbox_command(self.rt, 'superpowers_workflow', 'python:3', ['python', '--version'])
        with self.assertRaises(ValueError):
            sandbox_command(self.rt, 'g4f_proxy', 'python:3', ['python'], approved=True)
        with self.assertRaises(ValueError):
            sandbox_command(self.rt, 'superpowers_workflow', '--bad', ['python'], approved=True)

    @patch('all_in_one_ai.sandbox.subprocess.run')
    def test_isolation_and_cleanup(self, run):
        run.return_value = subprocess.CompletedProcess([], 0)
        result = sandbox_command(self.rt, 'superpowers_workflow', 'python:3', ['python', '--version'], approved=True)
        self.assertTrue(result['ok'])
        args = run.call_args_list[0].args[0]
        for flag in ('--network=none', '--read-only', '--cap-drop=ALL', '--pull=never', '--user=65534:65534'):
            self.assertIn(flag, args)
        self.assertTrue(any(x.endswith('dst=/project,readonly') for x in args))
        self.assertEqual(run.call_args_list[1].args[0][:3], ['docker', 'rm', '-f'])

    @patch('all_in_one_ai.sandbox.subprocess.run')
    def test_timeout_cleanup(self, run):
        run.side_effect = [subprocess.TimeoutExpired('docker', 1), subprocess.CompletedProcess([], 0)]
        result = sandbox_command(self.rt, 'superpowers_workflow', 'python:3', ['python'], approved=True, timeout=1)
        self.assertTrue(result['timed_out'])
        self.assertFalse(result['ok'])
        self.assertTrue(result['cleanup_attempted'])

    @patch('all_in_one_ai.sandbox.sandbox_command')
    def test_compare_does_not_promote(self, run):
        run.side_effect = [{'ok': True, 'timed_out': False, 'error': None, 'returncode': 0},
                           {'ok': False, 'timed_out': False, 'error': None, 'returncode': 1}]
        result = compare_projects(self.rt, 'superpowers_workflow', 'voyager_skill_library', 'image', ['test'], approved=True)
        self.assertTrue(result['comparable'])
        self.assertFalse(result['promotion_performed'])

    def test_mcp_survives_bad_requests(self):
        requests = 'not-json\n' + json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {'name': 'bad'}}) + '\n' + json.dumps({'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call', 'params': {'name': 'all_in_one_health'}}) + '\n'
        out = io.StringIO()
        with patch('sys.stdin', io.StringIO(requests)), patch('sys.stdout', out):
            _serve_mcp(self.rt)
        results = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual(results[0]['error']['code'], -32700)
        self.assertEqual(results[1]['error']['code'], -32602)
        self.assertEqual(json.loads(results[2]['result']['content'][0]['text'])['count'], 23)
