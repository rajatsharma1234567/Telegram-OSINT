import json
import sqlite3
import subprocess
import time
import logging
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ===== CONFIGURATION =====
# Corrected paths - goes up THREE levels to reach tele-osint root
SCRIPT_DIR = Path(__file__).parent.parent.parent  # Now points to tele-osint/
CRAWLER_PATH = SCRIPT_DIR / "data" / "live" / "mtproto_crawler.py"  # Correct location
INPUT_JSON = SCRIPT_DIR / "data" / "live" / "dc_status.json"
INPUT_DB = SCRIPT_DIR / "data" / "live" / "telegram_data.db"
STALE_THRESHOLD_HOURS = 1
ALERT_THRESHOLD_MS = 500

# ===== LOGGING SETUP =====
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(SCRIPT_DIR / "detection.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ===== FUNCTIONS =====
def validate_paths():
    """Check if required files exist."""
    logger.info(f"Looking for crawler at: {CRAWLER_PATH}")
    if not CRAWLER_PATH.exists():
        logger.error(f"Crawler not found at: {CRAWLER_PATH}")
        logger.info(f"Current working directory: {Path.cwd()}")
        return False
    return True

def load_data():
    """Load data from JSON or SQLite."""
    try:
        if INPUT_JSON.exists():
            with open(INPUT_JSON) as f:
                return json.load(f)
        logger.warning(f"{INPUT_JSON} not found. Will trigger crawler.")
    except json.JSONDecodeError:
        logger.error(f"Corrupted JSON file: {INPUT_JSON}")
    return []

def is_data_stale(data):
    """Check if data is older than threshold."""
    if not data:
        return True
    try:
        latest_entry = max(data, key=lambda x: x["timestamp"])
        latest_time = datetime.fromisoformat(latest_entry["timestamp"]).replace(tzinfo=None)
        return (datetime.now(timezone.utc).replace(tzinfo=None) - latest_time) > timedelta(hours=STALE_THRESHOLD_HOURS)
    except KeyError:
        logger.error("Invalid data format: 'timestamp' missing")
        return True

def analyze_dc_status(data):
    """Detect anomalies in DC status."""
    alerts = []
    for entry in data:
        try:
            if entry["status"] != "online":
                alerts.append(f"🔴 DC {entry['dc']} OFFLINE | IP: {entry['ip']}")
            elif entry["response_ms"] > ALERT_THRESHOLD_MS:
                alerts.append(f"⚠️ DC {entry['dc']} HIGH LATENCY: {entry['response_ms']}ms")
        except KeyError as e:
            logger.warning(f"Malformed entry: Missing key {e}")
    return alerts

def trigger_crawler():
    """Execute the crawler script."""
    try:
        logger.info(f"Attempting to run crawler from: {CRAWLER_PATH}")
        result = subprocess.run(
            ["python", str(CRAWLER_PATH)],
            check=True,
            cwd=SCRIPT_DIR,  # Run from project root
            capture_output=True,
            text=True
        )
        logger.info(f"Crawler executed successfully:\n{result.stdout}")
    except subprocess.CalledProcessError as e:
        logger.error(f"Crawler failed (code {e.returncode}):\n{e.stderr}")
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")

# ===== MAIN =====
def main():
    logger.info(f"Script starting from: {SCRIPT_DIR}")
    
    if not validate_paths():
        logger.critical("Path validation failed. Exiting.")
        return

    parser = argparse.ArgumentParser()
    parser.add_argument("--now", action="store_true", help="Run once immediately")
    args = parser.parse_args()

    if args.now:
        data = load_data()
        if is_data_stale(data) or not data:
            trigger_crawler()
            data = load_data()
        for alert in analyze_dc_status(data):
            logger.warning(alert)
    else:
        while True:
            data = load_data()
            if is_data_stale(data) or not data:
                trigger_crawler()
                data = load_data()
            for alert in analyze_dc_status(data):
                logger.warning(alert)
            time.sleep(300)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Monitoring stopped by user")
    except Exception as e:
        logger.critical(f"Fatal error: {str(e)}", exc_info=True)