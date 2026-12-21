"""Offline ambient conversations on the mounted chapters-batch territories.

Run with -I -S -B -X utf8. Only a layout click and the return of the actual
scene emitted by EventFlow stand in for the client. --gated-only selects
previously hidden quest placements, using offer prerequisites and declining
any matching quest invitation. No server, saved character or live UI.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
import json
import os
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from coverage import DATA, ROOT, check, directory, maps, read, sha

FRONT = ROOT / "work/original-client-run"
sys.path.insert(0, str(FRONT))
BASELINE = "msq-host-fc73e63d3a964a4685b54d4fa903f25b"
BASELINE_SHA = "9cb5045154b701f471a5b35c8072ded653460ef12fb5cddb48f3e6b9f8e46fdd"
TALKS = ("DefaultTalk", "SwitchTalk")


@contextmanager
def profile(doc):
    """Use the same selectors as msq-host/Inputs.cs without inheriting launch options."""
    import content_profiles as cp
    import local_services
    options = {cp.CONTENT: "chapters-batch", local_services.SELECTOR: "systems"}
    overlay = cp.resolve(options)
    wire = json.dumps(overlay, separators=(",", ":"), sort_keys=True) + "\r\n"
    check(sha(wire.encode()) == doc["profileHash"], "chapter profile changed")
    options.update(overlay)
    local_services.apply(options)
    # Only the modules in this single-threaded offline audit see this mapping.
    original = os.environ
    try:
        os.environ = options
        yield
    finally:
        os.environ = original


def dispatch(flow, npc, link):
    """Check the actual packet sequence, placement identity and paired session lifetimes."""
    import event_packets as ep
    hid, kind = link["handlerId"], link["kind"]
    target = ep.game_object_id(npc["instanceId"], 1)
    check(ep.handler_kind(hid) == kind and not flow.open, "handler or previous session")
    resolved = flow.table.resolve_target(target)
    check(resolved and resolved[0] == "npc" and resolved[1] is npc, "ambiguous layout target")
    expected = [(hid, 1, 0)]
    route = "direct"
    completed = frozenset(flow.mirror.completed)
    if kind == "SwitchTalk":
        variations = link.get("variations") or []
        child = next((v["defaultTalk"] for v in reversed(variations)
                      if v.get("defaultTalk") and all(not v.get(k) or int(v[k]) in completed
                                                      for k in ("quest0", "quest1"))), None)
        if child:
            check(ep.handler_kind(child) == "DefaultTalk", "invalid switch destination")
            expected.append((child, 7, 5))
            route = "nested"
        else:
            route = "noBranch" if variations else "noData"

    begin = flow.on_client(766, struct.pack("<QII", target, hid, 0))
    check(begin and not begin.rules and not begin.travel and not begin.finished
          and [p[0] for p in begin.packets] == ["EventStart"] * len(expected) + ["EventPlay"],
          "no clean scene start")
    check(set(flow.open) == {row[0] for row in expected}
          and flow.open[hid].ctx["npc"] is npc, "wrong open sessions")
    for packet, identity in zip(begin.packets[:-1], expected):
        start = ep.decode_event_start(packet[2])
        check(packet[1] == ep.EVENT_START and start["target"] == target
              and (start["handler"], start["type"], start["arg"]) == identity, "wrong start")
    _, opcode, payload = begin.packets[-1]
    scene = ep.decode_event_play(payload)
    check(opcode == ep.EVENT_PLAY[0][1] and scene["target"] == target
          and scene["handler"] == expected[-1][0] and scene["scene"] == 0 and not scene["params"]
          and scene["flags"] == (0x2001 if route == "nested" else 0), "wrong scene")

    end = flow.on_client(710, struct.pack("<IHBB8x", scene["handler"], scene["scene"], 0, 0))
    check(end and not end.rules and not end.travel and not flow.open
          and end.finished == [row[0] for row in reversed(expected)]
          and len(end.packets) == len(expected), "unclosed conversation")
    for (name, opcode, payload), identity in zip(end.packets, reversed(expected)):
        handler, event_type, result, arg = struct.unpack_from("<IBBxxI", payload)
        check((name, opcode) == ("EventFinish", ep.EVENT_FINISH) and result == 1
              and (handler, event_type, arg) == identity, "wrong finish")
    check(not flow.mirror.active and flow.mirror.completed == completed and not flow.mirror.attuned,
          "changed progress")
    return route


def gated_trial(table, npc, plans, scenes):
    """Try real offer prerequisites only. Never invent journal entries for unknown quests."""
    import event_flow as ev
    keys = [q for q in npc["spawn"]["questIds"] if plans.get(q)]
    site = (table.territory, npc["enpcBaseId"], npc["instanceId"])
    issuers = []
    for h in npc["handlers"]:
        q = h["handlerId"]
        if h["kind"] == "Quest" and plans.get(q):
            offer = plans.step(q, 0)
            if offer and any((t.get("territoryId"), t.get("enpcBaseId"), t.get("levelRow")) == site
                             for t in offer.get("targetEnpc", ())):
                issuers.append(q)
    fallback = None
    reason = "noPlan" if not keys else "unqualified"
    # Check every usable gate for a matching offer before selecting an ambient test.
    for q in sorted(keys, key=lambda k: k not in issuers):
        plan = plans.get(q)
        req = plan["requirements"]
        if (req.get("categoryId") not in (130, 142) and q not in plans.msq_runtime
                or req.get("startClassJobId") not in (None, 0, 7)
                or req.get("questLock") or req.get("acceptChecks")
                or req["previousJoin"] not in ("all", "any")):
            continue
        done = req["previous"]
        if req["previousJoin"] == "any":
            done = done[:1]
        mirror = ev.QuestMirror()
        mirror.apply_sync(dict(jobId=7, level=plan["level"], completed=done,
                               dutyClears=plans.msq_runtime.routes.get(q, {}).get("clears", [])))
        if not ev._available(plans, mirror, q):
            continue
        reason = "stillHidden"
        if not any(row is npc for row in table.visible(mirror, plans)):
            continue
        offer = next((i for i in issuers if ev._available(plans, mirror, i)), None)
        if offer or not issuers:
            break
        if fallback is None:
            fallback = mirror
    else:
        if fallback is None:
            return None, reason
        mirror, offer = fallback, None
    flow = ev.EventFlow(table, plans, mirror, scene_docs=scenes)
    flow.attune_position = tuple(npc["position"])
    return flow, offer


def decline_offer(flow, npc, q):
    """Validate the offer branch on this exact placement. No accept or rules reply."""
    import event_packets as ep
    target = ep.game_object_id(npc["instanceId"], 1)
    done = frozenset(flow.mirror.completed)
    step = flow.on_client(766, struct.pack("<QII", target, q, 0))
    if not step or step.rules or step.travel or [p[0] for p in step.packets] != ["EventStart", "EventPlay"]:
        return False
    start = ep.decode_event_start(step.packets[0][2])
    if (step.packets[0][1] != ep.EVENT_START or set(flow.open) != {q}
            or flow.open[q].ctx.get("npc") is not npc
            or (start["handler"], start["target"], start["type"]) != (q, target, 1)):
        return False
    # Use the quest return format with two trailing words. A decline may
    # play a closing scene. Only follow the scenes emitted by this session.
    for i in range(4):
        play = ep.decode_event_play(step.packets[-1][2])
        if (play["handler"], play["target"]) != (q, target) or (i == 0 and play["scene"] != 0):
            return False
        op, args = (486, [0, 0, 0]) if i == 0 else (710, [0, 0])
        payload = struct.pack("<IHBB" + "I" * len(args), q, play["scene"], 0, len(args), *args)
        step = flow.on_client(op, payload.ljust(24 if i == 0 else 16, b"\0"))
        if (not step or step.rules or step.travel or flow.mirror.active or flow.mirror.completed != done
                or any("flow error" in note for note in step.notes)):
            return False
        if q in flow.plans.msq_runtime and not any("offer not confirmed" in note for note in step.notes):
            return False
        if [p[0] for p in step.packets] == ["EventPlay"]:
            continue
        if [p[0] for p in step.packets] != ["EventFinish"] or flow.open or step.finished != [q]:
            return False
        handler, kind, result, arg = struct.unpack_from("<IBBxxI", step.packets[0][2])
        return (step.packets[0][1] == ep.EVENT_FINISH and (handler, kind, arg) == (q, 1, start["arg"])
                and result in (0, 1))
    return False


def territory(zone, plans, scenes, gated_only=False, gated_quests=(), contacts=None):
    import event_flow as ev
    count = Counter(maps=1)
    path = DATA / f"npcs/{zone}.json"
    enabled = ev.NpcTable.runtime_path(str(ROOT / DATA), zone)
    if not (ROOT / path).is_file():
        count["missingMap"] = 1
        return count
    if enabled is None:
        count["disabledMap"] = 1
        table = ev.NpcTable(json.loads(read(path)))
        visible = set()
    else:
        check(Path(enabled).resolve() == ROOT / path, "unexpected placement path")
        table = ev.NpcTable.load_runtime(str(ROOT / DATA), zone)
        mirror = ev.QuestMirror()
        flow = ev.EventFlow(table, plans, mirror, scene_docs=scenes)
        visible = {id(npc) for npc in table.visible(mirror, plans)}
    check(table.territory == zone, "wrong NPC territory")
    seen = set()
    for npc in table.npcs:
        key = npc["enpcBaseId"], npc["instanceId"]
        check(key not in seen and 0 < key[1] <= 0xffffffff, "invalid placement")
        seen.add(key)
        if contacts is not None and key not in contacts:
            continue
        count["positions"] += 1
        links = [h for h in npc["handlers"] if h["kind"] in TALKS]
        if not links:
            continue
        count["talk"] += 1
        if enabled is None:
            count["disabled"] += 1
            continue
        if gated_only:
            if id(npc) in visible:
                count["baselineVisible"] += 1
                continue
            if npc["spawn"]["policy"] != "quest-gated":
                continue
            if gated_quests:
                refs = set(npc["spawn"]["questIds"])
                for link in npc["handlers"]:
                    if link["kind"] == "Quest":
                        refs.add(link["handlerId"])
                    for branch in link.get("variations") or ():
                        refs.update((branch.get("quest0"), branch.get("quest1")))
                if refs.isdisjoint(gated_quests):
                    continue
                print("納入領地、實例、關聯任務", zone, npc["instanceId"], sorted(refs.intersection(gated_quests)))
            count["gated"] += 1
            flow, offer = gated_trial(table, npc, plans, scenes)
            if flow is None:
                count[offer] += 1
                continue
            if offer:
                count["offer" if decline_offer(flow, npc, offer) else "offerGap"] += 1
                continue
            if any(h["kind"] == "Quest" and ev._available(plans, flow.mirror, h["handlerId"]) for h in npc["handlers"]):
                count["otherIssuer"] += 1
        elif id(npc) not in visible:
            count["hidden"] += 1
            count["hidden/" + npc["spawn"]["policy"]] += 1
            continue
        count["visible"] += 1
        routes = []
        for link in links:
            try:
                route = dispatch(flow, npc, link)
            except (KeyError, ValueError, TypeError, struct.error) as error:
                raise ValueError(f"{zone}/{key[0]}/{key[1]}/{link.get('handlerId')}: {error}") from error
            routes.append(route)
            count[route] += 1
        count["fallback" if any(r in ("noBranch", "noData") for r in routes) else "passed"] += 1
    count["passedMaps"] = int(bool(count["passed"]))
    if contacts is not None:
        check(enabled is not None and not contacts.difference(seen), f"missing delta NPC in zone {zone}")
    if gated_only:
        count["gatedMaps"] = int(bool(count["gated"]))
        count["offerMaps"] = int(bool(count["offer"]))
        return count
    if not count["visible"]:
        if not count["positions"]:
            count["emptyMap"] = 1
        elif not count["talk"]:
            count["noTalkMap"] = 1
        elif count["hidden"]:
            count["hiddenMap"] = 1
    return count


def delta_contacts(doc, raw, stages):
    """Group just this receipt's NPCs, including auxiliary lenders and departures."""
    check(sha(raw) == doc["evidenceHash"], "delta receipt does not match the baseline")
    delta = json.loads(raw)
    check(delta["mode"] == "delta" and not delta["liveClient"] and
          all(delta[k] == doc[k] for k in ("stage", "release", "profileHash", "catalogHash", "modules")),
          "different delta build")
    selected = {v["id"] for v in delta["changes"]}
    check(len(selected) == len(delta["changes"]) and selected == set(delta["executed"] + delta["carried"])
          and selected.issubset(q for q, _ in stages), "different delta selection")
    result = {}
    for (q, _), stage in stages.items():
        if q not in selected:
            continue
        for site in (*stage["sites"], *stage.get("triggers", ()), stage.get("departure"), stage.get("remount")):
            if site and site["kind"] == "npc":
                result.setdefault(site["territory"], set()).add((site["actor"], site["instance"]))
    return result


