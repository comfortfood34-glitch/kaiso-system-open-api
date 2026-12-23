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

    def test_staff_credentials(self):
        with self.assertRaises(ValueError):
            self.client.tables("")
        with self.assertRaises(ValueError):
            self.client.cancel_reservation("R-1", "demo", "session", "")
        self.conn.request.assert_not_called()

    def test_reschedule(self):
        for day, hour in [("2020-01-01","20:00"), ("2030-03-31","02:30")]:
            with self.assertRaises(ValueError):
                self.client.update_reservation("R", dict(date=day,time=hour,guests=2), "Europe/Madrid", "demo")
        self.conn.request.assert_not_called()


def contract(row):
    def check(self):
        name, args, verb, path, access = row
        getattr(self.client, name)(*args)
        method, url, body, headers = self.conn.request.call_args.args
        self.assertEqual((method, url.split("?")[0]), (verb, path))
        self.assertEqual("Authorization" in headers, access == "staff")
        self.assertEqual("X-Session-Token" in headers, access in ("session","step"))
        self.assertEqual("X-Stepup-Token" in headers, access == "step")
        self.assertNotIn("X-API-Key", headers)
    return check


import json
from pathlib import Path
for row in json.loads(Path(__file__).with_name("examples").joinpath("contracts.json").read_text()):
    setattr(Contracts, "test_"+row[0], contract(row))


class QueueTest(TestCase):
    def test_persistence(self):
        import tempfile
        import sqlite3
        from kaiso_queue import Waitlist
        with tempfile.TemporaryDirectory() as root:
            path = root+"/demo.db"
            q = Waitlist(path, "A")
            big, small = q.join(5), q.join(2)
            q.close()
            q = Waitlist(path, "A")
            other = Waitlist(path, "B")
            self.assertEqual(other.pending(), [])
            self.assertEqual(q.call_next(2), small)
            q.transition(small, "seated", "T1")
            self.assertEqual(q.call_next(6), big)
            with self.assertRaises(sqlite3.IntegrityError):
                q.transition(big, "seated", "T1")
            q.transition(small, "finished")
            q.transition(big, "waiting")
            q.transition(big, "cancelled")
            self.assertEqual(q.pending(), [])
            q.close()
            other.close()
