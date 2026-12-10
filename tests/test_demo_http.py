"""Check the public-demo mount and cookie boundary without network access."""
import http.client
import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from rag_app import run


class MountedDemoTests(unittest.TestCase):
    def test_mount_links_and_secure_scoped_session(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(run, 'RUNTIME', Path(directory)), patch.object(run, 'BASE_PATH', '/northline'):
            server = ThreadingHTTPServer(('127.0.0.1', 0), run.Handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                connection = http.client.HTTPConnection('127.0.0.1', server.server_port)
                connection.request('GET', '/')
                response = connection.getresponse()
                page = response.read().decode('utf-8')
                self.assertIn('href="/northline/login"', page)
                self.assertIn("fetch('/northline/session'", page)
                payload = json.dumps({'username': 'daniel', 'password': 'abc123'})
                connection.request('POST', '/login', payload, {'Content-Type': 'application/json', 'X-Forwarded-Proto': 'https'})
                response = connection.getresponse()
                response.read()
                self.assertEqual(response.status, 200)
                cookie = response.getheader('Set-Cookie')
                self.assertIn('Path=/northline', cookie)
                self.assertIn('Max-Age=43200', cookie)
                self.assertIn('Secure', cookie)
                connection.close()
            finally:
                server.shutdown()
                server.server_close()
                thread.join()


if __name__ == '__main__':
    unittest.main()
