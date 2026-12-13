"""E27 c5-sys-achievements: single-player achievement book (pure rules, default OFF, no I/O except loading the table).

Replaces Codex solo-round1 AchievementBook (see lane STATUS.md). One authoritative rule set:
  - thresholds/links come from achievements.json (built from the TC Achievement sheet), never guessed;
  - an event carries a unique eventId; replaying the same eventId changes nothing (within the dedup window);
  - completion is automatic when the rule holds (points + title unlock); the Item reward is only RECORDED as pending
    (its delivery path is OPEN), nothing is granted here;
  - only armed rules (rule.armed) are evaluated; every other row stays closed.
Nothing in the host or client reads this module until the integrator wires it (HOOKS.md). Disabled book = no-op.
"""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data" / "original-client" / "e27-sys-achievements" / "achievements.json"
DEDUP_WINDOW = 4096   # remembered eventIds; older ids can no longer be recognised as replays (owner decision, see STATUS)


def load_table(path=None):
    d = json.load(open(path or DATA, encoding="utf8"))
    return {a["id"]: a for a in d["achievements"]}


class AchievementBook:
    def __init__(self, table, enabled=False):
        self.table = table
        self.enabled = enabled is True
        self.counters = {}      # counter id -> count
        self.levels = {}        # ClassJob id -> highest level seen
        self.quests = set()     # completed quest ids
        self.duties = set()     # cleared InstanceContent rows
        self.done = {}          # achievement id -> {"eventId": ...}
        self.points = 0
        self.titles = set()     # unlocked Title row ids
        self.equipped = None    # Title row id or None
        self.pending_items = {} # achievement id -> Item row id (delivery OPEN)
        self._seen = []         # dedup ring
        self._seen_set = set()
        self._armed = [a for a in table.values() if a["rule"] and a["rule"]["armed"]]

    # ---- events -------------------------------------------------------------------------------------------
    def apply(self, event):
        """event: {"eventId": str, "kind": "kill"|"quest-complete"|"classjob-level"|"duty-clear", ...}.
        Returns the list of newly completed achievement rows (empty when disabled, replayed or nothing completes)."""
        if not self.enabled:
            return []
        eid = event.get("eventId")
        if not eid or eid in self._seen_set:
            return []
        kind = event.get("kind")
        if kind == "kill":
            self.counters[11] = self.counters.get(11, 0) + 1
        elif kind == "quest-complete":
            self.quests.add(int(event["quest"]))
        elif kind == "classjob-level":
            cj, lv = int(event["classJob"]), int(event["level"])
            self.levels[cj] = max(self.levels.get(cj, 0), lv)
        elif kind == "duty-clear":
            self.duties.add(int(event["instanceContent"]))
        else:
            return []
        self._remember(eid)
        return self._evaluate(eid)

    def _remember(self, eid):
        self._seen.append(eid)
        self._seen_set.add(eid)
        if len(self._seen) > DEDUP_WINDOW:
            self._seen_set.discard(self._seen.pop(0))

    def _holds(self, a):
        r = a["rule"]
        k = r["rule"]
        if k == "quest-complete":
            return r["quest"] in self.quests
        if k == "quest-any":
            return any(q in self.quests for q in r["quests"])
        if k == "classjob-level":
            return self.levels.get(r["classJob"], 0) >= r["level"]
        if k == "counter":
            return self.counters.get(r["counter"], 0) >= r["threshold"]
        if k == "duty-clear":
            return r["instanceContent"] in self.duties
        if k == "all-achievements":
            return all(x in self.done for x in r["achievements"])
        return False

    def _evaluate(self, eid):
        fresh = []
        changed = True
        while changed:   # type 2 rules may depend on achievements completed in this same pass
            changed = False
            for a in self._armed:
                if a["id"] in self.done or not self._holds(a):
                    continue
                self.done[a["id"]] = {"eventId": eid}
                self.points += a["points"]
                if a["titleId"]:
                    self.titles.add(a["titleId"])
                if a["item"]:
                    self.pending_items[a["id"]] = a["item"]
                fresh.append(a)
                changed = True
        return fresh

    # ---- titles / items -------------------------------------------------------------------------------------
    def equip_title(self, title_id):
        if not self.enabled:
            raise ValueError("achievements disabled")
        if title_id is not None and title_id not in self.titles:
            raise ValueError("unearned title")
        self.equipped = title_id

    def mark_item_delivered(self, achievement_id):
        return self.pending_items.pop(achievement_id, None) if self.enabled else None

    # ---- persistence ----------------------------------------------------------------------------------------
    def to_json(self):
        return {"v": 1, "counters": {str(k): v for k, v in self.counters.items()},
                "levels": {str(k): v for k, v in self.levels.items()}, "quests": sorted(self.quests),
                "duties": sorted(self.duties), "done": {str(k): v for k, v in self.done.items()},
                "points": self.points, "titles": sorted(self.titles), "equipped": self.equipped,
                "pendingItems": {str(k): v for k, v in self.pending_items.items()}, "seen": self._seen[-DEDUP_WINDOW:]}

    @classmethod
    def from_json(cls, table, d, enabled=False):
        b = cls(table, enabled)
        b.counters = {int(k): v for k, v in d["counters"].items()}
        b.levels = {int(k): v for k, v in d["levels"].items()}
        b.quests, b.duties = set(d["quests"]), set(d["duties"])
        b.done = {int(k): v for k, v in d["done"].items()}
        b.points, b.titles, b.equipped = d["points"], set(d["titles"]), d["equipped"]
        b.pending_items = {int(k): v for k, v in d["pendingItems"].items()}
        for e in d["seen"]:
            b._remember(e)
        return b
