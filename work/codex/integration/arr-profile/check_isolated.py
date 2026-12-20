"""Compare the installed isolated profile resolver to the project. No services or player data."""
import argparse
import hashlib
import json
import os
from unittest.mock import patch
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace
from threading import RLock

ROOT = Path(__file__).resolve().parents[4]
FRONT = Path("work/original-client-run")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def location(name):
    need(re.fullmatch(r"live-[0-9a-f]{8}", name), "expected local session name")
    folder = ROOT / "work/codex/cache" / name
    need(folder.resolve(strict=True) == folder, "redirected session")
    need((folder / "data").resolve(strict=True) == ROOT / "data", "wrong project data tree")
    return folder


def digest(root, rel):
    path = root / rel
    need(path.resolve(strict=True) == path, "unexpected profile redirect")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_helpers(session):
    pins = json.loads((session / "pin.json").read_bytes())
    helpers = [FRONT / name for name in (
        "content_profiles.py", "content_profile.ps1", "arr_profile.py", "arr_handoff.py", "arr_events.py", "local_services.py",
        "hw_quests.py", "hw_job_view.py", "level_packets.py", "chara_lobby.py",
        "event_flow.py", "quest_trial.py", "station_flow.py", "scene_flow.py", "qb_prompt.py",
        "range_flow.py", "artisan_routes.py", "msq_runtime.py",
        "bridge_front.py", "zone_c.py", "duty_wire.py", "duty_director.py", "duty_sastasha.py",
        "duty_finder.py", "e27_loot_coffers_front.py", "event_packets.py", "flight_front.py", "travel_packets.py")]
    helpers.append(Path("work/lane-flight/flight_packets.py"))
    for rel in helpers:
        need(digest(ROOT, rel) == pins["local"].get(rel.as_posix()) == digest(session, rel),
             "profile dependency missing or different: " + rel.as_posix())
    return pins


EARLY_FLAGS = dict(OF_DUTY_HP_REFERENCE="1", OF_DUTY_HP_ESTIMATES="1", OF_MOB_SKILLS="1",
                   OF_FIELD_ACTION_RANGE="1", OF_DUTY_COMPANION_DODGE="1")
EARLY = {f"{city}-{duty}-check": cfc for city in ("uldah", "limsa", "gridania")
         for duty, cfc in (("sastasha", 4), ("tamtara", 2), ("copperbell", 3))}
LATE = {f"{city}-{step}" for city in ("uldah", "limsa", "gridania") for step in ("archon", "finale", "dawn", "escort", "crown")}
DAWN_ROUTE = (69410, 69411, 69412, 69413, 66725)
THUNDER = "thunder-check"
THUNDER_PHASES = "thunder-phases-check"
THUNDER_CHECKS = {THUNDER, THUNDER_PHASES}
# (territory, InstanceContent row), not the ContentFinderCondition itself.
DUTIES = {2: (1037, 2), 3: (1038, 3), 4: (1036, 4), 15: (1043, 15),
          16: (1044, 86), 830: (1048, 20082), 66: (1067, 20011), 72: (281, 20017), 77: (374, 20022)}


def build_events(bf, territory):
    """Use the production table, resolver and event builder without opening a connection."""
    context = SimpleNamespace(a=SimpleNamespace(territory=territory), evmirror=bf.evf.QuestMirror(),
                              L=lambda message: None)
    flow = bf.BridgeConn._events_build(context)
    need(flow and flow.table.territory == territory and flow.scene_docs, f"no event flow in {territory}")
    return flow


def check_guide(bf, cfc):
    qid, seq, territory, site, guide = {
        4: (65781, 4, 138, 4374460, 1900548), 2: (66213, 2, 148, 4374469, 1900546),
        3: (66196, 3, 140, 4374438, 1900547), 15: (69409, 2, 147, 4374399, 1900559),
        16: (70058, 2, 147, 4374400, 1900806), 830: (70058, 4, 1053, 9168841, 1900807),
    }[cfc]
    flow = build_events(bf, territory)
    flow.mirror.active[qid] = {"seq": seq - 1}
    target = (1 << 32) | site
    need(not flow.on_talk(target, guide).rules and not flow.open, f"premature duty {cfc}")
    flow.mirror.active[qid]["seq"] = seq
    step = flow.on_talk(target, guide)
    need(step.rules == [{"type": "trial-duty-guide", "cfc": cfc}] and not flow.open,
         f"wrong or missing duty request at {site}")


def check_prompt(bf, qid, seq, level, territory, site, expected):
    flow = build_events(bf, territory)
    flow.mirror.active[qid] = {"seq": seq, "vars": [0] * 6}
    flow.mirror.level = level
    step = flow.on_talk((1 << 32) | site, qid)
    session = flow.open.get(qid)
    need(not step.rules and session and session.waiting == "return" and session.ctx.get("run") and
         session.ctx["run"].cur == expected, f"battle prompt {qid}/{seq} unavailable or forced")


def check_arrival(bf, handler, qid, seq, territory, scene):
    """A scene can follow a host result but cannot substitute for one."""
    flow = build_events(bf, territory)
    flow.mirror.active[qid] = {"seq": seq - 1}
    enter = getattr(flow, handler + "_arrival")
    label = f"{qid}/{seq} return"
    need(enter() is None and not flow.open, label + " before host progress")
    flow.mirror.active[qid]["seq"] = seq
    with patch.object(flow.table, "territory", 0):
        need(enter() is None and not flow.open, label + " in unrelated territory")
    response = enter()
    session = flow.open.get(qid)
    need(response and len(response.packets) == 2 and not response.rules and session and
         session.waiting == "return" and session.arg == territory and session.ctx.get("seq") == seq,
         label + " did not start the expected conversation")
    run = session.ctx.get("run")
    current = run.cur if run else (session.cur or {}).get("scene")
    need(current == scene and enter() is None, label + " wrong or repeated scene")


