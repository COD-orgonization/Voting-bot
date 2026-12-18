import asyncio
from DataBase.mainDB import db
from DataBase.confing import TOKEN
from core.engine import BotEngine
from adapters.telegram_adapter import TelegramAdapter

async def run_telegram():
    engine = BotEngine(db, admin_ids=set())
    await TelegramAdapter(engine, TOKEN).run()

async def main():
    await run_telegram()

if __name__ == "__main__":
    asyncio.run(main())