import asyncio
import logging
from app.config import LOG_LEVEL
from app.telegram_client import run

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("logs/importer.log", encoding="utf-8"),
    ],
)

if __name__ == "__main__":
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        logging.info("Importer stopped by operator.")
