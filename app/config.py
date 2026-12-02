import os
from dotenv import load_dotenv

load_dotenv()

def required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value

TG_API_ID = int(required("TG_API_ID"))
TG_API_HASH = required("TG_API_HASH")
TG_PHONE = os.getenv("TG_PHONE", "").strip()
TG_SESSION_STRING = os.getenv("TG_SESSION_STRING", "").strip()
if not TG_SESSION_STRING and not TG_PHONE:
    raise RuntimeError("Set TG_SESSION_STRING (recommended for Render) or TG_PHONE (interactive VPS login).")

SUPABASE_URL = required("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = required("SUPABASE_SERVICE_ROLE_KEY")

TG_CHANNELS = [
    item.strip()
    for item in required("TG_CHANNELS").split(",")
    if item.strip()
]

HISTORY_LIMIT = int(os.getenv("HISTORY_LIMIT", "0"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

if HISTORY_LIMIT < 0:
    raise RuntimeError("HISTORY_LIMIT must be 0 or a positive integer.")
if not TG_CHANNELS:
    raise RuntimeError("Add at least one authorized channel to TG_CHANNELS.")