def position_at(flow, site):
    front = flow.station_front
    front.in_world, front.zoning, front.evflow = True, False, flow
    front.pos = tuple(flow.table.by_instance[site]["position"])


def check_dawn(bf):
    """Verify quest offering, both interview branches, and a single host-owned range request."""
    flow = build_events(bf, 137)
    mirror = flow.mirror
    mirror.level = 50
    previous = 66711
    for qid in DAWN_ROUTE:
        q = flow.plans.get(qid)
        need(q and q["requirements"]["previous"] == [previous] and
             not bf.evf._available(flow.plans, mirror, qid), f"{qid} opened before {previous}")
        mirror.completed.add(previous)
        need(bf.evf._available(flow.plans, mirror, qid), f"{qid} did not open after {previous}")
        previous = qid
    mirror.completed = {66711}
    for site, seen, other_bit, scene in ((4258213, 1, 2, 5), (4258196, 2, 1, 6)):
        position_at(flow, site)
        mirror.active[69410] = {"seq": 3, "chaseMask": seen, "vars": [0] * 6}
        target = site | (1 << 32)
        step = flow.on_talk(target, 69410)
        need(not step.rules and not flow.open, f"repeated interview {site} credited")
        mirror.active[69410]["chaseMask"] = other_bit
        step = flow.on_talk(target, 69410)
        session = flow.open.get(69410)
        need(not step.rules and session and session.waiting == "return" and session.ctx.get("run") and
             session.ctx["run"].cur == scene, f"interview {site} did not open")
        flow = build_events(bf, 137)
        mirror = flow.mirror
        mirror.level = 50
        mirror.completed = {66711}
    sent = []
    context = SimpleNamespace(a=SimpleNamespace(territory=137), in_world=True, evflow=flow,
                              link=SimpleNamespace(send=lambda **row: sent.append(row)), lock=RLock(),
                              L=lambda line: None)
    table = bf.rgf.RangeTable.load()
    trigger, = [r for r in table.by_territory[137] if bf.rgf.key_of(r) == (69410, 5, 8308399)]
    centre = trigger["centre"]
    mirror.active[69410] = {"seq": 4, "chaseStarted": 0, "vars": [0] * 6}
    bf.rgf.on_pos(context, centre, 1)
    mirror.active[69410]["seq"] = 5
    bf.rgf.on_pos(context, (0, 0, 0), 2)
    need(not sent, "Dawn range fired at the wrong stage or position")
    bf.rgf.on_pos(context, centre, 3)
    bf.rgf.on_pos(context, centre, 4)
    need(len(sent) == 1 and all(sent[0].get(k) == v for k, v in
         dict(type="quest-op", op="range", questId=69410, seq=5, levelRow=8308399, scene=8,
              instance=8308399, source="server-pos").items()), "missing or repeated Dawn event trigger")

    # The warning does not create a host result or advance the active stage.
    position_at(flow, 4500963)
    warning = flow.on_talk(4500963 | (1 << 32), 69410)
    need(not warning.rules and mirror.active[69410]["seq"] == 5, "Dawn kill credited before receipt")
    for qid, seq, territory, site, scene, confirmed in (
            (69410, 6, 137, 4500963, 13, 0), (69412, 255, 156, 4264514, 4, 0),
            (69412, 255, 156, 4264514, 5, 1006530), (66725, 1, 205, 3877984, 2, 0),
            (66725, 255, 133, 1170796, 8, 0)):
        test = build_events(bf, territory)
        position_at(test, site)
        test.mirror.level = 50
        test.mirror.active[qid] = {"seq": seq, "vars": [0, 16, 0, 0, 0, 0], "reportTradeConfirmed": confirmed}
        start = test.on_talk(site | (1 << 32), qid)
        current = test.open.get(qid)
        need(not start.rules and current and current.ctx.get("run") and current.ctx["run"].cur == scene,
             f"wrong Dawn scene {qid}/{seq} expected {scene}")
        if qid == 69412 and not confirmed:
            need(current.ctx["run"].it["tradeItems"] == [{"eventItemId": 2002997, "count": 1}],
                 "Dawn hand-over no longer uses exactly one event item")


