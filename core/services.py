from dataclasses import dataclass
from DataBase.mainDB import UserDB

@dataclass(frozen=True)
class VoteType:
    for_prince: bool
    icon: str
    title: str
    button: str
    flag: str
    source: str
    plural: str
    accusative: str 

PRINCE   = VoteType(True,  "👑", "Принц",     "За принца",     "voted_for_prince",   "from_voice_prince",   "принцев", "принца")
PRINCESS = VoteType(False, "👸", "Принцесса", "За принцессу",  "voted_for_princess", "from_voice_princess", "принцесс", "принцессу")
VOTES = (PRINCE, PRINCESS)

class VotingService:
    def __init__(self, db: UserDB):
        self.db = db

    def is_registered(self, user_id: int) -> bool:
        u = self.db.get_user(user_id)
        return bool(u and u.get("fio"))

    def candidates(self, user_id: int, vote: VoteType) -> list[dict]:
        return self.db.get_users_for_voting(exclude_id=user_id, gender=vote.for_prince)

    def vote(self, voter_id: int, target_id: int, vote: VoteType) -> bool:
        return self.db.process_vote(voter_id, target_id, vote_for_prince=vote.for_prince)

    def has_voted(self, user_id: int, vote: VoteType) -> bool:
        return self.db.has_user_voted(user_id, vote_for_prince=vote.for_prince)

    def all_voted(self, user_id: int) -> bool:
        return all(self.has_voted(user_id, v) for v in VOTES)

    def voting_enabled(self) -> bool:
        return self.db.is_voting_enabled()

    def set_voting(self, enabled: bool) -> bool:
        return self.db.set_voting_enabled(enabled)

    def voters_of(self, target_id: int) -> list[int]:
        """Кто голосовал за target_id (по обоим флагам)."""
        rows = []
        for v in VOTES:
            self.db.cursor.execute(
                f"SELECT id FROM users WHERE {v.source} = ?", (target_id,))
            rows.extend(r[0] for r in self.db.cursor.fetchall())
        return rows