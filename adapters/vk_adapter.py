import asyncio
from vk_api import VkApi
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from vk_api.keyboard import VkKeyboard, VkKeyboardColor
from adapters.base import BaseAdapter
from core.responses import Response, UserEvent

class VKAdapter(BaseAdapter):
    def __init__(self, engine, token, group_id):
        super().__init__(engine)
        self.vk_api = VkApi(token=token)
        self.vk = self.vk_api.get_api()
        self.group_id = group_id
        self.lp = VkBotLongPoll(self.vk_api, group_id)

    def _kb(self, r: Response):
        if not r.buttons and not r.keyboard:
            return None
        k = VkKeyboard(one_time=False)
        if r.keyboard == "main":
            k.add_button("📝 Регистрация"); k.add_line(); k.add_button("🗳️ Проголосовать")
        elif r.keyboard == "main_off":
            k.add_button("📝 Регистрация")
        elif r.keyboard == "gender":
            k.add_button("👨 Мужской", color=VkKeyboardColor.PRIMARY, payload={"data": "gender_male"})
            k.add_line()
            k.add_button("👩 Женский", color=VkKeyboardColor.PRIMARY, payload={"data": "gender_female"})
        else:
            for row in r.buttons:
                for i, b in enumerate(row):
                    k.add_button(b.text, payload={"data": b.action})
                k.add_line()
        return k.get_keyboard()

    async def send(self, user_id: int, r: Response):
        kb = self._kb(r)
        attach = None
        if r.photo:
            # в ВК photo_id должен быть уже загруженным (attach); упрощённо — пропускаем
            attach = r.photo
        self.vk.messages.send(user_id=user_id, message=r.text.replace("<b>", "").replace("</b>", ""),
                              keyboard=kb, attachment=attach,
                              random_id=0)

    async def run(self):
        loop = asyncio.get_running_loop()
        while True:
            for ev in await loop.run_in_executor(None, self.lp.check):
                if ev.type == VkBotEventType.MESSAGE_NEW:
                    msg = ev.object.message
                    txt = msg.get("text", "")
                    await self.dispatch(UserEvent(msg["from_id"], text=txt))
                elif ev.type == VkBotEventType.MESSAGE_EVENT:
                    payload = ev.object.payload
                    uid = ev.object.user_id
                    await self.dispatch(UserEvent(uid, data=payload.get("data")))
            await asyncio.sleep(0.1)