def check_moogle_tail(bf, crown):
    """Replay front requests against fresh, independent journal snapshots. Never fabricate a victory."""
    qid, site = 66726, 4307834
    finder, tokens = bf.dwr.dfn, bf.dwr.tokens()
    need(bf.qtr.moogle_trial_enabled() is crown, "wrong Thornmarch trial selection")

    def snapshot(seq):
        flow = build_events(bf, 153 if seq == 255 else 152)
        flow.mirror.level = 50
        flow.mirror.completed.add(66725)
        flow.mirror.active[qid] = {"seq": seq, "slot": 0, "vars": [0] * 6}
        b = flow.station_front
        b.in_world, b.zoning, b.evflow = True, False, flow
        if seq == 255:
            position_at(flow, site)
        return flow

    flow = snapshot(7)
    b, sent, messages = flow.station_front, [], []
    b.lock = RLock()
    b.c = SimpleNamespace(ipc=lambda name, *a, **kw: messages.append(name))
    b.link = SimpleNamespace(send=lambda **m: sent.append(m))
    queue = bytes(26) + (66).to_bytes(2, "little") + bytes(12)
    with patch.dict(os.environ, {"OF_DUTY_FINDER_TIMEOUT_S": "0"}):
        finder.on_client(b, finder.C_QUEUE_DUTIES, queue, tokens)
        need(flow.moogle_registration() is crown and not flow.moogle_arrival(),
             "improper duty readiness or early arrival")
        if crown:
            need(sent == [dict(type="duty-op", ctx=finder.FINDER_CTX, op="register", cfc=66)],
                 "wrong or repeated registration")
            ready = dict(type="duty-result", ctx=finder.FINDER_CTX, op="register", accepted=True,
                         action="ready", cfc=66, territory=1067, instance=123)
            finder.on_result(b, ready, tokens)
            need(finder.state(b) == finder.READY and len(messages) == 2 and len(sent) == 1,
                 "missing finder prompt or automatic start")
            finder.on_client(b, finder.C_929, bytes(8), tokens)
            need(len(sent) == 2 and sent[-1] == dict(type="duty-op", ctx=finder.FINDER_CTX, op="commence",
                 answer="commence", cfc=66, instance=123), "unbound duty confirmation")
            enter = dict(ready, action="enter", op="commence")
            need(finder.on_result(b, dict(enter, instance=124), tokens) and
                 finder.state(b) == finder.COMMENCING and not finder.on_result(b, enter, tokens) and
                 finder.state(b) == finder.ENTERING and finder.on_result(b, enter, tokens) and
                 len(sent) == 2 and flow.mirror.active[qid]["seq"] == 7, "wrong instance, repeat or local credit")
        else:
            need(not sent and not messages, "escort-only registration leaked")

    if crown:
        models = {int(k): v for k, v in bf.load_json("bnpc-models.json")["bases"].items()}
        attached = bf.trial_bnpc_models(models, os.environ, bf.load_json)
        need(all((attached[14620+i]["modelChara"], attached[14620+i]["npcEquip"]) == (8, 328+i)
                 for i in range(8)), "wrong Thornmarch enemy models")
    for seq, scene in ((8, 32), (255, 35)):
        flow = snapshot(seq)
        start = flow.moogle_arrival() if seq == 8 else flow.on_talk((1 << 32) | site, qid)
        if not crown:
            need(not flow.open and not (start and start.rules), "escort-only arrival or report leaked")
            continue
        need(start and not start.rules and qid in flow.open and flow.open[qid].ctx["run"].cur == scene,
             f"missing or auto-completed Thornmarch scene {scene}")
        result = flow.on_scene_return(qid, scene, 0, [0, 0] if seq == 8 else [1, 0, 0])
        need(len(result.rules) == 1 and flow.mirror.active[qid]["seq"] == seq,
             f"missing, repeated or locally committed scene {scene}")
        req = result.rules[0]
        need((req["type"], req["questId"], req["op"], req["seq"], req["scene"], req["instance"]) ==
             ("quest-op", qid, "scene-finished" if seq == 8 else "complete", seq, scene, 1067 if seq == 8 else site)
             and (req.get("listener") == 5020000 if seq == 8 else req.get("choice") == -1),
             f"incorrect Thornmarch handoff at {seq}")


