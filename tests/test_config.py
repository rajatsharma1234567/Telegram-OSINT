import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.config import Settings


class SettingsTests(unittest.TestCase):
    def environment(self, **overrides):
        values = {
            "CONTROLLER_BOT_TOKEN": "controller-token",
            "OBSERVER_BOT_TOKEN": "observer-token",
            "ANALYZER_BOT_TOKEN": "analyzer-token",
            "ALERT_CHAT_ID": "-1009876543210",
            "OPERATOR_IDS": "123456, 789012",
            "ALLOWED_CHAT_IDS": "-1001234567890",
            "DATABASE_PATH": str(Path(tempfile.gettempdir()) / "monitor-test.sqlite3"),
            "RETENTION_DAYS": "30",
        }
        values.update(overrides)
        return patch.dict(os.environ, values, clear=True)

    def test_valid_configuration(self):
        with self.environment():
            settings = Settings.from_env()
        self.assertEqual(settings.operator_ids, frozenset({123456, 789012}))
        self.assertEqual(settings.allowed_chat_ids, frozenset({-1001234567890}))
        self.assertEqual(settings.retention_days, 30)

    def test_private_chat_id_is_rejected_as_monitored_group(self):
        with self.environment(ALLOWED_CHAT_IDS="123456"):
            with self.assertRaisesRegex(ValueError, "invalid Telegram ID"):
                Settings.from_env()

    def test_duplicate_bot_tokens_are_rejected(self):
        with self.environment(ANALYZER_BOT_TOKEN="controller-token"):
            with self.assertRaisesRegex(ValueError, "separate Telegram bot token"):
                Settings.from_env()


if __name__ == "__main__":
    unittest.main()
