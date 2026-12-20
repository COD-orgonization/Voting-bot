from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from DataBase.mainDB import UserDB
from core.services import VotingService, VOTES
from core.keyboards import main_menu

def build(db: UserDB, bot) -> Router:
    router = Router()
    svc = VotingService(db)

    def _user_list_kb(users):
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text=f"{'👨' if u['gender'] else '👩'} {u['fio']}",
                callback_data=f"delete_show_user_{u['id']}")]
            for u in users])

    @router.message(Command("admin_comand_delete_user"))
    async def delete_start(m: types.Message):
        users = db.get_regestration_users()
        if not users:
            return await m.answer("❌ Нет пользователей для удаления.")
        await m.answer("Выберите пользователя для удаления:", reply_markup=_user_list_kb(users))

    @router.callback_query(F.data.startswith("delete_show_user_"))
    async def delete_show(c: types.CallbackQuery):
        uid = int(c.data.split("_")[3])
        user = db.get_user(uid)
        if not user:
            return await c.answer("❌ Пользователь не найден!", show_alert=True)
        caption = (f"{'👨' if user['gender'] else '👩'} <b>{user['fio']}</b>\n\n"
                   f"📝 <b>О себе:</b>\n{user['description']}\n\n"
                   f"❤️ Голосов: {user['vote_count']}")
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🗑️ Удалить пользователя",
                                  callback_data=f"delete_confirm_{uid}")],
            [InlineKeyboardButton(text="⬅️ Назад к списку",
                                  callback_data="delete_back_to_list")]])
        await c.message.delete()
        await c.message.answer_photo(photo=user["photo_id"], caption=caption,
                                     reply_markup=kb, parse_mode="HTML")
        await c.answer()

    @router.callback_query(F.data.startswith("delete_confirm_"))
    async def delete_confirm(c: types.CallbackQuery):
        uid = int(c.data.split("_")[2])
        user = db.get_user(uid)
        if not user:
            return await c.answer("❌ Пользователь не найден!", show_alert=True)
        voters = svc.voters_of(uid)
        if not db.delete_user(uid):
            return await c.answer("❌ Не удалось удалить пользователя.", show_alert=True)

        for chat_id, text in [(uid, "❌ Ваш аккаунт был удален администратором.")] + \
                [(v, f"⚠️ Пользователь <b>{user['fio']}</b>, за которого вы голосовали, "
                     f"был удален. Ваш голос аннулирован.") for v in voters]:
            try:
                await bot.send_message(chat_id=chat_id, text=text, parse_mode="HTML")
            except Exception:
                pass

        await c.message.edit_caption(
            caption=f"✅ Пользователь <b>{user['fio']}</b> успешно удален!",
            parse_mode="HTML")
        await c.answer("✅ Пользователь удален!", show_alert=True)

    @router.callback_query(F.data == "delete_back_to_list")
    async def delete_back(c: types.CallbackQuery):
        users = db.get_regestration_users()
        await c.message.delete()
        if not users:
            await c.message.answer("❌ Нет пользователей для удаления.")
        else:
            await c.message.answer("Выберите пользователя для удаления:",
                                   reply_markup=_user_list_kb(users))
        await c.answer()

    @router.message(Command("admin_comand_get_state"))
    async def stats(m: types.Message):
        users = db.get_regestration_users()
        if not users:
            return await m.answer("❌ Нет данных для статистики.")
        lines = []
        for v in VOTES:
            group = sorted((u for u in users if bool(u["gender"]) == v.for_prince),
                           key=lambda x: x["vote_count"], reverse=True)
            lines.append(f"\n{v.icon} <b>СТАТИСТИКА ПО {v.title.upper()}АМ</b>\n")
            if group:
                for i, u in enumerate(group, 1):
                    crown = v.icon if i == 1 and u["vote_count"] > 0 else "👤"
                    lines.append(f"{i}. {crown} <b>{u['fio']}</b>: {u['vote_count']} голосов")
            else:
                lines.append(f"❌ Нет зарегистрированных {v.title.lower()}ов")
        lines.append(f"\n📊 <b>ОБЩАЯ СТАТИСТИКА:</b>\n👥 Всего участников: {len(users)}")
        await m.answer("\n".join(lines), parse_mode="HTML")

    @router.message(Command("admin_comand_reset_votes"))
    async def reset_votes(m: types.Message):
        db.reset_votes()
        await m.answer("✅ Все голоса сброшены!")

    async def _broadcast(text: str):
        for u in db.get_all_id_users():
            try:
                await bot.send_message(u["id"], text,
                                       reply_markup=main_menu(svc.voting_enabled()))
            except Exception:
                pass

    @router.message(Command("admin_comand_start_voting"))
    async def start_voting(m: types.Message):
        svc.set_voting(True)
        await m.answer("✅ Голосование началось!")
        await _broadcast("🎉 Голосование началось! Нажмите '🗳️ Проголосовать' в меню.")

    @router.message(Command("admin_comand_stop_voting"))
    async def stop_voting(m: types.Message):
        svc.set_voting(False)
        await m.answer("✅ Голосование завершено!")
        await _broadcast("⏸️ Голосование завершено!")
        await stats(m)

    return router