def check_escort(bf, plans, docs, crown):
    """Keep the shared 0–7 route separate from the opt-in trial and report."""
    qid = 66726
    q = plans.get(qid) or {}
    scene = docs.get(qid) or {}
    need(q.get("trial", {}).get("stopAt") == 7 and q["requirements"]["previous"] == [66725]
         and scene.get("questId") == qid and scene.get("interactions") and
         bf.qtr.moogle_route(q), "invalid shared escort route")
    continuation = q["trial"].get("continuation")
    need((not crown or continuation) and
         [(it["sequence"], it["headScene"]) for it in scene["interactions"] if it["sequence"] >= 7] ==
         ([(8, 32), (255, 35)] if continuation else []) and
         [(s["seq"], s["dutyClearCfcId"]) for s in q["steps"] if s.get("dutyClearCfcId") is not None] ==
         ([(7, 66)] if continuation else []), "unverified Thornmarch duty or scenes")
    contract = q["trial"]["escort"]
    need((contract["territoryId"], contract["guardLevelRow"], contract["arrivalLevelRow"],
          contract["wardLevelRow"], contract["rangeProgress"]) == (152, 4515258, 4550125, 4516242, False),
         "escort guard, arrival and ward evidence")
    need([(item["hostBranch"], item["headScene"], item["completesStep"]) for item in scene["interactions"]
          if item["sequence"] == 4] == [("arrived", 9, False), ("waiting-or-lost", 10, False), ("retry", 17, False)],
         "escort branches must wait for host confirmation")
    mirror = bf.evf.QuestMirror()
    mirror.level = 50
    need(not bf.evf._available(plans, mirror, qid), "escort offered before 66725")
    mirror.completed.add(66725)
    need(bf.evf._available(plans, mirror, qid), "escort blocked after 66725")

    def at(seq, site):
        flow = build_events(bf, 133 if seq < 2 else 152)
        flow.mirror.level = 50
        flow.mirror.completed.add(66725)
        if seq:
            flow.mirror.active[qid] = {"seq": seq, "slot": 0, "vars": [0] * 6}
        if site in flow.table.by_instance:
            position_at(flow, site)
        else:
            front = flow.station_front
            front.in_world, front.zoning, front.evflow = True, False, flow
            point, = (r for r in flow.table.doc["eobjs"] if r["instanceId"] == site)
            front.pos = tuple(point["position"])
        return flow

    # Replay positions in memory. All messages terminate at these two lists.
    flow = at(2, 4491855)
    front = flow.station_front
    requests, responses = [], []
    front.lock = RLock()
    front.link = SimpleNamespace(send=lambda **request: requests.append(request))
    front._events_apply = responses.append
    point, = [r for r in bf.rgf.RangeTable.load().by_territory[152]
              if bf.rgf.key_of(r) == (qid, 2, 4500856)]
    for tick, pos in enumerate(((0, 0, 0), point["centre"], point["centre"])):
        front.pos = tuple(pos)
        bf.rgf.on_pos(front, front.pos, tick)
        if not tick:
            need(not responses and not requests and not flow.open, "escort box fired outside the pier")
    opened = flow.open.get(qid)
    need(len(responses) == 1 and not requests and not responses[0].rules and opened and
         opened.ctx.get("run") and opened.ctx["run"].cur == 3, "missing or repeated escort pier scene")

    for seq, site, expected in ((0, 1170796, 0), (1, 4491746, 2), (3, 4491855, 8),
                                (5, 4491865, 20), (6, 4516242, 24)):
        flow = at(seq, site)
        step = flow.on_talk((1 << 32) | site, qid)
        opened = flow.open.get(qid)
        need(not step.rules and opened and opened.waiting == "return" and opened.ctx.get("run") and
             opened.ctx["run"].cur == expected, f"escort missing scene {expected} at stage {seq}")
        if seq == 6:
            first = flow.on_scene_return(qid, 24, 0, [0, 0])
            need(not first.rules and opened.ctx["run"].cur == 25, "ward advanced before scene 25")
            last = flow.on_scene_return(qid, 25, 0, [0, 0])
            need([(r["op"], r["scene"], r["instance"]) for r in last.rules] ==
                 [("interact", 25, site)], "ward did not request a single host handoff")

    # Inject synthetic rule replies only after the real front requests a decision.
    for site, action, reason, expected in (
            (4491855, "escort-retry", "", 17), (4550125, "interact", "escort-waiting", 10),
            (4550125, "interact", "escort-lost", 10), (4550125, "interact", "", 9)):
        flow = at(4, site)
        attempt = flow.on_talk((1 << 32) | site, qid)
        opened = flow.open.get(qid)
        need(opened and opened.waiting == "rules" and not opened.ctx.get("run") and
             [(r["op"], r["instance"]) for r in attempt.rules] == [(action, site)],
             "escort decided the arrival before a host reply")
        reply = dict(type="quest-result", ctx=attempt.rules[0]["ctx"], op=action, questId=qid,
                     accepted=not reason, reason=reason)
        after = 5 if expected == 9 else 4
        if not reason:
            reply["entry"] = dict(quest=qid, slot=0, seq=after, vars=[0] * 6)
        feedback = flow.on_rules(reply)
        need(not feedback.rules and opened.ctx.get("run") and opened.ctx["run"].cur == expected and
             flow.mirror.active[qid]["seq"] == after, f"incorrect escort feedback {expected}")
        close = flow.on_scene_return(qid, expected, 0, [0, 0])
        need(not close.rules and not flow.open, "escort feedback granted progress twice")

    # One free slot is enough for both overlapping edge objects. Replays must
    # retire the old actor, never show both, and release the slot at stage 7.
    flow = at(3, 4491855)
    front, actions = flow.station_front, []
    front.next_id, front.free = 1, [1]
    front.send = lambda action, *args, **kwargs: actions.append(action)
    front.c = SimpleNamespace(ipc=front.send)
    for seq, site, added in ((3, None, 0), (4, 4550125, 1), (4, 4550125, 0), (5, None, 0),
                             (6, 4516242, 1), (6, 4516242, 0), (7, None, 0)):
        flow.mirror.active[qid]["seq"] = seq
        expected = {("eobj", site)} if site else set()
        need(bf.stn.spawn_objects(front) == added and set(flow.table.entity_of) == expected and
             len(front.free) == int(site is None), f"escort object leak at {seq}")
    need(actions == ["ObjectSpawn", "DeleteActor", "ObjectSpawn", "DeleteActor"],
         "escort duplicate or unretired object")
    # These two edge objects are within two centimetres of one another.
    # Proximity alone cannot substitute for the correct object and sequence.
    for seq, site in ((4, 4516242), (6, 4550125), (7, 4516242), (7, 4550125)):
        flow = at(seq, site)
        step = flow.on_talk((1 << 32) | site, qid)
        need(not step.rules and not flow.open and flow.mirror.active[qid]["seq"] == seq,
             f"escort accepted wrong object {site} at stage {seq}")


def check_arr_handoff(menu, bf, plans, ids):
    # Use the handoff-specific event handler. Its object interactions are not
    # offered by the generic capability list. The route itself adds no progress.
    route = ((65900, 65899), (65901, 65900), (65904, 69424), (65965, 65905),
             (65954, 65927), (65956, 70127), (65957, 65956), (65958, 65957),
             (65959, 65956), (65960, 65959), (65962, 65961), (65963, 65962))
    need(menu.arr_handoff.enabled() and ids == [q for q, _ in route], "invalid ARR handoff settings")
    for qid, previous in route:
        row = plans.get(qid)
        need(row["requirements"]["previous"] == [previous], f"wrong ARR prerequisite {qid}")
        npc, = row["steps"][0]["targetEnpc"]
        flow = build_events(bf, npc["territoryId"])
        mirror = flow.mirror
        mirror.job_id, mirror.level = 19, 50
        site = npc["levelRow"]
        position_at(flow, site)
        flow.attune_position = flow.station_front.pos
        need(qid in flow.plans.arr_events and not bf.evf._available(flow.plans, mirror, qid),
             f"missing ARR handler or unearned offer {qid}")
        mirror.completed.add(previous)
        need(bf.evf._available(flow.plans, mirror, qid), f"ARR offer blocked {qid}")
        with patch.object(flow, "attune_position", None):
            need(not flow.on_talk((1 << 32) | site, qid).rules and not flow.open, f"unplaced ARR offer {qid}")
        step = flow.on_talk((1 << 32) | site, qid)
        need(not step.rules and qid in flow.open and flow.open[qid].ctx["run"].cur == 0,
             f"ARR introduction unavailable or locally accepted {qid}")


