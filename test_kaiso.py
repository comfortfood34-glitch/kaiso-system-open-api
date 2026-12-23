from unittest.mock import patch
from unittest import TestCase
from kaiso import Kaiso


class Contracts(TestCase):
    def setUp(self):
        mock = patch("kaiso.HTTPSConnection")
        self.conn = mock.start().return_value
        self.addCleanup(mock.stop)
        self.response = self.conn.getresponse.return_value
        self.response.status = 200
        self.response.read.return_value = b'{}'
        self.client = Kaiso("https://example.org", "mock")

    def test_menu(self):
        self.assertEqual(self.client.menu("demo"), {})
        args = self.conn.request.call_args.args
        self.assertEqual(args[:2], ("GET", "/api/public/menu/demo"))
        self.assertNotIn("X-API-Key", args[3])

    def test_availability(self):
        self.client.availability("2030-01-02", 2)
        args = self.conn.request.call_args.args
        self.assertTrue(args[1].endswith("/availability?date=2030-01-02&guests=2"))
        self.assertEqual(args[3]["X-API-Key"], "mock")

    def test_reserve(self):
        self.client.reserve({"policy_accepted": True}, "one")
        self.assertEqual(self.conn.request.call_args.args[3]["Idempotency-Key"], "one")

    def test_order(self):
        self.client.order({"restaurant_id": "demo", "items": [{}]}, "two")
        headers = self.conn.request.call_args.args[3]
        self.assertEqual(headers["X-Idempotency-Key"], "two")
        self.assertNotIn("X-API-Key", headers)

    def test_consent(self):
        with self.assertRaises(ValueError):
            self.client.reserve({}, "one")
        self.conn.request.assert_not_called()

    def test_redirect(self):
        self.response.status = 307
        with self.assertRaisesRegex(RuntimeError, "307"):
            self.client.menu("demo")