def audit(gated_only=False, baseline=BASELINE, digest=BASELINE_SHA, gated_quests=(), delta_sites=False):
    check(not gated_quests or gated_only, "quest filter needs gated-only")
    check(not delta_sites or gated_only and not gated_quests, "delta sites require gated-only without quest filters")
    raw = read(directory(baseline) / "baseline.json")
    check(sha(raw) == digest.lower(), "unexpected mounted map receipt")
    doc = json.loads(raw)
    check(doc["schema"] == 1 and len({r["id"] for r in doc["rows"]}) == len(doc["rows"]) == 723,
          "incomplete mounted map receipt")
    zones = maps(doc["served"])
    check(len(zones) == len(doc["served"]) == 105, "mounted map inventory changed")
    with profile(doc):
        import event_flow as ev
        import quest_trial
        import station_flow
        import msq_runtime
        check(msq_runtime.INDEX_SHA256 == doc["catalogHash"], "different batch catalog")
        plans = ev.QuestPlans.load(ROOT / DATA / "quests/playable.json")
        quest_trial.apply(plans)
        check(len(plans.msq_runtime.routes) == 723, "batch plans missing")
        if station_flow.any_on():
            station_flow.apply(plans, ev.served_capabilities())
        scenes = quest_trial.scene_docs(ev.sf.SceneDocs(str(ROOT / DATA / "quests/scenes")))
        check(set(plans.msq_runtime.routes) == {r["id"] for r in doc["rows"]}, "different batch quest set")
        if delta_sites:
            sites = delta_contacts(doc, read(directory(baseline) / "delta.json"), plans.msq_runtime.stages)
            check(not sites.keys() - zones.keys(), "delta contacts outside mounted territories")
            rows = {z: (zones[z], territory(z, plans, scenes, True, contacts=contacts))
                    for z, contacts in sites.items()}
            count = sum(c["positions"] for _, c in rows.values())
            check(count == sum(map(len, sites.values())), "incomplete delta placement inventory")
            print(f"核對 {count} 個任務站位，讀取 {len(rows)} 張 NPC 表，略過 {len(zones)-len(rows)} 張。")
            if not any(c["gated"] for _, c in rows.values()):
                print("無適用的隱藏一般對話，不列為通過。")
            return rows
        return {z: (era, territory(z, plans, scenes, gated_only, gated_quests)) for z, era in zones.items()}


