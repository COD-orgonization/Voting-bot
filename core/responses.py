from dataclasses import dataclass, field
from typing import Any

@dataclass
class Button:
    text: str
    action: str                 # callback-данные или "text:<команда>"
    url: str | None = None

@dataclass
class Response:
    text: str = ""
    photo: str | None = None
    buttons: list[list[Button]] = field(default_factory=list)
    edit: bool = False          # редактировать текущее сообщение вместо нового
    alert: bool = False         # показать всплывающее уведомление
    keyboard: str | None = None # "main" | "gender" | None — reply-клавиатура

@dataclass
class UserEvent:
    user_id: int
    text: str | None = None      # обычное сообщение
    data: str | None = None      # callback-данные
    photo: str | None = None     # file_id/URL фото (для регистрации)
    username: str = ""