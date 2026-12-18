from dataclasses import dataclass, field
from typing import Any

@dataclass(frozen=True)
class VoteType:
    for_prince: bool
    icon: str
    title: str
    button: str
    flag: str
    source: str

PRINCE   = VoteType(True,  "👑", "Принц",    "За принца",    "voted_for_prince",   "from_voice_prince")
PRINCESS = VoteType(False, "👸", "Принцесса","За принцессу", "voted_for_princess", "from_voice_princess")
VOTES = (PRINCE, PRINCESS)

def vote_by_key(key: str) -> VoteType:
    return PRINCE if key == "prince" else PRINCESS