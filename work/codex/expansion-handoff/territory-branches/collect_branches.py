"""Verify dispatch paths for the sites that the strict first pass left unresolved."""
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "territory-callbacks"
sys.path.insert(0, str(PREV))
import collect_native as old

src = old.source
ARCHIVE = src.ROOT.parent / "nj4h96"
ROUTES = src.ROOT.parent / "FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/quest_execution/data/quest_progress_execution.jsonl.gz"
COLUMNS = ("Listener","ConditionValue","Behavior","ActorSpawnSeq","ActorDespawnSeq","QuestUInt8A",
           "ConditionType","ConditionOperator","VisibleBool","ConditionBool","ItemBool","AnnounceBool",
           "BehaviorBool","AcceptBool","QualifiedBool","CanTargetBool")


def path_to(ops, pc, table, seqs):
    assert ops[:5] == old.HEADER and ops[-3:] == old.FALSE_END
    assert old.selector(ops,pc,3)[0] == old.BASE
    assert not {old.BASE, "OBJ_KIND_PC", "SEQ_0", "BASE_ID_PLAYER"} & table.keys()
    pos, guard, previous, bypass = 5, None, [], []
    while pos < pc:
        name, after = old.selector(ops,pos,6)
        assert after > pos and (name == "SEQ_0" or name in seqs and table.get(name,seqs[name]) == seqs[name])
        if pc < after:
            guard = (pos,name,seqs[name])
            x = pos + 3
            while x < pc:
                sym, dest = old.selector(ops,x,3)
                value = 5010000 if sym=="BASE_ID_PLAYER" else table[sym]
                assert dest <= pc and value != 5020000
                bypass.append([x,sym,value,dest])
                x = dest
            assert x == pc
            break
        previous.append([pos,name,after])
        pos = after
    skipped = [name for _,name,_ in previous]
    assert guard is not None or pos == pc
    return guard, previous, bypass, "SEQ_0" in skipped


def analyze(q, fn, pc, meta, quest, seqs):
    path = (ARCHIVE / meta["raw"]).resolve()
    assert (ARCHIVE/"raw/luac").resolve() in path.parents and path.suffix == ".luac"
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == meta["sha256"]
    f, = old.callbacks(raw)
    assert f.path == fn and f.nparams == 5
    ops = src.instructions(f)
    table = src.params(quest,"QuestParams",50,"ScriptArg")
    guard, prev, bypass, needs = path_to(ops,pc,table,seqs)
    listeners = {i:{c:quest[f"QuestListenerParams[{i}].{c}"] for c in COLUMNS}
                 for i in range(64) if quest[f"QuestListenerParams[{i}].Listener"] == 5020000}
    if guard:
        stage = guard[2]
        slots = [i for i,x in listeners.items() if x["ActorSpawnSeq"] == stage]
        if len(slots) == 1:
            assert needs
            kind = "conditional"
        else:
            assert (q,pc,stage,slots) == (66726,328,8,[39,42]) and not needs
            assert listeners[39] == listeners[42]
            kind = "duplicate"
    else:
        assert q in (66055,66057,66196,66572)
        slots = list(listeners)
        single, = slots
        assert not listeners[single]["ConditionBool"]
        stage = listeners[single]["ActorSpawnSeq"]
        kind = "unguarded"
    assert stage not in [seqs.get(s) for _,s,_ in prev]
    fallback = len(ops)-3
    if (q,pc) == (66055,83):
        assert old.selector(ops,106,6) == ("SEQ_FINISH",fallback)
        assert table.get("SEQ_FINISH",255) == seqs["SEQ_FINISH"] == 255 != stage
        fallback = 106
    condition = old.player_condition(ops,pc+3,fallback,table)
    assert condition is not None
    return dict(quest=q,version=meta["version"],raw=meta["raw"],sha256=meta["sha256"],function=fn,
                basePc=pc,guard=guard,priorMismatch=prev,skippedActors=bypass,needsSeqZero=needs,
                stage=stage,slots=slots,despawn=[listeners[i]["ActorDespawnSeq"] for i in slots],
                conditionBool=[listeners[i]["ConditionBool"] for i in slots],category=kind,**condition)


def collect():
    previous = src.read(PREV/"verified.json")
    index = src.read(HERE.parent/"objective-args/sources.json")
    event = src.native("EventSystemDefine",None)
    defs = src.native("QuestSystemDefine",None)
    assert [(event[i]["Column0"],event[i]["Column1"]) for i in (427,428,476)] == [
        ("BASE_ID_PLAYER",5010000),(old.BASE,5020000),("OBJ_KIND_PC",1)]
    seqs = {r["Column0"]:r["Column1"] for r in defs.values()}
    assert len(defs)==74 and seqs["SEQ_OFFER"]==0 and "SEQ_0" not in seqs
    assert all(r["Column0"] != "SEQ_0" for r in event.values())
    assert all(r[2]!="SEQ_0" for r in src.read(ARCHIVE/"tables/QuestDefineClient.json")["rows"])
    ids = {q for q,*_ in previous["open"]}
    fields = {f"QuestParams[{i}].{c}" for i in range(50) for c in ("ScriptInstruction","ScriptArg")}
    fields.update(f"QuestListenerParams[{i}].{c}" for i in range(64) for c in COLUMNS)
    quests = src.native("Quest",ids,fields)
    rows = [analyze(q,fn,pc,index[str(q)],quests[q],seqs) for q,fn,pc,_ in previous["open"]]
    zones = {r["territory"] for r in rows if "territory" in r}
    assert set(src.native("TerritoryType",zones,{"PlaceName"})) == zones
    by_quest = defaultdict(list)
    for row in rows:
        by_quest[row["quest"]].append(row)
    with gzip.open(ROUTES,"rt",encoding="utf8") as stream:
        for line,text in enumerate(stream,1):
            ref = json.loads(text)
            for r in by_quest.get(ref["quest_id"],[]):
                assert "r10" not in r
                covers = {s["slot"]:s for s in ref["raw_listeners"]}
                matched = [i for i,end in zip(r["slots"],r["despawn"])
                           if [covers.get(i,{}).get(c) for c in ("listener_raw","actor_spawn_seq","actor_despawn_seq")]
                           == [5020000,r["stage"],end]]
                r["r10"] = dict(line=line,sourceMatches=r["sha256"] in ref["callback_source_hashes"],
                                slotsMatched=matched,hasStep=any(s["sequence"]==r["stage"] for s in ref["steps"]),
                                officialProgress=ref["official_server_progression_verified"])
    assert all(r["r10"]["slotsMatched"]==r["slots"] and r["r10"]["sourceMatches"]
               and r["r10"]["officialProgress"] is False for r in rows)
    counts = Counter(r["category"] for r in rows)
    assert counts == {"conditional":154,"duplicate":1,"unguarded":4}
    all_rows = previous["matched"] + rows
    assert len({(r["quest"],r["stage"]) for r in all_rows}) == len(all_rows) == 237
    return previous["matched"], dict(quests=len(ids),byKind=counts,
        conditionalPredicates=Counter(r["predicate"] for r in rows if r["category"]=="conditional"),
        seqZeroRequired=sum(r["needsSeqZero"] for r in rows),
        absentFromSteps=sum(not r["r10"]["hasStep"] for r in rows),rows=rows)
