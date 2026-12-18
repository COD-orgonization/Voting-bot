from abc import ABC, abstractmethod
from core.engine import BotEngine
from core.responses import Response, UserEvent

class BaseAdapter(ABC):
    """Контракт транспорта. Потомок реализует only send/poll."""
    def __init__(self, engine: BotEngine):
        self.engine = engine

    @abstractmethod
    async def send(self, user_id: int, r: Response) -> None:
        """Отрисовать Response (с учётом edit/photo/keyboard)."""
        ...

    @abstractmethod
    async def run(self) -> None:
        """Запустить получение апдейтов и дергать self.engine.handle(event)."""
        ...

    async def dispatch(self, ev: UserEvent) -> None:
        for r in self.engine.handle(ev):
            await self.send(ev.user_id, r)