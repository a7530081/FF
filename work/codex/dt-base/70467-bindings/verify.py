"""Static check of the native 70467 character bindings. No replay, registration or execution of game code."""
from pathlib import Path
import hashlib
import json
import struct
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
HAND = WORK / "expansion-handoff"
EXD = WORK.parents[1].parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd"
OLD = HERE.parent / "encounter-routes/verified.json"
QUEST = 70467
sys.path.insert(0, str(HAND / "duty-batch"))
import verify as batch


def check(valid, context):
    if not valid:
        raise ValueError(context)


def parse_define(header, data, quest):
    """EXH variant 2. Each subrow has a big-endian id and a fixed part.
    String offsets are relative to the shared pool after all subrows.
    """
    check(header[:4] == b"EXHF" and data[:4] == b"EXDF", "table signature")
    fixed, columns, pages, langs = struct.unpack_from(">4H", header, 6)
    check((fixed, columns, pages, langs, header[17]) == (8, 2, 1, 1, 2), "unexpected QuestDefineClient format")
    check(struct.unpack_from(">4H", header, 32) == (0, 0, 7, 4), "expected string and uint32")
    page, span = struct.unpack_from(">II", header, 40)
    check(page == 0 and page <= quest < page + span, "quest outside page")
    index_size, body_size = struct.unpack_from(">II", data, 8)
    start = 32 + index_size
    check(index_size % 8 == 0 and start + body_size == len(data), "EXD index or body size")
    offsets = [off for row, off in struct.iter_unpack(">II", data[32:start]) if row == quest]
    check(len(offsets) == 1, "missing or duplicate row")
    offset = offsets[0]
    check(start <= offset <= len(data) - 6, "row offset")
    size, count = struct.unpack_from(">IH", data, offset)
    stride = 2 + fixed
    pool = count * stride
    body = data[offset+6:offset+6+size]
    check(count > 0 and pool < size == len(body), "row or string pool truncated")
    values, ids = {}, set()
    for i in range(count):
        sid, delta, value = struct.unpack_from(">HII", body, i * stride)
        p = pool + delta
        check(sid not in ids and p < size and (p == pool or body[p-1] == 0), "bad subrow id or string offset")
        ids.add(sid)
        end = body.find(b"\0", p)
        check(end > p, "empty or unterminated symbol")
        symbol = body[p:end].decode("ascii")
        check(symbol not in values, "duplicate symbol")
        values[symbol] = (sid, value)
    return dict(offset=offset, size=size, subrows=count), values


def collect():
    header = (EXD / "QuestDefineClient.exh").read_bytes()
    data = (EXD / "QuestDefineClient_0.exd").read_bytes()
    row, extra = parse_define(header, data, QUEST)
    old = batch.read(OLD)
    prior = old["placements"][str(QUEST)]["unconfirmedBindings"]
    plan, = [p for p in old["plans"] if p["Id"] == QUEST]
    check(len(prior) == 8, "expected eight earlier provisional bindings")
    source = batch.module(HAND / "short-main")
    _, quest, proposal, _, _, ops, params, _, digest = next(source.sources([QUEST]))
    check(not proposal["enabled"] and digest == plan["Sha"], "changed proposal or script")
    check(len(params) == 50 and not (set(prior) & set(params)), "base QuestParams changed")
    check(set(prior) == {k for k in extra if k.startswith("BIND_ACTOR_")}, "binding symbol set changed")
    # Derive every bound position directly from a script argument before comparing the earlier plan.
    rows, original = [], []
    for stage, scene in ((1, 11), (255, 36)):
        step, = [s for s in plan["Steps"] if s["Stage"] == stage]
        check(step["Scenes"] == [scene], "scene assignment changed")
        calls = ops[f"OnScene{scene:05d}"]
        actors = []
        for pc, op in enumerate(calls):
            if op[0] != "SELF" or op[3] != "BindCharacter":
                continue
            arg, invoke = calls[pc+1:pc+3]
            check(arg[:3] == ("GETTABLE", op[1]+2, 0) and invoke[:3] == ("CALL", op[1], 3), (scene, pc))
            symbol = arg[3]
            if symbol in params:
                check(symbol not in extra, "ambiguous binding source")
                sid, level = None, params[symbol]
            else:
                sid, level = extra[symbol]
            loc = source.u.native("Level", {level})[level]
            check((loc["Type"], loc["Territory"]) == (8, 1191), (symbol, level))
            npc = loc["Object"]
            slot, = [i for i in range(64) if quest[f"QuestListenerParams[{i}].Listener"] == npc
                     and quest[f"QuestListenerParams[{i}].ActorSpawnSeq"] == stage]
            actor = dict(Npc=npc, Level=level, Area=loc["Territory"], Slot=slot)
            actors.append(actor)
            evidence = dict(stage=stage, scene=scene, pc=pc, symbol=symbol, subrow=sid, **actor)
            if sid is None:
                original.append(evidence)
            else:
                check(prior[symbol] == level, (symbol, "prior level mismatch", prior[symbol], level))
                rows.append(evidence)
        check(actors == step["Bound"], (scene, "bound actors differ from earlier plan"))
    check(len(rows) == 8 and {v["symbol"] for v in rows} == set(prior), "incomplete script coverage")
    check(len(original) == 2, "unexpected number of base parameters")
    return dict(quest=QUEST, previousBase=old["base"], previous=OLD.relative_to(WORK).as_posix(),
                previousSha256=hashlib.sha256(OLD.read_bytes()).hexdigest(), scriptSha256=digest,
                source="named_tables/exd/QuestDefineClient_0.exd", headerSha256=hashlib.sha256(header).hexdigest(),
                dataSha256=hashlib.sha256(data).hexdigest(), row=row, matched=len(rows), differences=[],
                bindings=rows, baseBindings=original, live=False, registered=False, replayed=False,
                open=["actual-scene-dispatch", "live-actor-activation", "host-binding-confirmation"])


if __name__ == "__main__":
    result = collect()
    (HERE / "verified.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf8", newline="\n")
    print("70467 confirmed", result["matched"], "additional bindings. No live run.")
