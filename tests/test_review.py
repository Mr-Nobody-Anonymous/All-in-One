import tempfile
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from all_in_one_ai.review import review_patch, test_patch
from all_in_one_ai.runtime import AllInOneMemory

PATCH = b'''diff --git a/hello.txt b/hello.txt
--- a/hello.txt
+++ b/hello.txt
@@ -1 +1 @@
-old
+new
'''

class RuntimeStub:
    config = {}
    def __init__(self, root): self.root = root
    def resolve_repo(self, name): return self.root if name == 'superpowers' else None

class ReviewTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'project'
        self.root.mkdir()
        (self.root / 'hello.txt').write_text('old\n')
        self.patch = Path(self.temp.name) / 'change.patch'
        self.patch.write_bytes(PATCH)
        self.rt = RuntimeStub(self.root)

    def test_review_and_approval(self):
        result = review_patch(self.rt, 'superpowers_workflow', self.patch)
        self.assertTrue(result['applicable'])
        self.assertEqual((self.root / 'hello.txt').read_text(), 'old\n')
        with self.assertRaises(ValueError):
            review_patch(self.rt, 'superpowers_workflow', self.patch, apply=True, approved=True, digest='bad')
        result = review_patch(self.rt, 'superpowers_workflow', self.patch, apply=True, approved=True, digest=result['sha256'])
        self.assertTrue(result['applied'])
        self.assertEqual((self.root / 'hello.txt').read_text(), 'new\n')

    def test_project_inside_git_repository(self):
        import subprocess
        subprocess.run(['git', 'init', '-q', self.temp.name], check=True)
        result = review_patch(self.rt, 'superpowers_workflow', self.patch)
        self.assertTrue(result['applicable'])
        result = review_patch(self.rt, 'superpowers_workflow', self.patch, apply=True, approved=True, digest=result['sha256'])
        self.assertTrue(result['applied'])
        self.assertEqual((self.root / 'hello.txt').read_text(), 'new\n')

    def test_conflict_is_not_applied(self):
        (self.root / 'hello.txt').write_text('changed\n')
        result = review_patch(self.rt, 'superpowers_workflow', self.patch)
        self.assertFalse(result['applicable'])
        result = review_patch(self.rt, 'superpowers_workflow', self.patch, apply=True, approved=True, digest=result['sha256'])
        self.assertFalse(result['applied'])
        self.assertEqual((self.root / 'hello.txt').read_text(), 'changed\n')

    @patch('all_in_one_ai.sandbox.sandbox_command')
    def test_isolated_patch_test(self, sandbox):
        def fake(runtime, tool, image, command, **kwargs):
            self.assertEqual((runtime.resolve_repo('superpowers') / 'hello.txt').read_text(), 'new\n')
            return {'ok': True}
        sandbox.side_effect = fake
        result = test_patch(self.rt, 'superpowers_workflow', self.patch, 'python:3.12', ['true'], approved=True)
        self.assertTrue(result['ok'])
        self.assertEqual((self.root / 'hello.txt').read_text(), 'old\n')
        with self.assertRaises(ValueError):
            test_patch(self.rt, 'superpowers_workflow', self.patch, 'python:3.12', ['true'])

    def test_history(self):
        hub = AllInOneMemory(Path(self.temp.name) / 'db')
        try:
            hub.record_trajectory('first', 'planned')
            hub.record_trajectory('second', 'failed')
            self.assertEqual(hub.recent_trajectories(1)[0]['goal'], 'second')
            with self.assertRaises(ValueError): hub.recent_trajectories(0)
        finally:
            hub.close()

    def test_reverse_requires_approval_and_handles_conflict(self):
        initial = review_patch(self.rt, 'superpowers_workflow', self.patch)
        review_patch(self.rt, 'superpowers_workflow', self.patch, apply=True, approved=True, digest=initial['sha256'])
        reverse = review_patch(self.rt, 'superpowers_workflow', self.patch, reverse=True)
        self.assertTrue(reverse['applicable'])
        self.assertEqual(reverse['direction'], 'reverse')
        with self.assertRaises(ValueError):
            review_patch(self.rt, 'superpowers_workflow', self.patch, apply=True, reverse=True, digest=reverse['sha256'])
        result = review_patch(self.rt, 'superpowers_workflow', self.patch, apply=True, reverse=True, approved=True, digest=reverse['sha256'])
        self.assertTrue(result['applied'])
        self.assertEqual((self.root / 'hello.txt').read_text(), 'old\n')
