from aiogram import Router, F, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from DataBase.mainDB import UserDB
from core.services import VotingService, VoteType, PRINCE, PRINCESS, VOTES
from core.keyboards import voting_hub, candidates_list, candidate_details

def _vote_by_key(key: str) -> VoteType:
    return PRINCE if key == "prince" else PRINCESS

def build(db: UserDB) -> Router:
    router = Router()
    svc = VotingService(db)

    async def _require_registered(c: types.CallbackQuery) -> bool:
        """Проверка регистрации для callback-хендлеров.
        Возвращает True, если пользователь зарегистрирован.
        Иначе отвечает alert'ом и возвращает False."""
        if not svc.is_registered(c.from_user.id):
            await c.answer("❌ Сначала зарегистрируйтесь! Нажмите «📝 Регистрация».",
                           show_alert=True)
            return False
        return True

    async def _hub(user_id: int, send):
        if svc.all_voted(user_id):
            u = db.get_user(user_id)
            lines = ["✅ Вы уже проголосовали за принца и принцессу!\n\n📊 Ваши голоса:"]
            for v in VOTES:
                tid = u.get(v.source)
                if tid and (t := db.get_user(int(tid))):
                    lines.append(f"{v.icon} За {v.title.lower()}: {t['fio']}")
            return await send("\n".join(lines))
        status = "\n".join(
            f"{v.icon} Голос {v.button.lower()}: "
            f"{'✅ Проголосовано' if svc.has_voted(user_id, v) else '❌ Не голосовал'}"
            for v in VOTES)
        kb = voting_hub({v: svc.has_voted(user_id, v) for v in VOTES})
        await send("Выберите за кого хотите проголосовать:\n\n" + status, kb)

    @router.message(F.text == "🗳️ Проголосовать")
    async def start(m: types.Message):
        if not svc.voting_enabled():
            return await m.answer("⏸️ Голосование ещё не началось. Ожидайте объявления!")
        if not svc.is_registered(m.from_user.id):
            return await m.answer("❌ Сначала зарегистрируйтесь!")
        await _hub(m.from_user.id, lambda t, kb=None: m.answer(t, reply_markup=kb))

    @router.callback_query(F.data == "back_to_voting_menu")
    async def back(c: types.CallbackQuery):
        if not await _require_registered(c):
            return
        await c.message.delete()
        await _hub(c.from_user.id, lambda t, kb=None: c.message.answer(t, reply_markup=kb))
        await c.answer()

    @router.callback_query(F.data.in_({"vote_prince", "vote_princess"}))
    async def list_candidates(c: types.CallbackQuery):
        if not await _require_registered(c):
            return
        vote = _vote_by_key(c.data.split("_")[1])
        if svc.has_voted(c.from_user.id, vote):
            return await c.answer(f"❌ Вы уже проголосовали за {vote.title.lower()}!", show_alert=True)
        cands = svc.candidates(c.from_user.id, vote)
        if not cands:
            return await c.answer(f"❌ Пока нет участников-{vote.title.lower()}ов!", show_alert=True)
        await c.message.delete()
        await c.message.answer(f"Выберите {vote.title.lower()} для просмотра:",
                               reply_markup=candidates_list(cands, vote))
        await c.answer()

    @router.callback_query(F.data.regexp(r"^show_(prince|princess)_\d+$"))
    async def show_details(c: types.CallbackQuery):
        if not await _require_registered(c):
            return
        _, key, uid = c.data.split("_")
        vote = _vote_by_key(key)
        target = db.get_user(int(uid))
        if not target:
            return await c.answer("❌ Пользователь не найден!", show_alert=True)
        caption = (f"{vote.icon} <b>{vote.title}: {target['fio']}</b>\n\n"
                   f"📝 <b>О себе:</b>\n{target['description']}\n\n"
                   f"❤️ Голосов: {target['vote_count']}")
        kb = candidate_details(int(uid), vote, not svc.has_voted(c.from_user.id, vote))
        await c.message.delete()
        await c.message.answer_photo(photo=target["photo_id"], caption=caption,
                                     reply_markup=kb, parse_mode="HTML")
        await c.answer()

    @router.callback_query(F.data.regexp(r"^vote_(prince|princess)_\d+$"))
    async def do_vote(c: types.CallbackQuery):
        if not await _require_registered(c):
            return
        _, key, uid = c.data.split("_")
        vote = _vote_by_key(key)
        target_id = int(uid)
        if not svc.vote(c.from_user.id, target_id, vote):
            return await c.answer("❌ Не удалось проголосовать.", show_alert=True)
        target = db.get_user(target_id)
        caption = (f"✅ Вы успешно проголосовали за {vote.title.lower()} "
                   f"<b>{target['fio']}</b>!\n\n"
                   f"{vote.icon} <b>{vote.title}: {target['fio']}</b>\n\n"
                   f"📝 <b>О себе:</b>\n{target['description']}\n\n"
                   f"❤️ Голосов: {target['vote_count']}")
        other = next(v for v in VOTES if v is not vote)
        other_key = "prince" if other.for_prince else "princess"
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=other.button, callback_data=f"vote_{other_key}")],
            [InlineKeyboardButton(text="🏠 В меню голосования",
                                  callback_data="back_to_voting_menu")],
        ])
        await c.message.edit_caption(caption=caption, reply_markup=kb, parse_mode="HTML")
        await c.answer()

    return router