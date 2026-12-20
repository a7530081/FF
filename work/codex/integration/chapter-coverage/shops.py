"""Read-only GilShop replay, mounted chapters-batch + systems.

Only client event inputs and a negative host reply are synthesized. A direct
766 for an attached GilShop tests dispatch, not which menus the client shows.
A second handler on the NPC is not evidence of a nested EventStart.
"""
from collections import Counter, defaultdict
from copy import deepcopy
import json
import os
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ambient import BASELINE, BASELINE_SHA, arguments, gated_trial, profile
from coverage import DATA, ROOT, check, directory, maps, read, sha


def replay(flow, npc, link):
    """Open the exact layout and shop, select a stock row, refuse and close."""
    import event_packets as ep
    hid = link["handlerId"]
    target = ep.game_object_id(npc["instanceId"], 1)
    resolved = flow.table.resolve_target(target)
    check(resolved and resolved[0] == "npc" and resolved[1] is npc, "ambiguous target")
    check(ep.handler_kind(hid) == "GilShop" and hid == link["shopId"]
          and any(h is link for h in npc["handlers"]), "unbound shop")
    shop = flow.shops[hid]
    check(len(shop["items"]) == link["itemCount"] > 0 and not flow.open, "stock/session")
    before = deepcopy(vars(flow.mirror))

    def scene(step, number, params, start=False):
        expected = ["EventStart", "EventPlay"] if start else ["EventPlay"]
        check(step and not step.rules and not step.travel and not step.finished
              and [p[0] for p in step.packets] == expected and set(flow.open) == {hid},
              "unexpected scene or session")
        ctx = flow.open[hid].ctx
        check(ctx["npc"] is npc and ctx["shop"] is shop, "shop/placement mismatch")
        if start:
            _, opcode, payload = step.packets[0]
            row = ep.decode_event_start(payload)
            check(opcode == ep.EVENT_START and row["target"] == target
                  and (row["handler"], row["type"], row["arg"]) == (hid, 1, 0), "start")
        _, opcode, payload = step.packets[-1]
        row = ep.decode_event_play(payload)
        check(opcode == ep.EVENT_PLAY[0][1] and row["target"] == target and row["handler"] == hid
              and row["scene"] == number and row["flags"] == (0x2001 if number else 0)
              and row["params"] == params, "scene contents")

    def client(opcode, number, params=()):
        payload = ep.encode_client(opcode, (hid, number, int(opcode == 335), list(params)))
        return flow.on_client(opcode, payload)

    scene(flow.on_client(766, struct.pack("<QII", target, hid, 0)), 0, [], start=True)
    scene(client(710, 0), 10, [0])
    # Last index also exercises nonzero selection in multi-item shops.
    index = len(shop["items"]) - 1
    item = shop["items"][index]["item"]
    step = client(335, 10, [1, index, 1])
    check(step and len(step.rules) == 1 and not step.packets and not step.travel
          and not step.finished and set(flow.open) == {hid}, "selection side effects")
    req, = step.rules
    check(item > 0 and req["ctx"] > 0 and req == dict(type="shop-op", op="buy", shopId=hid,
          index=index, item=item, qty=1, via="yield", ctx=req["ctx"]), "wrong item or request")
    # Never submit to a host. Refusal must return the same shop without loot or success logs.
    scene(flow.on_rules(dict(type="shop-result", ctx=req["ctx"], op="buy", accepted=False,
                             reason="not-enough-gil", shopId=hid, item=item, qty=1,
                             total=0, changed=[], gil=0, buyback=[])), 10, [0, 100])
    end = client(710, 10)
    check(end and not end.rules and not end.travel and end.finished == [hid] and not flow.open
          and len(end.packets) == 1 and not flow.buyback and vars(flow.mirror) == before, "close")
    name, opcode, payload = end.packets[0]
    check((name, opcode) == ("EventFinish", ep.EVENT_FINISH)
          and struct.unpack_from("<IBBxxI", payload) == (hid, 1, 1, 0), "finish")


