import json
import sqlite3
import time
import os
# from datetime import datetime
from datetime import datetime, timezone 
from telethon import TelegramClient, errors
from telethon.sessions import StringSession
import warnings
# warnings.filterwarnings("ignore", category=RuntimeWarning)  # Suppress tracemalloc noise

# ===== CONFIGURATION =====
# Load credentials from environment variables or default Telethon session
API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
PHONE_NUMBER = os.getenv('TELEGRAM_PHONE') or None  # Optional

# Proxy (optional)
PROXY = None  # Set to None if not using proxy
# PROXY = ("socks5", "proxy_ip", 1080, True, "proxy_user", "proxy_pass")

# Data settings
OUTPUT_JSON = "dc_status.json"
OUTPUT_DB = "telegram_data.db"
SLEEP_BETWEEN_REQUESTS = 2  # Avoid flood wait

# ===== FUNCTIONS =====
def load_or_create_json():
    """Load or initialize JSON output file."""
    if not os.path.exists(OUTPUT_JSON):
        with open(OUTPUT_JSON, "w") as f:
            json.dump([], f)
        return []
    with open(OUTPUT_JSON, "r") as f:
        return json.load(f)

def save_to_json(data):
    """Save data to JSON file."""
    existing_data = load_or_create_json()
    existing_data.append(data)
    with open(OUTPUT_JSON, "w") as f:
        json.dump(existing_data, f, indent=4)

def init_db():
    """Initialize SQLite database."""
    conn = sqlite3.connect(OUTPUT_DB)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dc_status (
            ip TEXT, dc INTEGER, status TEXT,
            response_ms INTEGER, timestamp DATETIME,
            packet_loss TEXT, location TEXT
        )
    """)
    conn.commit()
    conn.close()

def save_to_db(data):
    """Save data to SQLite DB."""
    conn = sqlite3.connect(OUTPUT_DB)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO dc_status VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        data["ip"], data["dc"], data["status"],
        data["response_ms"], data["timestamp"],
        data.get("packet_loss", "0%"), data.get("location", "Unknown")
    ))
    conn.commit()
    conn.close()

def test_dc_connection(client, dc_ip, dc_number):
    """Test connectivity to a Telegram DC."""
    start_time = time.time()
    try:
        client.session.set_dc(dc_number, dc_ip, 443)
        client.connect()
        if client.is_connected():
            return {
                "ip": dc_ip,
                "dc": dc_number,
                "status": "online",
                "response_ms": int((time.time() - start_time) * 1000),
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "packet_loss": "0%",
                "location": "Unknown"
            }
    except Exception as e:
        print(f"DC {dc_number} failed: {str(e)}")
    return {
        "ip": dc_ip,
        "dc": dc_number,
        "status": "offline",
        "response_ms": -1,
        # "timestamp": datetime.utcnow().isoformat() + "Z",
        "timestamp": datetime.now(timezone.utc).isoformat(),  # Automatically adds 'Z'
        "packet_loss": "100%",
        "location": "Unknown"
    }

# ===== MAIN =====
def main():
    init_db()
    DC_LIST = [
        {"ip": "149.154.175.50", "dc": 1},  # DC1
        {"ip": "149.154.167.51", "dc": 2},  # DC2
        # Add more DCs as needed
    ]

    # Initialize client (auto-loads session if exists)
    client = TelegramClient(
        os.getenv('TELEGRAM_SESSION') or 'anon',  # Default: 'anon.session'
        API_ID,
        API_HASH,
        proxy=PROXY
    )

    try:
        # Start client (uses existing session or prompts for phone/login)
        client.start(
            phone=lambda: PHONE_NUMBER if PHONE_NUMBER else input('Phone: '),
            password=lambda: os.getenv('TELEGRAM_PASSWORD') or input('2FA Password: ')
        )

        for dc in DC_LIST:
            print(f"Testing DC {dc['dc']} ({dc['ip']})...")
            result = test_dc_connection(client, dc["ip"], dc["dc"])
            save_to_json(result)
            save_to_db(result)
            time.sleep(SLEEP_BETWEEN_REQUESTS)

    except Exception as e:
        print(f"Fatal error: {e}")
    finally:
        client.disconnect()

if __name__ == "__main__":
    print("Starting MTProto Crawler...")
    main()
    print("Data saved to:", OUTPUT_JSON, "and", OUTPUT_DB)