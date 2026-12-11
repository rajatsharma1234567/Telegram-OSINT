import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core.storage import (
    database_status, delete_task, initialize, list_tasks, purge_expired, record_alert,
    report_summary, save_task, set_task_enabled, tasks_for_chat,
)


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "monitor.sqlite3"
        initialize(self.database_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_task_upsert_and_delete(self):
        first_id = save_task(self.database_path, -100123, ["alpha"], 42)
        second_id = save_task(self.database_path, -100123, ["beta"], 42)
        self.assertEqual(first_id, second_id)
        tasks = list_tasks(self.database_path)
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["keywords"], ["beta"])
        self.assertTrue(delete_task(self.database_path, first_id))
        self.assertFalse(delete_task(self.database_path, first_id))

    def test_task_can_be_paused_and_resumed(self):
        task_id = save_task(self.database_path, -100123, ["alpha"], 42)
        self.assertEqual(len(tasks_for_chat(self.database_path, -100123)), 1)
        self.assertTrue(set_task_enabled(self.database_path, task_id, False))
        self.assertEqual(tasks_for_chat(self.database_path, -100123), [])
        self.assertFalse(list_tasks(self.database_path)[0]["enabled"])
        self.assertTrue(set_task_enabled(self.database_path, task_id, True))
        self.assertEqual(len(tasks_for_chat(self.database_path, -100123)), 1)

    def test_database_status_contains_only_aggregate_counts(self):
        task_id = save_task(self.database_path, -100123, ["alpha"], 42)
        record_alert(self.database_path, task_id, -100123, ["alpha"], 30)
        summary = database_status(self.database_path, 30)
        self.assertEqual(summary, {
            "database": "ok",
            "active_rules": 1,
            "paused_rules": 0,
            "monitored_groups": 1,
            "retained_alerts": 1,
        })

    def test_alert_metadata_is_aggregated_and_cascades_on_delete(self):
        task_id = save_task(self.database_path, -100123, ["alpha"], 42)
        record_alert(self.database_path, task_id, -100123, ["alpha", "beta"], 30)
        summary = report_summary(self.database_path, 30)
        self.assertEqual([(row["keyword"], row["matches"]) for row in summary],
                         [("alpha", 1), ("beta", 1)])
        delete_task(self.database_path, task_id)
        self.assertEqual(report_summary(self.database_path, 30), [])

    def test_expired_alert_metadata_is_purged(self):
        task_id = save_task(self.database_path, -100123, ["alpha"], 42)
        record_alert(self.database_path, task_id, -100123, ["alpha"], 30)
        old_timestamp = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat(timespec="seconds")
        with closing(sqlite3.connect(self.database_path)) as db:
            db.execute("UPDATE alerts SET created_at = ?", (old_timestamp,))
            db.commit()
        self.assertEqual(purge_expired(self.database_path, 30), 1)
        self.assertEqual(report_summary(self.database_path, 30), [])


if __name__ == "__main__":
    unittest.main()
