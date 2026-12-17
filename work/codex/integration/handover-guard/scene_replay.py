"""Offline event-router checks for two direct item trades, without a client or a socket."""
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / "data/original-client"
sys.path.insert(0, str(ROOT / "work/original-client-run"))
for key in tuple(os.environ):
    if key.startswith("OF_"):
        del os.environ[key]
os.environ.update(OF_SCENES_NEW="1", OF_QUEST_VARS="1", OF_QUEST_ALLOW_HANDOVER="1",
                  OF_QUEST_REPORT_TRADE="1", OF_QUEST_ITEM_RECEIPTS="1")
import event_flow as ev

CASES = {
    65864: (66159, 140, 3629834, 1002061, 1, 2000368),
    66225: (65950, 128, 1673081, 1000972, 2, 2000520),
}


def setup(quest, entry=None):
    previous, zone, site, npc, scene, item = CASES[quest]
    plans = ev.QuestPlans.load(DATA / "quests/playable.json")
    scenes = ev.sf.SceneDocs(DATA / "quests/scenes")
    mirror = ev.QuestMirror()
    mirror.level, mirror.completed = 20, {previous}
    mirror.apply_entry(entry or dict(slot=0, quest=quest, seq=255, vars=[0, 16, 0, 0, 0, 0]))
    return ev.EventFlow(ev.NpcTable.load(DATA / f"npcs/{zone}.json"), plans, mirror, scene_docs=scenes)


def require(value, action):
    if not value:
        raise ValueError(action)


def start(f, q, expected):
    step = f.on_talk((1 << 32) | CASES[q][2], q)
    require(not step.rules and q in f.open and f.open[q].ctx["run"].cur == expected, (q, expected, step.notes))


def trade(f, q, item):
    scene = CASES[q][4]
    start(f, q, scene)
    op, = f.on_scene_return(q, scene, 0, [1, item, 1, 0, 0, 0]).rules
    require(op["op"] == "hand-over" and op["raw"] == [1, item, 1, 0], (q, "handover"))
    return op


def complete(f, q, scene):
    op, = f.on_scene_return(q, scene + 1, 0, [1, 0, 0]).rules
    require((op["op"], op["npc"], op["questId"], op["choice"]) ==
            ("complete", CASES[q][3], q, 0), (q, "complete"))
    return op


def prepare(q):
    _, _, _, npc, scene, item = CASES[q]
    f = setup(q)
    start(f, q, scene)
    require(not f.on_scene_return(q, scene, 0, [0, 0, 0]).rules and not f.open, (q, "cancel trade"))
    f = setup(q)
    op = trade(f, q, item)
    require((op["questId"], op["seq"], op["npc"]) == (q, 255, npc), (q, "receiver"))
    require([x["eventItemId"] for x in op["items"]] == [item, item], (q, "descriptor pair"))
    # Supply a synthetic success to obtain the exact next request for the standalone host.
    # replay() below repeats this with its real response and checks equality.
    entry = dict(slot=0, quest=q, seq=255, vars=[0, 16, 0, 0, 0, 0])
    if q == 66225:
        entry["reportTradeConfirmed"] = npc
    f.on_rules(dict(type="quest-result", op="hand-over", ctx=op["ctx"], questId=q, accepted=True, entry=entry))
    return dict(trade=op, wrong=trade(setup(q), q, 2999999), complete=complete(f, q, scene))


def replay(q, sent, returned):
    _, _, _, npc, scene, item = CASES[q]
    f = setup(q)
    require(trade(f, q, 2999999) == sent["wrong"], (q, "negative request"))
    refusal = f.on_rules(returned["wrong"])
    require(not f.open and not refusal.rules and not returned["wrong"]["accepted"], (q, "refused"))
    for cancel in (False, True):
        f = setup(q)
        require(trade(f, q, item) == sent["trade"], (q, "request"))
        step = f.on_rules(returned["trade"])
        require(not step.rules and f.open[q].ctx["run"].cur == scene + 1, (q, "open reward"))
        if cancel:
            require(not f.on_scene_return(q, scene + 1, 0, [0, 0, 0]).rules and not f.open, (q, "cancel reward"))
            # After a cancelled reward, 66225 resumes directly, 65864 repeats its verified trade.
            expected = scene + (q == 66225)
            start(f, q, expected)
            f = setup(q, returned["trade"]["entry"])
            if q == 66225:
                start(f, q, expected)
            else:
                retry = trade(f, q, item)
                require(retry == sent["trade"], (q, "same trade"))
                f.on_rules(returned["retry"])
        final = complete(f, q, scene)
        if not cancel:
            require(final == sent["complete"], (q, "settlement request"))
        # ctx is per interaction, so a resumed reward has a new correlation ID.
        response = dict(returned["complete"], ctx=final["ctx"])
        require(response["accepted"] and response["cleared"], (q, "settled"))
        f.on_rules(response)
        require(not f.open and q not in f.mirror.active and q in f.mirror.completed, (q, "completed"))


def main(mode):
    path = ROOT / "work/e27/suite/handover-guard/proposal"
    if mode == "prepare":
        requests = {str(q): prepare(q) for q in CASES}
        (path / "scene-requests.json").write_text(json.dumps(requests), encoding="utf-8")
    elif mode == "replay":
        sent = json.loads((path / "scene-requests.json").read_bytes())
        received = json.loads((path / "scene-results.json").read_bytes())
        for q in CASES:
            replay(q, sent[str(q)], received[str(q)])
    else:
        raise ValueError("expected prepare or replay")
    print(f"{mode}: PASS 65864 and 66225 offline scene checks")


if __name__ == "__main__":
    main(*sys.argv[1:])