def check_tidal(bf):
    """Check independent host journal states. Only the host can credit a field victory."""
    qid = 66897
    need(bf.qtr.leviathan_route(bf.qtr.load(qid)), "missing tidal quest, model or duty dependency")
    models = {int(k): v for k, v in bf.load_json("bnpc-models.json")["bases"].items()}
    attached = bf.trial_bnpc_models(models, os.environ, bf.load_json)
    need((attached[2663]["modelChara"], attached[2694]["modelChara"]) == (305, 642),
         "missing head or tail model")

    def snapshot(zone, seq):
        flow = build_events(bf, zone)
        flow.mirror.level, flow.mirror.job_id = 50, 19
        flow.mirror.completed.add(66896)
        if seq:
            flow.mirror.active[qid] = dict(seq=seq, slot=0, vars=[0]*6)
        b = flow.station_front
        b.in_world, b.zoning, b.evflow = True, False, flow
        return flow

    flow = snapshot(135, 1)
    finder, tokens = bf.dwr.dfn, bf.dwr.tokens()
    b, sent = flow.station_front, []
    b.lock = RLock()
    b.c = SimpleNamespace(ipc=lambda *a, **kw: None)
    b.link = SimpleNamespace(send=lambda **m: sent.append(m))
    queue = bytes(26) + (72).to_bytes(2, "little") + bytes(12)
    with patch.dict(os.environ, {"OF_DUTY_FINDER_TIMEOUT_S": "0"}):
        with patch.object(flow.mirror, "completed", set()):
            finder.on_client(b, finder.C_QUEUE_DUTIES, queue, tokens)
        need(not sent and finder.state(b) == finder.IDLE, "tidal finder without prerequisite")
        finder.on_client(b, finder.C_QUEUE_DUTIES, queue, tokens)
        ready = dict(type="duty-result", ctx=finder.FINDER_CTX, op="register", accepted=True,
                     action="ready", cfc=72, territory=281, instance=125)
        finder.on_result(b, ready, tokens)
        need(sent == [dict(type="duty-op", ctx=finder.FINDER_CTX, op="register", cfc=72)] and
             finder.state(b) == finder.READY, "wrong or automatic tidal registration")
        finder.on_client(b, finder.C_929, bytes(8), tokens)
        enter = dict(ready, action="enter", op="commence")
        need(len(sent) == 2 and sent[-1] == dict(type="duty-op", ctx=finder.FINDER_CTX, op="commence",
             answer="commence", cfc=72, instance=125) and finder.on_result(b, dict(enter, instance=126), tokens)
             and finder.state(b) == finder.COMMENCING and not finder.on_result(b, enter, tokens)
             and finder.state(b) == finder.ENTERING and flow.mirror.active[qid]["seq"] == 1,
             "unbound tidal confirmation, wrong instance or early victory")
    for zone, seq, site, npc, scene, choice, op in (
            (135, 0, 4629181, 1008693, 0, 1, "accept"),
            (129, 255, 4054953, 1001029, 17, 4, "command-room-entry"),
            (198, 255, 4087076, 1002694, 15, 1, "complete")):
        flow = snapshot(zone, seq)
        position_at(flow, site)
        start = flow.on_talk((1 << 32) | site, qid)
        need(not start.rules and qid in flow.open and flow.open[qid].ctx["run"].cur == scene,
             f"wrong tidal interaction at {site}")
        reply = flow.on_scene_return(qid, scene, 0, [choice, 0, 0])
        if not seq:
            need(not reply.rules and flow.open[qid].ctx["run"].cur == 1, "premature tidal acceptance")
            reply = flow.on_scene_return(qid, 1, 0, [0, 0])
        request, = reply.rules
        need((request.get("op", request["type"]), request["questId"], request["seq"], request["territory"],
              request["instance"], request["npc"], request["scene"], request["result"]) ==
             (op, qid, seq, zone, site, npc, scene or 1, choice), f"wrong tidal request at {site}")


