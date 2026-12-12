"""Cross-check previous placements against TC Quest, Level, LVB and planevent.
No service execution, no runtime activation inference.
"""
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "duty-batch"))
import verify as batch

layout = batch.module(WORK / "sb-base/68060-intro")
# old plan, stage, NPC, instance, territory, slot, scene, layer, offset, LVB set
CASES = {
    68014: ("sb-base/object-routes",255,1023650,7010345,613,18,21,131423,52704,127095),
    69151: ("shb-base/multi-talk",255,1029755,7935016,815,13,16,243721,42708,154385),
    69916: ("ew-base/multi-talk",255,1038780,8948946,962,42,44,262922,62376,257034),
    69996: ("ew-base/object-branches",255,1041157,8961175,960,19,25,263467,21748,257085),
    70908: ("dt-base/six-returns",3,1054612,11860973,1191,9,11,295180,52392,276999),
}


def sha(buf):
    return hashlib.sha256(buf).hexdigest()


def check(n, q, levels):
    folder,stage,npc,instance,zone,slot,scene,layer_id,offset,set_id = CASES[n]
    source = WORK / folder / "verified.json"
    previous = batch.read(source)
    assert previous["synthetic"] and not previous["registered"] and not previous["live"]
    plan, = [p for p in previous["plans"] if p["Id"] == n]
    step, = [s for s in plan["Steps"] if s["Stage"] == stage]
    assert step["Actor"] == dict(Npc=npc,Level=instance,Area=zone,Slot=slot)
    assert step["Scenes"] == [scene]
    placement = previous["placements"][str(n)]
    if stage == 255:
        assert step["Kind"] == "report" and q["TargetEnd"] == npc
        assert [x[2] for x in step["Calls"]][-2:] == ["QuestReward","QuestCompleted"]
    else:
        assert step["Kind"] == "unresolved" and q["TargetEnd"] == 1054616
    slots = [i for i in range(64) if q.get(f"QuestListenerParams[{i}].Listener") == npc]
    assert slots == [slot]
    prefix = f"QuestListenerParams[{slot}]."
    listener = {k[len(prefix):]:v for k,v in q.items() if k.startswith(prefix) and v}
    assert listener["ActorSpawnSeq"] == stage
    assert listener["ConditionBool"] and listener["VisibleBool"]
    assert any(q[f"QuestParams[{i}].ScriptArg"] == npc for i in range(50))
    path,buf,lvb,sets,layers = layout.area_layout(zone)
    u32 = layout.local.u32
    candidates = []
    for layer in layers:
        for obj in layer.get("objects",[]):
            at = obj["at"]
            if obj["id"] == instance or (u32(buf,at) == 8 and u32(buf,at+48) == npc):
                candidates.append((layer,obj))
    assert len(candidates) == 1, ("OPEN ambiguous or absent placement",n,len(candidates))
    layer,obj = candidates[0]
    stem,suffix = q["Id"].rsplit("_",1)
    assert int(suffix) == n-65536
    expected = "QST_"+stem+("_001" if n == 70908 else "")
    assert (layer["name"],layer["id"],obj["id"],obj["at"]) == (expected,layer_id,instance,offset)
    assert (u32(buf,offset),u32(buf,offset+4),u32(buf,offset+48)) == (8,instance,npc)
    ref = layer["at"] + u32(buf,layer["at"]+20)
    assert struct.unpack_from("<4I",buf,ref) == (1,12,1,set_id)
    assert sets[set_id] == zone
    pos = struct.unpack_from("<3f",buf,offset+12)
    open_items = ["runtime-activation","host-confirmation","live"]
    if stage == 255:
        level = levels[instance]
        assert (level["Type"],level["Object"],level["Territory"]) == (8,npc,zone)
        delta = math.dist(pos,[level[k] for k in "XYZ"])
        assert delta < .0005
        location = dict(type="Level+layout",level=instance,distance=delta)
    else:
        assert instance not in levels
        assert placement == [[npc,instance,expected,offset,"layout-only",list(pos)]]
        marker = q["TodoParams[2].ToDoLocation[0]"]
        m = levels[marker]
        assert (marker,m["Type"],m["Object"],m["Territory"]) == (11860975,51,0,zone)
        dxz = math.hypot(pos[0]-m["X"],pos[2]-m["Z"])
        dy = abs(pos[1]-m["Y"])
        assert 3 < dxz < 4 and 13 < dy < 14
        location = dict(type="layout-only",level=None,marker=marker,horizontal=dxz,vertical=dy)
        open_items += ["missing-Level","search-result","stage-2-dispatch"]
    if n == 69151:
        assert placement == dict(candidate=instance,source=69152,active=False)
    if n == 69916:
        assert placement["marker"] == q["TodoParams[5].ToDoLocation[0]"] == 9033357
    if n == 69996:
        alt = placement["alternate"]
        assert (alt["seq"],alt["id"],alt["slots"]) == (255,2012796,[20])
        assert q["QuestListenerParams[20].Listener"] == 2012796
        open_items.append("portal-versus-receiver")
    return dict(quest=n,script=q["Id"],previous=source.relative_to(WORK).as_posix(),
                base=previous["base"],previousSha256=sha(source.read_bytes()),scene=scene,
                stage=stage,slot=slot,listener=listener,instance=instance,position=pos,
                source=path,layoutSha256=sha(buf),lvbSha256=sha(lvb),offset=offset,
                layer=expected,layerId=layer_id,layerSet=set_id,territory=zone,
                zoneMatches=len(candidates),location=location,open=open_items)


def collect():
    if not __debug__:
        raise RuntimeError("assertions required")
    levels = layout.u.native("Level",{case[3] for case in CASES.values()} | {11860975})
    quests = layout.u.native("Quest",set(CASES))
    records = [check(n,quests[n],levels) for n in CASES]
    return dict(enabled=False,registered=False,live=False,replayed=False,records=records)


if __name__ == "__main__":
    data = collect()
    (HERE / "verified.json").write_text(json.dumps(data,indent=1)+"\n", encoding="utf8",newline="\n")
    print("Static placements:",len(data["records"]),"runtime activation OPEN")
