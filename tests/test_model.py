"""Contract tests with synthetic data only."""
import importlib
import pathlib
import sys
import types
import unittest
from datetime import datetime, timezone

# Load pure modules without importing Home Assistant or the integration entry point.
root = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "nexsis"
pkg = types.ModuleType("nexsis_test")
pkg.__path__ = [str(root)]
sys.modules["nexsis_test"] = pkg
model = importlib.import_module("nexsis_test.model")


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 15, 21, 0, tzinfo=timezone.utc)
        self.snapshot = {"observed_at": self.now.isoformat(),
                         "status": {"label": "DEMO", "code": "DEMO"},
                         "active_intervention_count": 0}

    def test_valid(self):
        self.assertEqual(model.parse_snapshot(self.snapshot, self.now).active_intervention_count, 0)

    def test_missing_count(self):
        del self.snapshot["active_intervention_count"]
        with self.assertRaises(model.SnapshotError):
            model.parse_snapshot(self.snapshot, self.now)

    def test_bool_count(self):
        self.snapshot["active_intervention_count"] = False
        with self.assertRaises(model.SnapshotError):
            model.parse_snapshot(self.snapshot, self.now)

    def test_stale(self):
        self.snapshot["observed_at"] = "2026-12-15T20:00:00Z"
        with self.assertRaises(model.SnapshotError):
            model.parse_snapshot(self.snapshot, self.now)

    def test_naive_timestamp(self):
        self.snapshot["observed_at"] = "2026-12-15T21:00:00"
        with self.assertRaises(model.SnapshotError):
            model.parse_snapshot(self.snapshot, self.now)

    def test_https(self):
        self.assertEqual(model.validate_url("https://example.invalid/snapshot"), "https://example.invalid/snapshot")
        for url in ("http://example.invalid", "https://user:pass@example.invalid", "https://example.invalid/?secret=1"):
            with self.assertRaises(model.SnapshotError):
                model.validate_url(url)

    def test_notifications(self):
        attrs = {"package": "bio.aum.opsready.nexsis", "post_time": int(self.now.timestamp()*1000)}
        self.assertEqual(model.notification_time(attrs, self.now), self.now)
        attrs["package"] = "other.app"
        self.assertIsNone(model.notification_time(attrs, self.now))

    def test_missing_notification_timestamp(self):
        self.assertIsNone(model.notification_time({"package": "bio.aum.opsready.nexsis"}, self.now))


if __name__ == "__main__":
    unittest.main()
