"""Match native territory-event predicates using control flow and archived TC sheet rows."""
import gzip
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODEX = HERE.parents[1]
spec = importlib.util.spec_from_file_location("ultima_source", HERE.parent / "ultima-return/verify.py")
source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)

BASE = "BASE_ID_TERRITORY_TYPE"
HEADER = [("SELF",5,0,"GetQuestId"), ("CALL",5,2,2), ("SELF",6,1,"GetQuestSequence"),
          ("MOVE",8,5,0), ("CALL",6,3,2)]
FALSE_END = [("LOADBOOL",7,0,0), ("RETURN",7,2,0), ("RETURN",0,1,0)]


def selector(ops, pc, subject):
    """Return symbol and mismatch destination of a direct equality dispatch."""
    if pc + 3 > len(ops):
        return None
    get, eq, jump = ops[pc:pc+3]
    if (get[:3] == ("GETTABLE",7,0) and isinstance(get[3],str)
            and eq == ("EQ",0,subject,7) and jump[0] == "JMP"
            and pc + 3 <= jump[2] < len(ops)):
        return get[3],jump[2]
    return None


def player_condition(ops, pc, fallback, table):
    if ops[pc:pc+2] == [("LOADBOOL",7,1,0),("RETURN",7,2,0)]:
        return {"predicate":"always"}
    if pc + 20 > len(ops) or selector(ops,pc,2) != ("OBJ_KIND_PC",pc+18):
        return None
    symbol, bit = ops[pc+5][3], ops[pc+10][2]
    zone = table.get(symbol)
    if not isinstance(symbol,str) or not symbol.startswith("TERRITORYTYPE") or not zone:
        return None
    if type(bit) is not int or not 1 <= bit <= 8:
        return None
    middle = [("SELF",7,0,"GetCurrentTerritoryType"),("CALL",7,2,2),("GETTABLE",8,0,symbol),
              ("EQ",0,7,8),("JMP",0,fallback,0),("SELF",8,1,"GetQuestBitFlag8"),("MOVE",10,5,0),
              ("LOADK",11,bit,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,pc+15,0),
              ("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0),("JMP",0,fallback,0),
              ("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    if ops[pc+3:pc+20] != middle or ops[pc+12][3] is not False:
        return None
    return {"predicate":"territory_and_unset_bit","territory":zone,"bit":bit,"territorySymbol":symbol}


def reachable(ops, table, seqs):
    if ops[:5] != HEADER or ops[-3:] != FALSE_END:
        return {}
    fallback = len(ops)-3
    result = {}
    seen = set()
    pos = 5
    while branch := selector(ops,pos,6):
        name, next_stage = branch
        seq = seqs.get(name)
        # An earlier unresolved comparison may hide every following stage.
        if seq is None or name in table and seq != table[name]:
            break
        if seq not in seen:
            base_pc = pos + 3
            while (base_pc < next_stage and (label := selector(ops,base_pc,3))):
                base, mismatch = label
                if base == BASE:
                    condition = player_condition(ops,base_pc+3,fallback,table)
                    if condition and base not in table and "OBJ_KIND_PC" not in table:
                        result[base_pc] = dict(stage=seq,stagePc=pos,basePc=base_pc,**condition)
                    break
                if base not in table or table[base] == 5020000:
                    break
                base_pc = mismatch
        seen.add(seq)
        pos = next_stage
    return result


def callbacks(raw):
    functions = {f.path:f for f in source.iter_protos(source.parse(raw))}
    for f in functions.values():
        parent = source.instructions(f)
        for first, second in zip(parent,parent[1:]):
            if (first[0] == "CLOSURE" and second[:3] == ("SETTABLE",0,"IsAcceptEvent")
                    and second[3] == first[1]):
                yield functions[f"{f.path}.{first[2]}"]


def collect():
    index = source.read(HERE.parent / "objective-args/sources.json")
    globals_ = source.native("EventSystemDefine",{428,476})
    assert [(globals_[i]["Column0"],globals_[i]["Column1"]) for i in (428,476)] == [(BASE,5020000),("OBJ_KIND_PC",1)]
    seqs = {r["Column0"]:r["Column1"] for r in source.native("QuestSystemDefine",set(range(25))).values()}
    programs = {}
    for key, src in index.items():
        raw = (source.ROOT.parent / "nj4h96" / src["raw"]).read_bytes()
        if BASE.encode() not in raw:
            continue
        assert hashlib.sha256(raw).hexdigest() == src["sha256"]
        hits = []
        for fn in callbacks(raw):
            if BASE not in fn.consts:
                continue
            ops = source.instructions(fn)
            sites = [i for i in range(len(ops)) if (b:=selector(ops,i,3)) and b[0] == BASE]
            if sites:
                hits.append((fn,ops,sites))
        if hits:
            programs[int(key)] = hits
    fields = {f"QuestParams[{i}].{col}" for i in range(50) for col in ("ScriptInstruction","ScriptArg")}
    fields.update(f"QuestListenerParams[{i}].{col}" for i in range(64) for col in ("Listener","ActorSpawnSeq","ActorDespawnSeq"))
    fields.update(f"TodoParams[{i}].{col}" for i in range(24) for col in ("ToDoCompleteSeq","ToDoLocation[0]"))
    quests = source.native("Quest",set(programs),fields)
    rows, unknown = [], []
    for q, hits in programs.items():
        native = quests[q]
        table = source.params(native,"QuestParams",50,"ScriptArg")
        for fn, ops, sites in hits:
            matched = reachable(ops,table,seqs) if len(hits)==1 and fn.nparams==5 else {}
            for pc in sites:
                row = matched.get(pc)
                if not row:
                    unknown.append([q,fn.path,pc,"control flow or predicate"]); continue
                seq = row["stage"]
                slots = [i for i in range(64) if native[f"QuestListenerParams[{i}].Listener"] == 5020000
                         and native[f"QuestListenerParams[{i}].ActorSpawnSeq"] == seq]
                if len(slots)!=1:
                    unknown.append([q,fn.path,pc,"no unique listener"]); continue
                slot, = slots
                levels = [[i,native[f"TodoParams[{i}].ToDoLocation[0]"]] for i in range(24)
                          if native[f"TodoParams[{i}].ToDoCompleteSeq"]==seq and native[f"TodoParams[{i}].ToDoLocation[0]"]]
                src = index[str(q)]
                rows.append(dict(quest=q,version=src["version"],raw=src["raw"],sha256=src["sha256"],function=fn.path,
                                 listenerSlot=slot,despawn=native[f"QuestListenerParams[{slot}].ActorDespawnSeq"],levels=levels,**row))
    ids = {n for r in rows for _,n in r["levels"]}
    levels = source.native("Level",ids,{"Territory","Type","Object","Radius","X","Y","Z"})
    zones = {r["territory"] for r in rows if "territory" in r}
    assert set(source.native("TerritoryType",zones,{"PlaceName"})) == zones
    r10 = source.ROOT.parent / "FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/quest_execution/data/quest_progress_execution.jsonl.gz"
    by_quest = {}
    for r in rows:
        by_quest.setdefault(r["quest"],[]).append(r)
    with gzip.open(r10,"rt",encoding="utf8") as stream:
        for line,text in enumerate(stream,1):
            ref = json.loads(text)
            for r in by_quest.get(ref["quest_id"],[]):
                seq = r["stage"]
                listener = next((s for s in ref["raw_listeners"] if s["slot"]==r["listenerSlot"]),{})
                r["r10"] = dict(line=line,sourceMatches=r["sha256"] in ref["callback_source_hashes"],
                                listenerMatches=[listener.get(k) for k in ("listener_raw","actor_spawn_seq","actor_despawn_seq")]==[5020000,seq,r["despawn"]],
                                hasRouteStep=any(s["sequence"]==seq for s in ref["steps"]),
                                officialProgress=ref["official_server_progression_verified"])
    assert len({(r["quest"],r["stage"]) for r in rows}) == len(rows)
    return dict(scope=len(index),withSites=len(programs),branches=len(rows)+len(unknown),matched=rows,open=unknown,
                markerRows=levels,byPredicate=Counter(r["predicate"] for r in rows))

