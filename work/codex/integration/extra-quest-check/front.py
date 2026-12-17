"""Replay local UI requests through the isolated host. No connection to a network or real client."""
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import os
import sys

if not __debug__:
    raise RuntimeError("Enable assertions for this check")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "work/e27/suite/extra-quest-check"
Q = 67149
sys.path.insert(0, str(ROOT / "work/original-client-run"))
import test_expansion_quests as ui
import expansion_quests as ex

def replay(receipts):
    env = dict(ui.ENV)
    env[ex.SWITCH] = str(Q)
    with patch.dict(os.environ, env), patch.object(ui, "ENV", env):
        with patch.dict(os.environ, {"OF_E27_EXPANSION_NPCS":"0"}):
            assert ex.ids()==() and ui.ef.NpcTable.runtime_path(str(ui.DATA),398) is None
        with patch.dict(os.environ, {"OF_E27_HW_398":"0"}):
            assert ex.ids()==()
        assert ex.ids()==(Q,)
        test = ui.ExpansionTests()
        test.setUpClass()
        assert test.added == [Q]
        test.setUp()
        try:
            rows=test.routes[Q]["steps"]
            first,row=test.flow_at(Q)
            first.mirror.completed.clear()
            assert first.table.by_instance[row["instance"]] not in first.table.visible(first.mirror,first.plans)
            result = []
            for choice,item in enumerate(test.routes[Q]["optionalItems"]):
                mirror = None
                for i,row in enumerate(rows):
                    flow,_=test.flow_at(Q,i,mirror)
                    mirror=flow.mirror
                    npc=flow.table.by_instance[row["instance"]]
                    assert npc in flow.table.visible(mirror,flow.plans)
                    request=test.deliver(flow,Q,row,choice=item if i==2 else None)
                    assert request.get("choice")== (choice if i==2 else None)
                    reply=test.reply(request) if receipts is None else receipts[len(result)]
                    assert reply["questId"]==Q and reply["op"]==row["op"] and reply["ctx"]==request["ctx"]
                    assert reply["accepted"] is True
                    step=flow.on_rules(reply)
                    assert step.finished==[Q] and sum(p[0]=="EventFinish" for p in step.packets)==1,step.notes
                    duplicate=flow.on_rules(reply)
                    assert duplicate.ignored_reply and not duplicate.packets
                    if i<2:
                        assert mirror.active[Q]["seq"]==rows[i+1]["seq"] and Q not in mirror.completed
                    else:
                        assert Q in mirror.completed and Q not in mirror.active
                    result.append(request)
            assert len(result)==15
            return result
        finally:
            test.doCleanups()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--receipts",action="store_true")
    args=parser.parse_args()
    inp=OUT/"requests.json"
    if args.receipts:
        receipts=json.loads((OUT/"receipts.json").read_bytes())
        assert len(receipts)==15
        assert replay(receipts)==json.loads(inp.read_bytes())
        print("PASS 15 real replies replayed, 15 duplicates ignored, 5 final completions.")
    else:
        requests=replay(None)
        inp.write_bytes(json.dumps(requests,indent=2).encode("utf-8"))
        print("PASS 15 event-flow messages generated from 20 simulated scene callbacks.")

if __name__=="__main__":
    main()