def report(rows, baseline=BASELINE):
    print(baseline, "chapters-batch + systems，空白進度。僅驗前端事件，未實測顯示或點擊。")
    print("通過圖指至少一處對話完整開啟及結束。位置依領地、角色、實例去重，事件依處理器計數。")
    print("章節 地圖 通過圖 NPC位置 對話位置 設定關閉 不可見 可見 通過位置 回退位置 直接事件 巢狀事件 缺分支資料 無可用分支")
    fields = "maps passedMaps positions talk disabled hidden visible passed fallback direct nested noData noBranch"
    totals = Counter()
    for era in range(2, 8):
        c = sum((stat for k, stat in rows.values() if era == k), Counter())
        print(f"{era}.x", *(c[f] for f in fields.split()))
        totals.update(c)
    print("合計", *(totals[f] for f in fields.split()))
    print("不可見位置的生成條件", {k[7:]: v for k, v in totals.items() if k.startswith("hidden/")})
    for label, key in [("缺檔", "missingMap"), ("無 NPC 位置", "emptyMap"),
                       ("有 NPC 但無此兩種對話", "noTalkMap"), ("此兩種對話位置全不可見", "hiddenMap"),
                       ("設定未載入（可與上述項目重疊）", "disabledMap"), ("分支退回原處理器", "fallback")]:
        print(label, [z for z, (_, c) in rows.items() if c[key]])


