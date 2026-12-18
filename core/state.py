class StateStore:
    def __init__(self): self._data: dict[int, dict] = {}
    def get(self, uid): return self._data.setdefault(uid, {})
    def set(self, uid, **kw): self.get(uid).update(kw)
    def clear(self, uid): self._data.pop(uid, None)