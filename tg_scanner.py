from telethon.sync import TelegramClient, events
import os
import json
from datetime import datetime

# === CONFIGURATION ===
api_id = int(os.environ["API_ID"])
api_hash = os.environ["API_HASH"]
phone_number = os.environ["TELEGRAM_PHONE"]
your_user_id = int(os.environ["ALERT_USER_ID"])
# ======================

# Temporary log holder
collected_logs = []

# Create a client session
client = TelegramClient('scanner_session', api_id, api_hash)


@client.on(events.NewMessage)
async def handler(event):
    sender = await event.get_sender()
    chat = await event.get_chat()

    message_data = {
        "username": sender.username or "None",
        "user_id": sender.id,
        "group": getattr(chat, 'title', 'Private Chat'),
        "message": event.raw_text,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    print(f"[LOG] {message_data['group']} - @{message_data['username']}: {message_data['message']}")

    collected_logs.append(message_data)

    if len(collected_logs) >= 10:
        filename = f"chatlog_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, 'w') as f:
            json.dump(collected_logs, f, indent=2)

        await client.send_file(your_user_id, filename, caption="📄 Telegram Chat Log")
        collected_logs.clear()


# Run the client
with client:
    client.start(phone=phone_number)
    print("🚀 Scanner bot is running...")
    client.run_until_disconnected()
