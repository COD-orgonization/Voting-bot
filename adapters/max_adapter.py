import asyncio, aiohttp
from adapters.base import BaseAdapter
from core.responses import Response, UserEvent

class MAXAdapter(BaseAdapter):
    BASE = "https://botapi.max.ru"

    def __init__(self, engine, token):
        super().__init__(engine)
        self.token = token
        self.session: aiohttp.ClientSession | None = None
        self.offset = None

    def _kb(self, r: Response):
        if not r.buttons and not r.keyboard:
            return None
        rows = []
        if r.keyboard == "main":
            rows = [[{"type": "reply", "text": "📝 Регистрация"}],
                    [{"type": "reply", "text": "🗳️ Проголосовать"}]]
        elif r.keyboard == "main_off":
            rows = [[{"type": "reply", "text": "📝 Регистрация"}]]
        elif r.keyboard == "gender":
            rows = [[{"type": "callback", "text": "👨 Мужской", "payload": "gender_male"}],
                    [{"type": "callback", "text": "👩 Женский", "payload": "gender_female"}]]
        else:
            rows = [[{"type": "callback", "text": b.text, "payload": b.action} for b in row]
                    for row in r.buttons]
        return {"type": "inline_keyboard", "payload": {"buttons": rows}}

    async def send(self, user_id: int, r: Response):
        body = {"text": r.text}
        if kb := self._kb(r): body["attachments"] = [kb]
        if r.photo: body["attachments"] = body.get("attachments", []) + [{"type": "image", "payload": {"url": r.photo}}]
        async with self.session.post(f"{self.BASE}/messages", params={"access_token": self.token, "user_id": user_id},
                                     json=body) as resp:
            await resp.text()

    async def run(self):
        self.session = aiohttp.ClientSession()
        try:
            while True:
                params = {"access_token": self.token, "timeout": 30}
                if self.offset: params["marker"] = self.offset
                async with self.session.get(f"{self.BASE}/updates", params=params) as resp:
                    data = await resp.json()
                for upd in data.get("updates", []):
                    self.offset = upd.get("marker")
                    t = upd.get("update_type")
                    if t == "message_created":
                        m = upd["message"]
                        await self.dispatch(UserEvent(m["sender"]["user_id"], text=m.get("text")))
                    elif t == "message_callback":
                        await self.dispatch(UserEvent(upd["callback"]["user_id"],
                                                      data=upd["callback"].get("payload")))
        finally:
            await self.session.close()