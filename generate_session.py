"""Run locally to create a Telethon StringSession for Render environment variables."""
from telethon.sync import TelegramClient
from telethon.sessions import StringSession

api_id = int(input("Telegram API ID: ").strip())
api_hash = input("Telegram API Hash: ").strip()
phone = input("Telegram phone (international format): ").strip()

with TelegramClient(StringSession(), api_id, api_hash) as client:
    client.start(phone=phone)
    print("\nCopy this value into Render as TG_SESSION_STRING. Keep it secret:\n")
    print(client.session.save())