def gated_report(rows, baseline=BASELINE):
    print(baseline, "僅測任務限制位置。依已載入計畫補直接前置、等級及副本條件，使用測試職業 7。")
    print("同實例有可接任務時優先測邀請及婉拒。前端依指定處理器派發，未測實機選單順序或任務進行中狀態。")
    print("章節 受限圖 受限位置 缺計畫 條件不足 仍隱藏 邀請婉拒 邀請未驗 一般對話圖 一般對話 直接事件 巢狀事件 回退位置")
    fields = "gatedMaps gated noPlan unqualified stillHidden offer offerGap passedMaps passed direct nested fallback"
    totals = Counter()
    for era in range(2, 8):
        c = sum((stat for k, stat in rows.values() if k == era), Counter())
        print(f"{era}.x", *(c[f] for f in fields.split()))
        totals.update(c)
    print("合計", *(totals[f] for f in fields.split()))
    print("一般對話中有可接任務處理器但接任務位置在別處", totals["otherIssuer"])
    for key, label in [("passed", "新增一般對話圖"), ("offer", "新增任務邀請圖")]:
        print(label, [z for z, (_, c) in rows.items() if c[key] and not c["baselineVisible"]])
    print("邀請未驗圖", [z for z, (_, c) in rows.items() if c["offerGap"]])


def arguments(argv=None, *, scoped=True):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gated-only", action="store_true")
    parser.add_argument("--baseline", help="msq-host-<32 hex digits>")
    parser.add_argument("--baseline-sha256", dest="digest", help="expected SHA-256 of baseline.json")
    if scoped:
        parser.add_argument("--delta-sites", action="store_true",
                            help="limit the gated audit to distinct NPC contacts on delta rows")
        parser.add_argument("--gated-quest", dest="gated_quests", type=int, action="append",
                            help="restrict to hidden placements referencing this quest, repeatable")
    args = parser.parse_args(argv)
    if (args.baseline is None) != (args.digest is None):
        parser.error("--baseline and --baseline-sha256 must be supplied together")
    if args.baseline is None:
        args.baseline, args.digest = BASELINE, BASELINE_SHA
    if getattr(args, "gated_quests", None) and not args.gated_only:
        parser.error("--gated-quest requires --gated-only")
    return args


if __name__ == "__main__":
    args = arguments()
    rows = audit(**vars(args))
    if args.gated_quests:
        check(any(c["gated"] for _, c in rows.values()), "no matching hidden quest placements")
    (gated_report if args.gated_only else report)(rows, args.baseline)
