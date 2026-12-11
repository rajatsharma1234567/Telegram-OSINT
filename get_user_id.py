from telethon.sync import TelegramClient

import os
api_id = int(os.environ["API_ID"])
api_hash = os.environ["API_HASH"]

client = TelegramClient('getme', api_id, api_hash)
client.start()
me = client.get_me()
print(f"✅ Your user ID is: {me.id}")

