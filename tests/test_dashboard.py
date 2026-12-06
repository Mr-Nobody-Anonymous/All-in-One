import http.client
from http.server import ThreadingHTTPServer
from pathlib import Path
import sys
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from all_in_one_ai.runtime import AllInOneRuntime
from all_in_one_ai.dashboard import make_handler


class DashboardTest(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(AllInOneRuntime(ROOT)))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=3)
        conn.request(method, path)
        response = conn.getresponse()
        data = response.read()
        conn.close()
        return response.status, data

    def test_dashboard_and_read_only_endpoints(self):
        self.assertEqual(self.request('GET', '/')[0], 200)
        import json
        health = json.loads(self.request('GET', '/api/health')[1])
        self.assertEqual(health['count'], 23)
        self.assertEqual(self.request('GET', '/api/doctor')[0], 200)
        self.assertEqual(self.request('GET', '/api/history')[0], 404)
        self.assertEqual(self.request('POST', '/api/health')[0], 501)
