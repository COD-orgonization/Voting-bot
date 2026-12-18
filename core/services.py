from DataBase.mainDB import UserDB
from core.entities import VoteType, VOTES

class VotingService:
    def __init__(self, db: UserDB):
        self.db = db

    def is_registered(self, uid): return bool((u := self.db.get_user(uid)) and u.get("fio"))
    def candidates(self, uid, v: VoteType): return self.db.get_users_for_voting(exclude_id=uid, gender=v.for_prince)
    def vote(self, uid, tid, v: VoteType): return self.db.process_vote(uid, tid, vote_for_prince=v.for_prince)
    def has_voted(self, uid, v: VoteType): return self.db.has_user_voted(uid, vote_for_prince=v.for_prince)
    def all_voted(self, uid): return all(self.has_voted(uid, v) for v in VOTES)
    def voting_enabled(self): return self.db.is_voting_enabled()
    def set_voting(self, on): return self.db.set_voting_enabled(on)

    def voters_of(self, target_id: int) -> list[int]:
        rows = []
        for v in VOTES:
            self.db.cursor.execute(f"SELECT id FROM users WHERE {v.source} = ?", (target_id,))
            rows.extend(r[0] for r in self.db.cursor.fetchall())
        return rows