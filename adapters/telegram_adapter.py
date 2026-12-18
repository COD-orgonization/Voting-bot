from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import (InlineKeyboardMarkup, InlineKeyboardButton,
                           ReplyKeyboardMarkup, KeyboardButton)
from adapters.base import BaseAdapter
from core.responses import Response, UserEvent

class TelegramAdapter(BaseAdapter):
    def __init__(self, engine, token):
        super().__init__(engine)
        self.bot = Bot(token=token); self.dp = Dispatcher()
        self._wire()

    def _kb(self, r: Response):
        if r.keyboard == "main":
            return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📝 Регистрация")],
                [KeyboardButton(text="🗳️ Проголосовать")]], resize_keyboard=True)
        if r.keyboard == "main_off":
            return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📝 Регистрация")]], resize_keyboard=True)
        if r.keyboard == "gender":
            return InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="👨 Мужской", callback_data="gender_male")],
                [InlineKeyboardButton(text="👩 Женский", callback_data="gender_female")]])
        if r.buttons:
            return InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=b.text, callback_data=b.action, url=b.url) for b in row]
                for row in r.buttons])
        return None

    async def send(self, user_id: int, r: Response):
        kb = self._kb(r)
        if r.photo:
            await self.bot.send_photo(user_id, r.photo, caption=r.text,
                                      reply_markup=kb, parse_mode="HTML")
        else:
            await self.bot.send_message(user_id, r.text, reply_markup=kb, parse_mode="HTML")

    def _wire(self):
        @self.dp.message(Command("start"))
        async def _start(m: types.Message):
            await self.dispatch(UserEvent(m.from_user.id, text="/start"))

        @self.dp.message()
        async def _msg(m: types.Message):
            await self.dispatch(UserEvent(m.from_user.id, text=m.text,
                                          photo=m.photo[-1].file_id if m.photo else None))

        @self.dp.callback_query()
        async def _cb(c: types.CallbackQuery):
            await c.answer()
            await self.dispatch(UserEvent(c.from_user.id, data=c.data))

    async def run(self):
        await self.dp.start_polling(self.bot)