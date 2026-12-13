"""E27 c5-sys-retainers: inert venture (探索委託) rules for the player's own retainers.

Default OFF: every entry point raises PermissionError unless OF_E27_RETAINERS == "1". Nothing imports this module
until HOOKS.md is applied, and HOOKS.md applies nothing yet (no client packet for retainers is documented).
Single player: the owner is the player's own character id; there is no market, trade or other-player access.

Derived from Codex work/codex/systems/solo-round2/retainers/rules.patch (clue data), changed as recorded in
work/e27/lanes/c5-sys-retainers/STATUS.md:
  - class eligibility comes from the ClassJobCategory row (local sheet), not from a host-supplied set;
  - only catalogue openTasks are offered (random ventures and rows with unresolved columns stay closed);
  - duration is the row's MaxTimemin (no shorter host value); Experience is reported, never applied;
  - the reward quantity tier stays a REQUIRED host input (0..4); inferred_tier() is a labelled INFERRED helper only;
  - bag capacity is a host predicate fits(item, qty), never an item count;
  - retainer stock deposit/withdraw is NOT here (retainer containers 10000.. have no documented packet flow).
The rules emit operations on the player's bag (debit/credit item ids); they never name a container and never build a
packet. The host applies them through its existing player inventory path, bag containers 0..3 only.
"""
import json
import os
from pathlib import Path

SWITCH = "OF_E27_RETAINERS"
CATALOG = Path(__file__).resolve().parents[2] / "data" / "original-client" / "e27-sys-retainers" / "ventures.json"
TIERS = range(5)


def on():
    return os.environ.get(SWITCH) == "1"


def _gate():
    if not on():
        raise PermissionError(SWITCH + " is off")


def _int(v, name, lo=0):
    if type(v) is not int or v < lo:
        raise ValueError("bad " + name)
    return v


class Catalog:
    def __init__(self, path=CATALOG):
        with open(path, encoding="utf8") as f:
            doc = json.load(f)
        if doc.get("schema") != "e27-sys-retainers/1/ventures":
            raise ValueError("catalogue schema")
        tc = doc["columns"]["RetainerTask"]
        self.tasks = {r[0]: dict(zip(tc, r[1:])) for r in doc["tasks"]}
        nc = doc["columns"]["RetainerTaskNormal"]
        self.normal = {r[0]: dict(zip(nc, r[1:])) for r in doc["normal"]}
        self.parameter = {r[0]: r[1:] for r in doc["parameter"]}
        self.categories = {int(k): set(v["classJobs"]) for k, v in doc["categories"].items()}
        self.open = frozenset(doc["openTasks"])
        self.items = {int(k): v for k, v in doc["items"].items()}
        self.venture_item = doc["ventureItem"]["id"]


class Retainer:
    """The host owns persistence: it builds this from its own roster store and saves it in the same transaction as
    the bag operations returned below."""
    __slots__ = ("rid", "owner", "class_job", "level", "active", "serial")

    def __init__(self, rid, owner, class_job, level, active=None, serial=0):
        self.rid, self.owner = _int(rid, "rid", 1), owner
        self.class_job, self.level = _int(class_job, "class_job", 1), _int(level, "level", 1)
        self.active, self.serial = active, _int(serial, "serial")  # active = (task, due_epoch_s, serial)


class Ventures:
    def __init__(self, catalog):
        _gate()
        self.cat = catalog

    def _own(self, actor, ret):
        _gate()
        if type(ret) is not Retainer or actor is None or actor != ret.owner:
            raise PermissionError("retainer owner")

    def offered(self, actor, ret):
        """Open task ids this retainer may take right now (class, level). Item level / gathering are checked at send."""
        self._own(actor, ret)
        out = []
        for tid in sorted(self.cat.open):
            t = self.cat.tasks[tid]
            if ret.class_job in self.cat.categories.get(t["ClassJobCategory"], ()) and ret.level >= t["RetainerLevel"]:
                out.append(tid)
        return out

    def send(self, actor, ret, task_id, now, tokens, item_level, gathering):
        """-> (ops, due). ops = [("debit", item, qty)] for the host's player bag. Raises on any refusal."""
        self._own(actor, ret)
        _int(task_id, "task", 1)
        for v, n in ((now, "now"), (tokens, "tokens"), (item_level, "item_level"), (gathering, "gathering")):
            _int(v, n)
        if ret.active is not None:
            raise ValueError("venture already active")
        if task_id not in self.cat.open:
            raise ValueError("task closed")
        t = self.cat.tasks[task_id]
        if ret.class_job not in self.cat.categories.get(t["ClassJobCategory"], ()):
            raise ValueError("class")
        if ret.level < t["RetainerLevel"] or item_level < t["RequiredItemLevel"] or gathering < t["RequiredGathering"]:
            raise ValueError("requirement")
        if tokens < t["VentureCost"]:
            raise ValueError("venture cost")
        due = now + 60 * t["MaxTimemin"]
        ret.serial += 1
        ret.active = (task_id, due, ret.serial)
        ops = [("debit", self.cat.venture_item, t["VentureCost"])] if t["VentureCost"] else []
        return ops, due

    def collect(self, actor, ret, now, tier, fits, serial):
        """-> (ops, experience). tier: REQUIRED host input 0..4. fits(item, qty) -> bool is the host's bag check.
        serial must equal the active venture's serial, so a replayed request after success is refused."""
        self._own(actor, ret)
        _int(now, "now")
        _int(serial, "serial", 1)
        if type(tier) is not int or tier not in TIERS:
            raise ValueError("tier")
        if ret.active is None or ret.active[2] != serial:
            raise ValueError("no such venture")
        task_id, due, _ = ret.active
        if now < due:
            raise ValueError("not finished")
        t = self.cat.tasks[task_id]
        n = self.cat.normal[t["Task"]]
        item, qty = n["Item"], n["Quantity[%d]" % tier]
        if item <= 0 or qty <= 0:
            raise ValueError("reward")
        if fits(item, qty) is not True:
            raise ValueError("bag full")
        ret.active = None
        return [("credit", item, qty)], t["Experience"]


def inferred_tier(catalog, task_id, stat):
    """INFERRED helper, not used by collect(): number of RetainerTaskParameter thresholds met for the task's class
    family (34 -> ItemLevelDoW, 17/18 -> PerceptionDoL, 19 -> PerceptionFSH). The mapping is a community schema
    reading; the live tier rule is OPEN."""
    _gate()
    t = catalog.tasks[task_id]
    p = catalog.parameter[t["RetainerTaskParameter"]]
    base = {34: 0, 17: 4, 18: 4, 19: 8}.get(t["ClassJobCategory"])
    if base is None:
        raise ValueError("no parameter family")
    return sum(1 for th in p[base:base + 4] if stat >= th)
