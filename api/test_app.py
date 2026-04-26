import os
os.environ['PIPELINE_NO_POLL'] = '1'  # MUST be set before importing app
import threading
import unittest
from unittest.mock import patch
from api import app as app_module
from api import pipeline


class TestApp(unittest.TestCase):
    def setUp(self):
        app_module.app.config['TESTING'] = True
        self.client = app_module.app.test_client()

    def test_leds_status(self):
        r = self.client.get('/leds')
        self.assertEqual(r.status_code, 200)

    def test_leds_content_type(self):
        r = self.client.get('/leds')
        self.assertEqual(r.headers['Content-Type'], 'application/octet-stream')

    def test_leds_length(self):
        r = self.client.get('/leds')
        self.assertEqual(len(r.data), 26)

    def test_leds_cache_control(self):
        r = self.client.get('/leds')
        self.assertEqual(r.headers.get('Cache-Control'), 'no-store')

    def test_health(self):
        r = self.client.get('/health')
        self.assertEqual(r.status_code, 200)
        body = r.get_json()
        self.assertTrue(body['ok'])
        self.assertEqual(body['bitmask_bytes'], 26)

    def test_leds_returns_pipeline_bytes(self):
        with patch.object(pipeline, 'get_bitmask', return_value=b'\xff' * 26):
            r = self.client.get('/leds')
            self.assertEqual(r.data, b'\xff' * 26)

    def test_polling_not_started_during_tests(self):
        """PIPELINE_NO_POLL=1 guard must prevent any gtfs-poller thread from starting."""
        poller_threads = [t for t in threading.enumerate() if 'gtfs-poller' in t.name]
        self.assertEqual(
            poller_threads, [],
            msg=f"Expected no gtfs-poller thread, found: {poller_threads}"
        )


if __name__ == '__main__':
    unittest.main()