def territory(zone, plans, scenes, shops):
    import event_flow as ev
    count = Counter(maps=1)
    root = str(ROOT / DATA)
    enabled = ev.NpcTable.runtime_path(root, zone)
    path = ROOT / DATA / f"npcs/{zone}.json"
    if not enabled:
        count["disabledMaps"] = 1
        check(not any(h["kind"] == "GilShop" and h["handlerId"] in shops
                      for n in json.loads(read(DATA / f"npcs/{zone}.json"))["npcs"]
                      for h in n["handlers"]), f"{zone}: disabled table has stocked shops")
        return count
    check(Path(enabled).resolve() == path, f"{zone}: unexpected placement table")
    table = ev.NpcTable.load_runtime(root, zone)
    check(table.territory == zone, "wrong territory")
    empty = ev.QuestMirror()
    visible = {id(n) for n in table.visible(empty, plans)}
    seen = set()
    for npc in table.npcs:
        links = [h for h in npc["handlers"] if h["kind"] == "GilShop" and h["handlerId"] in shops]
        if not links:
            continue
        key = zone, npc["enpcBaseId"], npc["instanceId"]
        check(key not in seen and 0 < key[2] <= 0xffffffff
              and len({h["handlerId"] for h in links}) == len(links), f"duplicate placement/link {key}")
        seen.add(key)
        count["planned"] += 1
        count["multiple"] += len(links) > 1
        mirror, reason = empty, None
        if id(npc) not in visible:
            reason = npc["spawn"]["policy"]
            if reason == "quest-gated":
                trial, why = gated_trial(table, npc, plans, scenes)
                if trial:
                    mirror, reason = trial.mirror, None
                else:
                    reason = why
        # A position counts only once. Prefer any visible, unconditioned shop.
        if reason:
            count["hidden"] += 1
            count[reason] += 1
            print("hidden", *key, reason)
        elif mirror is not empty or all(h.get("questGate") for h in links):
            count["conditional"] += 1
            count["spawnTrial" if mirror is not empty else "gateOnly"] += 1
        else:
            count["fresh"] += 1
        for link in links:
            state = mirror
            gate = link.get("questGate")
            if gate:
                # Data hint only. The replay cannot establish client menu eligibility.
                state = deepcopy(mirror)
                state.completed.add(gate)
                check(any(n is npc for n in table.visible(state, plans)), "hidden after shop gate")
                count["gateLinks"] += 1
            flow = ev.EventFlow(table, plans, state, shops, scene_docs=scenes,
                                shop_reply=os.environ.get("OF_SHOP_REPLY", "play"))
            try:
                replay(flow, npc, link)
            except (KeyError, TypeError, ValueError, struct.error) as error:
                raise ValueError(f"{key}/{link['handlerId']}: {error}") from error
            count["links"] += 1
            if reason:
                count["dispatchOnlyLinks"] += 1
        if not reason:
            count["direct"] += 1
    count["shopMaps"] = int(bool(count["planned"]))
    count["visibleMaps"] = int(bool(count["direct"]))
    return count


def audit(baseline=BASELINE, digest=BASELINE_SHA):
    raw = read(directory(baseline) / "baseline.json")
    check(sha(raw) == digest.lower(), "unexpected mounted map receipt")
    doc = json.loads(raw)
    zones = maps(doc["served"])
    ids = {r["id"] for r in doc["rows"]}
    check(doc["schema"] == 1 and len(ids) == len(doc["rows"]) == 723
          and len(zones) == len(doc["served"]) == 105, "incomplete receipt")
    with profile(doc):
        import event_flow as ev
        import msq_runtime
        import quest_trial
        import station_flow
        check(msq_runtime.INDEX_SHA256 == doc["catalogHash"], "different batch catalog")
        plans = ev.QuestPlans.load(ROOT / DATA / "quests/playable.json")
        quest_trial.apply(plans)
        check(set(plans.msq_runtime.routes) == ids, "different quest set")
        if station_flow.any_on():
            station_flow.apply(plans, ev.served_capabilities())
        scenes = quest_trial.scene_docs(ev.sf.SceneDocs(str(ROOT / DATA / "quests/scenes")))
        shops = ev.load_shops(ROOT / DATA / "items/shops.json")
        return {z: (era, territory(z, plans, scenes, shops)) for z, era in zones.items()}


