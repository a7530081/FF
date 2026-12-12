"""Replay route announcements and host-confirmed destructions against native route references."""
from gates import shooting


class AirForceReplay:
    def __init__(self, catalog, cfc, *, enabled=False):
        if not enabled or str(cfc) not in catalog["routes"]:
            raise ValueError("route unavailable")
        self.route = catalog["routes"][str(cfc)]
        self.steps = self.route["steps"]
        self.targets = {int(key): row["type"] for key, row in catalog["targets"].items()}
        self.scores = {int(key): row["score"] for key, row in catalog["types"].items()}
        self.cursor = 0
        self.bonus = False
        self.destroyed = set()

    def advance(self, sequence, destroyed=()):
        if type(sequence) is not int or sequence != self.cursor or sequence >= len(self.steps):
            raise ValueError("invalid replay position")
        step = self.steps[sequence]
        events = tuple(destroyed)
        if any(type(key) is not int for key in events) or set(events) - set(step.get("candidates", [])):
            raise ValueError("destruction requires a scheduled candidate at this replay position")
        if step.get("text") in (100, 101):
            self.bonus = step["text"] == 100
        self.destroyed.update(events)
        self.cursor += 1

    def result(self):
        if self.cursor != len(self.steps) or self.bonus:
            raise ValueError("route incomplete")
        return {"cfc": self.route["cfc"], "destroyed": len(self.destroyed),
                "baseScore": shooting(self.destroyed, self.targets, self.scores),
                "liveScore": None, "mgp": None}
