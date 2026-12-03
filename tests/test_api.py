"""Checks the endpoint used on the hosted website."""
import base64
import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from api.analyze import handler


class QuietHandler(handler):
    def log_message(self, *args):
        pass


class HostedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_address[1]}/analyze"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def post(self, body):
        request = urllib.request.Request(self.url, json.dumps(body).encode(), {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            with error:
                return error.code, json.loads(error.read())

    def test_sample_and_upload(self):
        self.assertEqual(self.post({"source": "sample"})[0], 200)
        text = base64.b64encode(" ".join(f"w{i}" for i in range(60)).encode()).decode()
        status, report = self.post({"source": "upload", "files": [{"name": "a.txt", "data": text},
                                                                 {"name": "b.txt", "data": text}]})
        self.assertEqual((status, report["pairs"][0]["score"]), (200, 100))

    def test_server_folders_cannot_be_read(self):
        status, reply = self.post({"source": "folder", "path": "."})
        self.assertEqual(status, 400)
        self.assertNotIn("texts", reply)


if __name__ == "__main__":
    unittest.main()
