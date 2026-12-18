from aiogram.types import (ReplyKeyboardMarkup, KeyboardButton,
                           InlineKeyboardMarkup, InlineKeyboardButton)
from core.services import VoteType, VOTES

def main_menu(voting_enabled: bool) -> ReplyKeyboardMarkup:
    rows = [[KeyboardButton(text="📝 Регистрация")]]
    if voting_enabled:
        rows.append([KeyboardButton(text="🗳️ Проголосовать")])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)

def gender_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👨 Мужской", callback_data="gender_male")],
        [InlineKeyboardButton(text="👩 Женский", callback_data="gender_female")],
    ])

def voting_hub(has_voted: dict[VoteType, bool]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=v.button,
             callback_data=f"vote_{'prince' if v.for_prince else 'princess'}")]
            for v in VOTES if not has_voted[v]]
    return InlineKeyboardMarkup(inline_keyboard=rows)

def candidates_list(candidates: list[dict], vote: VoteType) -> InlineKeyboardMarkup:
    key = "prince" if vote.for_prince else "princess"
    rows = [[InlineKeyboardButton(
        text=f"{vote.icon} {u['fio']} (Голосов: {u['vote_count']})",
        callback_data=f"show_{key}_{u['id']}")] for u in candidates]
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_voting_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def candidate_details(target_id: int, vote: VoteType, can_vote: bool) -> InlineKeyboardMarkup:
    key = "prince" if vote.for_prince else "princess"
    rows = []
    if can_vote:
        rows.append([InlineKeyboardButton(
            text=f"✅ Проголосовать за {vote.title.lower()}",
            callback_data=f"vote_{key}_{target_id}")])
    rows.append([InlineKeyboardButton(text=f"⬅️ К списку {vote.title.lower()}ов",
                                      callback_data=f"vote_{key}")])
    rows.append([InlineKeyboardButton(text="🏠 В меню голосования",
                                      callback_data="back_to_voting_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)