def check_plans(menu, bf, name, initial, result):
    """Follow the front's in-memory plan path. Never load a character or create a socket."""
    env = {**initial, **result}
    if name in LATE:
        # These checks use the same optional service selection as verify_host.
        request = {**initial, menu.local_services.SELECTOR: "systems"}
        resolved = menu.resolve(request)
        need(resolved["OF_QUEST_TRIAL"] == result["OF_QUEST_TRIAL"], name + " service selection drift")
        env = {**request, **resolved, **menu.local_services.resolve(request)}
    source = ROOT / "data/original-client/quests"
    with patch.dict(os.environ, env, clear=True):
        plans = bf.evf.QuestPlans.load(str(source / "playable.json"))
        base = set(plans.quests)
        ids = [int(x) for x in result["OF_QUEST_TRIAL"].split(",")]
        need(len(base) == 189 and len(ids) == len(set(ids)) and bf.qtr.ids() == ids,
             name + " stale selection or duplicate trial")
        added = bf.qtr.apply(plans)
        if bf.stn.any_on():
            bf.stn.apply(plans, bf.evf.served_capabilities())
        docs = bf.qtr.scene_docs(bf.evf.sf.SceneDocs(str(source / "scenes")))
        actual = set(plans.quests) - base
        expected = set(ids)
        if name in LATE:
            artisan = set(bf.qtr.artisan_routes.ids())
            need(len(artisan) == 22, name + " missing shared artisan trials")
            expected.update(artisan)
        need(actual == expected == set(added) and len(added) == len(actual),
             f"{name} wrong front plans, missing {sorted(expected - actual)} unexpected {sorted(actual - expected)}")
        if name == "arr-handoff":
            check_arr_handoff(menu, bf, plans, ids)
            return sorted(actual)
        if name == "tidal-check":
            need(ids == [66897] and bf.qtr.leviathan_enabled() and not env.get("OF_MSQ_BATCH"),
                 "unavailable or mixed tidal selection")
            focus = {66897}
            steps = ((66897, 1, "instance-entry", None, None),)
        elif name in THUNDER_CHECKS:
            need(env.get("OF_THUNDER_PHASES") == ("1" if name == THUNDER_PHASES else None),
                 name + " wrong thunder mode")
            need(ids == [69421] and env.get("OF_DUTY_THUNDER_TRIAL") == "1" and
                 env.get("OF_QUEST_RANGE") == env.get("OF_QUEST_RANGE_FALLBACK") == "1" and
                 env.get("OF_EXPANSION_TERRAIN") == "1" and not env.get("OF_THUNDER_REPLAY") and
                 bf.qtr.thunder_route(plans.get(69421)),
                 name + " non-isolated thunder route")
            tokens = bf.dwr.tokens(env)
            need(bf.dwr.dfn._allowed_selection(tokens, (77,)) and
                 not bf.dwr.dfn._allowed_selection(tokens, (77, 4)) and
                 not bf.dwr.dfn._allowed_selection(tokens, (4,)), name + " incorrect duty selection")
            focus = {69421}
            steps = ((69421, 5, "instance-entry", None, None), (69421, 6, "instance-entry", None, None))
        elif name in LATE:
            crown = name.endswith("-crown")
            escort = crown or name.endswith("-escort")
            dawn = escort or name.endswith("-dawn")
            if crown:
                previous = menu.resolve({**initial, menu.SELECTOR: name.removesuffix("-crown") + "-escort"})
                need(result == {**previous, "OF_DUTY_MOOGLE_TRIAL": "1", "OF_EXPANSION_TERRAIN": "1",
                                "OF_DUTY_WIRE": "spawnid,acs-late,finder,finder-929"},
                     name + " crown changed escort, finder or trial prerequisites")
            elif escort:
                previous = menu.resolve({**initial, menu.SELECTOR: name.removesuffix("-escort") + "-dawn"})
                need(result == {**previous, "OF_MOOGLE_ESCORT": "1",
                                "OF_QUEST_TRIAL": previous["OF_QUEST_TRIAL"] + ",66726"},
                     name + " escort must only extend the previous route")
            else:
                need(66726 not in ids and not env.get("OF_MOOGLE_ESCORT"), name + " premature escort")
            finale = dawn or name.endswith("-finale")
            focus = {70057}
            steps = ((70057, 3, "quest-battle", None, 5060), (70057, 4, "enter-area", None, None))
            if finale:
                focus.update((66573, 69408, 69409, 70058, 66711))
                steps += ((69408, 2, "use-emote", None, None), (69409, 2, "instance-entry", 15, None),
                          (70058, 2, "instance-entry", 16, None), (70058, 4, "instance-entry", 830, None),
                          (70058, 6, "quest-battle", None, 5061))
                need({66573, 66711} <= base and not {66573, 66711}.intersection(ids), name + " base route changed")
            need({70057, 69408, 69409, 70058}.intersection(ids) == focus - {66573, 66711},
                 name + " incomplete or premature finale")
            if dawn:
                need(set(DAWN_ROUTE[1:]) <= base and set(ids).intersection(DAWN_ROUTE) == {69410} and
                     env.get("OF_DAWN") == env.get("OF_CHASE") == "1", name + " invalid Dawn selection")
                focus.update(DAWN_ROUTE)
                steps += ((69410, 5, "station-proof", None, None),)
            else:
                need(69410 not in ids and not env.get("OF_DAWN") and not env.get("OF_CHASE"),
                     name + " premature Dawn activation")
        else:
            cfc = EARLY[name]
            focus = {65781}
            steps = ((65781, 4, "instance-entry", 4, None),)
            if cfc in (2, 3):
                focus.add(66213)
                steps += ((66213, 2, "instance-entry", 2, None),)
            if cfc == 3:
                focus.add(66196)
                steps += ((66196, 3, "instance-entry", 3, None), (66196, 5, "quest-battle", None, 44))
            need({65781, 66213, 66196}.intersection(ids) == focus, name + " wrong early progression")
        for qid in focus:
            q = plans.get(qid)
            scene = docs.get(qid)
            need(q and q["questId"] == qid and (bool(q.get("trial")) == (qid not in base)) and
                 scene and scene.get("questId") == qid and scene.get("interactions") and
                 not set(q.get("capabilities", ())).difference(bf.evf.served_capabilities()) and
                 not any(step.get("scenesBlocked") for step in q["steps"]), f"{name} unavailable plan {qid}")
        for qid, seq, kind, cfc, qb in steps:
            row = plans.step(qid, seq)
            need(row and (row["type"], row.get("dutyClearCfcId"), row.get("questBattleId")) == (kind, cfc, qb),
                 f"{name} invalid handoff {qid}/{seq}")
            if qb is not None:
                binding = bf.stn.instance_quests().get(qid, {})
                need(binding.get("questBattleId") == qb and bf.qbp.quest_served(qid),
                     f"{name} unresolved battle {qb}")
        if name in LATE:
            marker = bf.stn.encounter_entry(plans, 70057) or {}
            sites = [(e["seq"], e["eobjBaseId"], p["territoryId"], p["instanceId"])
                     for e in marker.get("eventObjects", ()) for p in e["placements"]]
            need(sites == [(3, 2002252, 140, 4301817)], name + " Archon event object unavailable")
            check_prompt(bf, 70057, 3, 49, 140, 4301817, 7)
            check_arrival(bf, "archon", 70057, 4, 140, 11)
            if finale:
                for duty in (15, 16, 830):
                    check_guide(bf, duty)
                check_prompt(bf, 70058, 6, 50, 1053, 9164247, 24)
                for seq, territory, scene in ((3, 1053, 10), (5, 1053, 19), (7, 212, 30)):
                    check_arrival(bf, "finale", 70058, seq, territory, scene)
            if dawn:
                check_dawn(bf)
            if escort:
                check_escort(bf, plans, docs, crown)
                check_moogle_tail(bf, crown)
        elif name == "tidal-check":
            check_tidal(bf)
        elif name in THUNDER_CHECKS:
            check_arrival(bf, "thunder", 69421, 6, 152, 18)
        else:
            check_guide(bf, EARLY[name])
        return sorted(actual)


