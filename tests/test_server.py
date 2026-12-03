"""Checks the web server the way a browser uses it."""
import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from app import PAGES, Handler


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)  # 0 = any free port
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def call(self, path, body=None, headers=None):
        request = urllib.request.Request(self.base + path, data=body, headers=headers or {})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as error:
            with error:
                return error.code, error.read()

    def post(self, body, kind="application/json"):
        return self.call("/analyze", body, {"Content-Type": kind})

    def test_every_page_file_is_served(self):
        for path in PAGES:
            self.assertEqual(self.call(path)[0], 200, path)

    def test_files_outside_the_page_list_are_hidden(self):
        for path in ["/app.py", "/../app.py", "/samples/asha.txt"]:
            self.assertEqual(self.call(path)[0], 404, path)

    def test_sample_analysis(self):
        status, body = self.post(json.dumps({"source": "sample"}).encode())
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["compared"], 8)

    def test_bad_requests_get_a_message_not_a_crash(self):
        for body in [b"not json", b"{}", b"[1]", json.dumps({"source": "folder", "path": "no/such"}).encode()]:
            status, reply = self.post(body)
            self.assertEqual(status, 400, body)
            self.assertIn("error", json.loads(reply))

    def test_other_websites_cannot_post(self):
        self.assertEqual(self.post(b"{}", "text/plain")[0], 404)
        status = self.call("/", headers={"Host": "evil.example"})[0]
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
