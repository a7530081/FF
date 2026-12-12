"""Audit four untrusted R10 gzip streams against local TC EXD rows and disassembled quest bytecode."""
from collections import Counter, defaultdict
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
PACK=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/enemies/data"
sys.path.insert(0,str(ROOT/"work/codex/systems/gold-saucer/activities"))
from native import Exh,load_page,read_col,read
def get_hook():
    spec=importlib.util.spec_from_file_location("directors",ROOT/"work/codex/expansion-handoff/director-families/verify.py")
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod.inspect_hook
inspect_hook=get_hook()
ids={13:[66276,69398],19:[65797,65824],50:[65992,65993],54:[65627,65683],5061:[70058]}
targets=set(sum(ids.values(),[]))
reverse_only=[]
tables={}
manifest={}
for name in ("dossiers","constants","spawn_links","typed_parameter_hints"):
    f=PACK/f"quest_battle_{name}.jsonl.gz"
    rows=defaultdict(list);count=0
    with gzip.open(f,"rt",encoding="utf8") as stream:
        for count,line in enumerate(stream,1):
            row=json.loads(line);n=row["quest_battle_id"]
            if n in ids or targets.intersection(row["quest_ids"]):
                if n not in ids:
                    reverse_only.append(dict(source=name,number=n,line=count,quests=row["quest_ids"],owner=row.get("quest_reference_raw")))
                    continue
                assert set(row["quest_ids"])==set(ids[n])
                rows[n].append((count,row))
    manifest[name]=dict(file=f.name,rows=count,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
    tables[name]=rows
header,_,_,native=load_page("QuestBattle",0)
qbs={r[0]:r for r in native}
assert 5061 not in qbs and all(not tables[k][5061] for k in tables)
quest=read("Quest",[0,1])
instances=read("InstanceContent",[8]);cfc=read("ContentFinderCondition",[1,3,43])
bnames=read("BNpcName",[0]);bbases=read("BNpcBase",[0]);actions=read("Action",[0])
summary={}
for n,pairs in ids.items():
    linked=instances[n][0]
    assert cfc[linked][1]==n
    row=dict(quests=[],instance=dict(cfc=linked,zone=cfc[linked][0],name=cfc[linked][2]),sources={})
    summary[n]=row
    for q in pairs:
        source=ROOT/f"data/story/scenes/{q}.json"
        if source.exists():
            scene=json.loads(source.read_bytes());assert scene["defines"]["QUESTBATTLE0"]["value"]==n
            raw=(ROOT.parent/"nj4h96"/scene["source"]["raw"]).read_bytes()
            hook,guards=inspect_hook(raw,"QUESTBATTLE0")
            row["quests"].append(dict(id=q,name=quest[q][0],script=quest[q][1],hook=hook,guards=guards))
        else:
            row["quests"].append(dict(id=q,name=quest[q][0],script=quest[q][1],existingProjection=False))
    for key,groups in tables.items():
        lines=groups[n];row["sources"][key]=dict(count=len(lines),firstLine=lines[0][0] if lines else None,lastLine=lines[-1][0] if lines else None)
    if n==5061:continue
    rid,off,_,_,body=qbs[n]
    _,d=tables["dossiers"][n][0]
    assert [d[k] for k in ("quest_reference_raw","quest_battle_scene","time_limit_raw","level_sync")]==[read_col(header,body,i) for i in range(4)]
    assert d["page_row_offset"]==off and d["source_page"].lower()=="exd/questbattle_0.exd"
    constants={r["slot"]:r for _,r in tables["constants"][n]}
    assert d["nonempty_slots"]==list(constants.values()) and len(constants)==d["named_parameter_count"]
    for slot,r in constants.items():
        assert r["symbol_raw_index"]==4+slot and r["value_raw_index"]==224+slot
        assert r["symbol"]==read_col(header,body,4+slot) and r["value"]==read_col(header,body,224+slot)
        assert r["source_page"]==d["source_page"] and r["page_row_offset"]==off
    links=[r for _,r in tables["spawn_links"][n]]
    assert set(d["spawn_link_ids"])=={r["link_id"] for r in links}
    for r in links:
        c=constants[r["slot"]]
        assert (r["symbol"],r["instance_id"])==(c["symbol"],c["value"])
        assert r["bnpc_base_id"] in bbases and bnames[r["bnpc_name_id"]][0]==r["name_tw"]
        assert r["current_TW_spawn_verified"] is False
    hints=Counter()
    for _,r in tables["typed_parameter_hints"][n]:
        c=constants[r["slot"]]
        assert (r["symbol"],r["value"])==(c["symbol"],c["value"])
        assert r["resolution"]=="lexical_namespace_hint_not_runtime_consumer_proof"
        if r["namespace_hint"]=="Action":
            assert r["referenced_row_exists"] and r["value"] in actions
        else:
            assert r["namespace_hint"]=="layout_instance" and not r["referenced_row_exists"]
        hints[r["namespace_hint"]]+=1
    row.update(ownerRaw=d["quest_reference_raw"],ownerMatches= d["quest_reference_raw"] in pairs,offset=off,
        legacyLayers=sorted({r["legacy_layer"] for r in links}),hintKinds=hints,
        r10ScheduleVerified=d["original_server_spawn_order_or_schedule_verified"],currentSpawnVerified=sum(r["current_TW_spawn_verified"] for r in links))
assert summary[5061]["instance"]==dict(cfc=867,zone=1052,name="拉哈布雷亞討伐戰")
assert reverse_only==[dict(source="dossiers",number=49,line=50,quests=[65824],owner=65824)]
assert read_col(header,qbs[49][4],0)==65824
print(json.dumps(dict(files=manifest,cases=summary,reverseOnly=reverse_only),ensure_ascii=False,indent=2))