def check_batch(menu, bf, initial, result):
    """Count installed plans. A local offer request is not host acceptance or a reward."""
    import msq_runtime
    need(Path(msq_runtime.__file__).resolve().parent == menu._ROOT / FRONT,
         "MSQ dependency came from a different build")
    previous = menu.resolve({**initial, menu.CONTENT: "chapters-scenes"})
    careers = initial[menu.CONTENT] == "chapters-jobs"
    expected = {**previous, "OF_MSQ_BATCH": "1"}
    if careers:
        expected.update(OF_HW_JOBS="1", OF_HW_ENTRY="1", OF_HW_QUALIFICATION="1",
                        OF_HW_QUESTS="1", OF_OPTIONAL_JOBS="MCH,DRK,AST")
        expected.update({key: "1" for key in ("OF_CLASS_CHANGE", "OF_SOUL_CRYSTALS")
                         if initial.get(key) != "1"})
    need(result == expected, "batch changed prior chapter controls")
    request = {**initial, menu.local_services.SELECTOR: "systems"}
    env = {**request, **menu.resolve(request), **menu.local_services.resolve(request)}
    with patch.dict(os.environ, env, clear=True):
        need(msq_runtime.enabled() and not env.get("OF_MOOGLE_ESCORT") and not env.get("OF_QUEST_TRIAL"),
             "MSQ batch leaked a city or dedicated quest selection")
        flow = build_events(bf, 398)
        ids = {67645, 67232, 67646, 67589, 67659, 67548}
        need(ids.intersection(flow.plans.quests) == (ids if careers else set()), "job quest set")
        if careers:
            import hw_quests
            import hw_job_view
            need(all(Path(m.__file__).resolve().parent == menu._ROOT / FRONT
                     for m in (hw_quests, hw_job_view)), "career helper origin")
            need(len(flow.plans.hw_quests.stages) == 19 and set(hw_job_view.classes()) == {31, 32, 33},
                 "missing job stages or classes")
        runtime = getattr(flow.plans, "msq_runtime", None)
        routes = getattr(runtime, "routes", {})
        source = msq_runtime.load_manifest(menu._DATA / "quests/msq-batch")
        need(len(source) == 724 and 66726 in source and flow.plans.get(66726) is None and
             routes.keys() == source.keys() - {66726} and len(flow.plans.quests) == (975 if careers else 969) and
             all(flow.plans.get(q) and routes[q] == source[q] for q in routes),
             "wrong MSQ batch membership, placement or dedicated route")
        # The same profile explicitly loads field 398. Use a known, level-52
        # accept there so missing terrain elsewhere never substitutes another test.
        qid = 67146
        row = routes[qid]
        first = row["steps"][0]
        need(row["level"] == 52 and row["previous"] == [67145] and not row["clears"] and
             first["seq"] == 0 and first["op"] == "accept" and len(first["sites"]) == 1,
             "missing MSQ offer probe")
        site = first["sites"][0]
        need((site["territory"], site["actor"], site["instance"], site["scenes"]) ==
             (398, 1011916, 5796581, [0, 1]), "MSQ offer site drift")
        mirror = flow.mirror
        mirror.job_id, mirror.level = 19, row["level"]
        position_at(flow, site["instance"])
        target = (1 << 32) | site["instance"]
        flow.attune_position = flow.station_front.pos
        need(not flow.on_talk(target, qid).rules and not flow.open, "MSQ offer without prerequisite")
        mirror.completed.update(row["previous"])
        with patch.object(flow, "attune_position", (0, 0, 0)):
            need(not flow.on_talk(target, qid).rules and not flow.open, "MSQ offer outside interaction range")
        start = flow.on_talk(target, qid)
        need(not start.rules and qid in flow.open, "MSQ offer did not open or granted early")
        for scene in site["scenes"]:
            step = flow.on_scene_return(qid, scene, 0, [1, 0, 0] if scene == 0 else [0, 0])
            if scene != site["scenes"][-1]:
                need(not step.rules, "MSQ offer submitted before final scene")
        need(len(step.rules) == 1 and all(step.rules[0].get(k) == value for k, value in
             dict(type="quest-op", op="accept", questId=qid, seq=0, npc=site["actor"],
                  instance=site["instance"], scene=site["scenes"][-1], scenes=site["scenes"]).items())
             and qid not in mirror.active and qid not in mirror.completed,
             "MSQ offer request or client-owned progression")
        return {"ids": sorted(routes), "request": qid}


