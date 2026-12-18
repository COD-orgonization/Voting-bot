import asyncio, os
from DataBase.mainDB import db
from core.engine import BotEngine
from adapters.telegram_adapter import TelegramAdapter
from adapters.vk_adapter import VKAdapter
from adapters.max_adapter import MAXAdapter

ADMINS = {int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x}

async def run_telegram():
    from DataBase.confing import TOKEN
    engine = BotEngine(db, ADMINS)
    await TelegramAdapter(engine, TOKEN).run()

async def run_vk():
    engine = BotEngine(db, ADMINS)
    await VKAdapter(engine, os.environ["VK_TOKEN"], int(os.environ["VK_GROUP_ID"])).run()

async def run_max():
    engine = BotEngine(db, ADMINS)
    await MAXAdapter(engine, os.environ["MAX_TOKEN"]).run()

async def main():
    platform = os.getenv("PLATFORM", "tg")
    await {"tg": run_telegram, "vk": run_vk, "max": run_max}[platform]()

if __name__ == "__main__":
    asyncio.run(main())