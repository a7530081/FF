"""Run only the supplied Python event and inventory handlers, without a client or network."""
import json
from pathlib import Path
import sys

if not __debug__:
    raise RuntimeError("Python checks disabled")

root = Path(__file__).resolve().parents[4]
front = root / "work/original-client-run"
data = root / "data/original-client"
sys.path.insert(0, str(front))

import event_flow as events
import inventory_flow as inventory
import inventory_packets as ip

for module in (events, inventory, ip):
    if Path(module.__file__).resolve().parent != front:
        raise RuntimeError("Unexpected front source")

table = events.NpcTable.load_runtime(str(data), 138)
plans = events.QuestPlans.load(str(data / "quests/playable.json"), scenes_new=False)
shops = events.load_shops(str(data / "items/shops.json"))
job_rows = json.loads((data / "items/items.json").read_bytes())["classJobs"]
job_ids = {v["abbr"]: int(k) for k, v in job_rows.items()}
target = 4255857 | (1 << 32)
kind, npc = table.resolve_target(target)
assert kind == "npc" and npc["enpcBaseId"] == 1005180
offered = {h["shopId"] for h in npc["handlers"] if h["kind"] == "GilShop"}


def canonical(bag):
    # Primary is a per-operation marker, not an item property.
    return {k: (r["item"], r["qty"], r["cond"], r["hq"]) for k, r in bag.slots.items()}


def names(step):
    return [p[0] for p in step.packets]


class Probe:
    def __init__(self, snapshot):
        self.bag = inventory.InventoryMirror(snapshot)
        self.job = job_ids[snapshot["job"]]
        mirror = events.QuestMirror()
        mirror.level = snapshot["level"]
        assert npc in table.visible(mirror, plans)
        self.flow = events.EventFlow(table, plans, mirror, shops)
        self.ctx = inventory.CtxAllocator()
        self.count = 0
        self.pending = None

    def buy(self, shop, index):
        assert shop in offered and not self.flow.open and self.pending is None
        assert names(self.flow.on_talk(target, shop)) == ["EventStart", "EventPlay"]
        assert names(self.flow.on_scene_return(shop, 0, 0, [])) == ["EventPlay"]
        event = self.flow.on_scene_return(shop, 10, 0, [1, index, 1])
        message, = event.rules
        assert message["type"] == "shop-op" and message["op"] == "buy"
        return message

    def bought(self, result, slot):
        update = self.flow.on_rules(result)
        shop = result["shopId"]
        assert names(self.flow.on_scene_return(shop, 10, 0, [])) == ["EventFinish"]
        assert not self.flow.open
        if not result["accepted"]:
            assert names(update) == ["EventPlay"] and not result["changed"]
            return {"rejected": True}
        assert names(update) == ["UpdateInventorySlot"] * len(result["changed"]) + ["SystemLogMessage", "EventPlay"]
        self.bag.apply(result["changed"])
        assert self.bag.gil == result["gil"]
        source, = [s for s in self.bag.slots.values() if s["item"] == result["item"]]
        old = self.bag.slots.get((ip.EQUIPPED, slot), {})
        self.pending = dict(kind=ip.KIND["Exchange" if old else "Move"], ctx=0x10000010 + self.count,
                            src_container=source["c"], src_slot=source["s"], src_item=source["item"],
                            src_qty=source["qty"], dst_container=ip.EQUIPPED, dst_slot=slot,
                            dst_item=old.get("item", 0), dst_qty=old.get("qty", 0))
        return inventory.rules_message(self.pending)

    def worn(self, result):
        assert result["accepted"] and result["equippedChanged"] and result["ctx"] == self.pending["ctx"]
        messages = inventory.reply_to_result(self.pending, result, player_actor=1, ctx_alloc=self.ctx,
                                             class_job=self.job)
        assert [p[0] for p in messages][-3:] == ["InventoryActionAck", "ModelEquip", "ActorControlSelf"]
        assert messages[-1][2] == ip.actor_control_self(ip.ACS_SET_ITEM_LEVEL, result["itemLevel"])
        self.bag.apply(result["changed"], result["itemLevel"])
        equipped = self.bag.slots[(ip.EQUIPPED, self.pending["dst_slot"])]
        assert equipped["item"] == self.pending["src_item"]
        self.count += 1
        self.pending = None
        return {"worn": equipped["item"]}

    def finish(self, snapshot):
        assert self.pending is None and not self.flow.open
        saved = inventory.InventoryMirror(snapshot)
        assert canonical(saved) == canonical(self.bag)
        assert (saved.gil, saved.item_level) == (self.bag.gil, self.bag.item_level)
        return {"paired": self.count}


probe = None
for line in sys.stdin:
    request = json.loads(line)
    op, body = request["op"], request["body"]
    if op == "start" and probe is None:
        probe = Probe(body)
        response = {"merchant": npc["enpcBaseId"]}
    elif op == "buy":
        response = probe.buy(**body)
    elif op == "bought":
        response = probe.bought(**body)
    elif op == "worn":
        response = probe.worn(body)
    elif op == "finish":
        response = probe.finish(body)
        probe = None
    else:
        raise ValueError("Unexpected test request")
    print(json.dumps(response, separators=(",", ":")), flush=True)