def report(rows, baseline):
    counts = defaultdict(Counter)
    total = Counter()
    for era, count in rows.values():
        counts[era].update(count)
        total.update(count)
    print(baseline, "chapters-batch + systems")
    print("直接入口只驗可見 NPC 的 GilShop 事件。多店不代表巢狀，未重播巢狀選單。")
    print("條件位置用合成前置或任務完成旗標。隱藏位置僅注入處理器，不計入直接入口。")
    print("每個入口選最後一列，模擬拒絕並關閉。未驗主機、購買、客戶端顯示或任務資格。")
    fields = ("maps disabledMaps shopMaps visibleMaps planned fresh conditional direct hidden decor noPlan "
              "spawnTrial gateOnly multiple links gateLinks dispatchOnlyLinks").split()
    print("era", *fields)
    for era, count in [*sorted(counts.items()), ("all", total)]:
        print(era, *(count[k] for k in fields))
    check(total["planned"] == 265 and total["links"] == 995, "shop inventory changed")
    check(total["fresh"] + total["conditional"] == total["direct"]
          and total["direct"] + total["hidden"] == total["planned"], "inconsistent coverage")
    check(total["visibleMaps"] == total["shopMaps"] == 65 and total["fresh"] >= 242
          and total["direct"] >= 259 and total["dispatchOnlyLinks"] <= 6, "shop visibility regressed")


def verify_purchases(baseline, digest, run, expected):
    """Use only saved evidence. No menu replay or host load."""
    def doc(name, key, token):
        raw = read(directory(name) / key)
        check(sha(raw) == token.lower(), f"stale {key}")
        return json.loads(raw)

    mounted = doc(baseline, "baseline.json", digest)
    sales = doc(run, "shops.json", expected)
    check(all(sales[k] == mounted[k] for k in ("stage", "release", "modules", "profileHash"))
          and sales["liveClient"] is False and sales["synthetic"] is True
          and sales["menuSelection"] == "last", "mixed purchase receipts")
    menu = json.loads(read(DATA / "items/shops.json"))["shops"]
    stock = {s["shop"]: s for s in menu if s["items"]}
    check(len(stock) == sum(bool(s["items"]) for s in menu), "duplicate catalogue id")
    positions, links, mounted_ids = set(), 0, set()
    for zone in maps(mounted["served"]):
        data = json.loads(read(DATA / f"npcs/{zone}.json"))
        check(data["territory"] == zone, "mismatched NPC map")
        for n in data["npcs"]:
            for h in n["handlers"]:
                k = h["handlerId"]
                if h["kind"] == "GilShop" and k in stock:
                    check(k == h["shopId"] and h["itemCount"] == len(stock[k]["items"]), "stale NPC menu")
                    positions.add((zone, n["enpcBaseId"], n["instanceId"]))
                    links += 1
                    mounted_ids.add(k)
    offers = sales["offers"]
    check({o["shop"] for o in offers} == mounted_ids and len(offers) == len(mounted_ids) > 0
          and sales["links"] == links and sales["positions"] == len(positions)
          and sales["maps"] == len({z for z, _, _ in positions}), "shop scope differs")
    for o in offers:
        shop = stock[o["shop"]]
        row = shop["items"][-1]
        check(o["index"] == len(shop["items"]) - 1 and o["item"] == row["item"]
              and o["price"] == row["price"] > 0 and o.get("gate") == shop.get("questGate"),
              "menu selection differs from purchase")
    check(sales["total"] == sum(o["price"] for o in offers)
          and sales["checkedLines"] == sum(len(stock[k]["items"]) for k in mounted_ids)
          and sales["baskets"] == sales["staleRejected"] == (len(offers) + 31) // 32, "shop totals")
    print(sales["release"], "positions", len(positions), "links", links, "paid", len(offers),
          "staleRejected", sales["staleRejected"], "synthetic shoppers, no client")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--receipts-only":
        check(len(sys.argv) >= 4, "supply purchase run and SHA-256")
        args = arguments(sys.argv[4:], scoped=False)
        check(not args.gated_only, "purchase scope includes all placements")
        verify_purchases(args.baseline, args.digest, sys.argv[2], sys.argv[3])
    else:
        args = arguments(scoped=False)
        check(not args.gated_only, "shop replay includes both fresh and conditional placements")
        report(audit(args.baseline, args.digest), args.baseline)
