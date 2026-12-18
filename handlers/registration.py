from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from DataBase.mainDB import UserDB
from core.keyboards import gender_menu

class Reg(StatesGroup):
    fio = State(); description = State(); gender = State(); photo = State()

def build(db: UserDB) -> Router:
    router = Router()

    @router.message(F.text == "📝 Регистрация")
    async def start(m: types.Message, state: FSMContext):
        await state.clear()
        u = db.get_user(m.from_user.id)
        if u and u.get("fio"):
            return await m.answer(f"✅ Вы уже зарегистрированы как: {u['fio']}")
        await m.answer("Введите ваше ФИО:")
        await state.set_state(Reg.fio)

    @router.message(Reg.fio)
    async def fio(m: types.Message, state: FSMContext):
        await state.update_data(fio=m.text)
        await m.answer("Введите описание о себе:")
        await state.set_state(Reg.description)

    @router.message(Reg.description)
    async def desc(m: types.Message, state: FSMContext):
        await state.update_data(description=m.text)
        await m.answer("Выберите ваш пол:", reply_markup=gender_menu())
        await state.set_state(Reg.gender)

    @router.callback_query(Reg.gender, F.data.startswith("gender_"))
    async def gender(c: types.CallbackQuery, state: FSMContext):
        await state.update_data(gender=c.data.endswith("male"))
        await c.message.edit_text("Отправьте вашу фотографию:")
        await state.set_state(Reg.photo)
        await c.answer()

    @router.message(Reg.photo)
    async def photo(m: types.Message, state: FSMContext):
        if not m.photo:
            return await m.answer("Пожалуйста, отправьте фотографию!")
        data = await state.get_data()
        await state.clear()
        ok = db.update_user(m.from_user.id,
                            fio=data.get("fio"),
                            description=data.get("description", ""),
                            gender=data.get("gender", True),
                            photo_id=m.photo[-1].file_id)
        await m.answer("✅ Регистрация завершена!" if ok else "❌ Ошибка при регистрации.")

    return router