def catalog(folder, only=None):
    sys.path.insert(0, str(folder / FRONT))
    import content_profiles as menu
    import bridge_front as bf
    need(bf.ffl is not None and Path(bf.ffl.fp.__file__).resolve() == folder / "work/lane-flight/flight_packets.py",
         "flight dependency unavailable")
    need(bf.dwr is not None and bf.dwr.dfn is not None and bf.ddr is not None and bf.dsas is not None,
         "duty integration unavailable")
    probe = dict(type="duty-result", op="list", action="state", accepted=True, unlocked=[{"cfc": 4}])
    for cfc, (territory, row) in DUTIES.items():
        info = bf.ddr.load_duty_info(cfc) or {}
        need(info.get("territory") == territory and
             bf.dwr.content_rows(dict(probe, unlocked=[{"cfc": cfc}])) == {row},
             f"isolated catalog cannot resolve duty {cfc}")
    for module in (bf.evf, bf.evf.sf, bf.qtr, bf.stn, bf.qbp):
        need(module is not None and Path(module.__file__).resolve().parent == folder / FRONT,
             "front quest dependency unavailable or loaded from another build")
    need(menu._ROOT == folder and menu._DATA == ROOT / "data/original-client", "wrong resolver root")
    defaults = {**menu.arr_profile._COMMON, "OF_STARTER_APPEARANCE": "1",
                "OF_LOGIN_ATTUNE": "acs", "OF_ATTUNE_CAST": "acs"}
    need(menu.resolve(defaults) == {}, "default session changed")
    cases = {name: {menu.SELECTOR: name} for name in menu.PROFILES}
    cases.update({name: {menu.CONTENT: name} for name in menu.CHAPTER_PROFILES})
    need(len(cases) == len(menu.PROFILES) + len(menu.CHAPTER_PROFILES), "duplicate profile name")
    need((EARLY.keys() | LATE | THUNDER_CHECKS | {"chapters-batch", "chapters-jobs", "arr-handoff", "tidal-check"}) <= cases.keys(), "missing named service checks")
    if only:
        need(set(only) <= cases.keys(), "unknown selected profile")
        cases = {name: cases[name] for name in only}
    observed = {}
    for name, request in cases.items():
        result = menu.resolve({**defaults, **request})
        need(result.get("OF_QUEST_LOCK_INTERIM") == "0", name + " temporary skills")
        if name.endswith("-sastasha-check"):
            old = menu.resolve({**defaults, menu.SELECTOR: name.removesuffix("-check")})
            need(result == {**old, **EARLY_FLAGS, "OF_DUTY_SASTASHA_GATE": "1", "OF_DUTY_EOBJ_HANDLER": "coral", "OF_DUTY_ENTER_ARG": "1",
                            "OF_SASTASHA_PRESENCE": "1", "OF_E27_LOOT_COFFERS": "1", "OF_DUTY_WIRE": "spawnid,acs-late,finder"}, name + " changed route")
        else:
            need(not ({"OF_DUTY_SASTASHA_GATE", "OF_DUTY_EOBJ_HANDLER", "OF_DUTY_ENTER_ARG", "OF_SASTASHA_PRESENCE", "OF_E27_LOOT_COFFERS"} & result.keys()), name + " leaked probe")
        if name.endswith(("-tamtara-check", "-copperbell-check")):
            old = menu.resolve({**defaults, menu.SELECTOR: name.removesuffix("-check")})
            cfc = 2 if name.endswith("-tamtara-check") else 3
            wire = f"spawnid,acs-late,finder,finder-929,finder-only-{cfc}"
            combat = {**EARLY_FLAGS, "OF_DUTY_CAST_TRIAL": "1"}
            if cfc == 3:
                combat["OF_COPPERBELL_ARENA"] = "1"
            need(result == {**old, **combat, "OF_DUTY_WIRE": wire, "OF_CITY_FLIGHT": "1", "OF_CITY_FLIGHT_CONFIRM": "1"}, name + " changed progression")
            tk = bf.dwr.tokens({**defaults, **result})
            need(bf.dwr.dfn._allowed_selection(tk, (cfc,)) and
                 not bf.dwr.dfn._allowed_selection(tk, (cfc, 4)), name + " selection filter unavailable")
        else:
            need(not ({"OF_CITY_FLIGHT", "OF_CITY_FLIGHT_CONFIRM"} & result.keys()), name + " leaked city desk")
        admitted = None
        if name in ("chapters-batch", "chapters-jobs"):
            admitted = check_batch(menu, bf, {**defaults, **request}, result)
        elif name in EARLY or name in LATE or name in THUNDER_CHECKS or name in ("arr-handoff", "tidal-check"):
            admitted = check_plans(menu, bf, name, {**defaults, **request}, result)
        observed[name] = hashlib.sha256(json.dumps([result, admitted], sort_keys=True).encode()).hexdigest()
    return observed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("session")
    parser.add_argument("--worker", choices=("project", "isolated"))
    parser.add_argument("--only", action="append", help="Compare just a named profile (repeatable)")
    args = parser.parse_args()
    session = location(args.session)
    pin = verify_helpers(session)
    if args.worker:
        print(json.dumps(catalog(ROOT if args.worker == "project" else session, args.only)))
        return
    results = []
    for side in ("project", "isolated"):
        cmd = [sys.executable, "-I", "-S", "-B", "-X", "utf8", str(Path(__file__).resolve()),
               args.session, "--worker", side]
        for name in args.only or ():
            cmd.extend(("--only", name))
        clean = {k: v for k, v in os.environ.items() if not k.upper().startswith("OF_")}
        results.append(json.loads(subprocess.check_output(cmd, cwd=ROOT, env=clean, timeout=240)))
    a, b = results
    need(a == b, "profile differences: " + ", ".join(k for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k)))
    need(pin == verify_helpers(session), "session changed during verification")
    scope = "selected" if args.only else "isolated"
    print(f"PASS {len(a)} {scope} profiles match project, default unchanged, no service started")


if __name__ == "__main__":
    main()
