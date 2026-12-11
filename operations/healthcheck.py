"""Container health check for the local SQLite store."""

import sqlite3
import sys

from core.config import Settings
from core.storage import database_status


def main() -> int:
    try:
        settings = Settings.from_env()
        if not settings.database_path.is_file():
            print("unhealthy: database file is missing")
            return 1
        status = database_status(settings.database_path, settings.retention_days)
        if status["database"] != "ok":
            print("unhealthy: database integrity check failed")
            return 1
    except (OSError, sqlite3.Error, ValueError):
        print("unhealthy: configuration or database check failed")
        return 1
    print("healthy")
    return 0


if __name__ == "__main__":
    sys.exit(main())
