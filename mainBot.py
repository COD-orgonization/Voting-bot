import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command

from DataBase.confing import TOKEN
from DataBase.mainDB import db
from core.services import VotingService
from core.keyboards import main_menu
from handlers import registration, voting, admin

def build_app() -> tuple[Bot, Dispatcher]:
    bot = Bot(token=TOKEN)
    dp = Dispatcher()
    svc = VotingService(db)

    dp.include_router(registration.build(db))
    dp.include_router(voting.build(db))
    dp.include_router(admin.build(db, bot))

    @dp.message(Command("start"))
    async def start(m: types.Message):
        db.add_user(m.from_user.id)
        await m.answer(
            "👋 Дорогие участники! Предлагаю принять участие в голосовании "
            "за звание принца и принцессы бала.\n\n"
            "<b>📋 Основные функции:</b>\n"
            "1. 📝 Пройдите регистрацию\n"
            "2. 🗳️ Голосуйте за участников\n"
            "3. 🔄 /reset_my_votes — изменить выбор\n"
            "4. 🗑️ /delete_my_account — удалить свой профиль",
            reply_markup=main_menu(svc.voting_enabled()), parse_mode="HTML")

    @dp.message(Command("reset_my_votes"))
    async def reset_my(m: types.Message):
        db.reset_user_votes(m.from_user.id)
        await m.answer("✅ Ваши голоса успешно аннулированы!")

    @dp.message(Command("delete_my_account"))
    async def delete_me(m: types.Message):
        uid = m.from_user.id
        user = db.get_user(uid)
        voters = svc.voters_of(uid)
        if not db.delete_user(uid):
            return await m.answer("❌ Не удалось удалить аккаунт.")
        for v in voters:
            try:
                await bot.send_message(
                    v, f"⚠️ Пользователь <b>{user['fio']}</b> удален. "
                       f"Ваш голос аннулирован.", parse_mode="HTML")
            except Exception:
                pass
        await m.answer("✅ Ваш аккаунт успешно удалён!")

    return bot, dp

async def main():
    bot, dp = build_app()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())