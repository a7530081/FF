"""Audit expansion duty identities and propose numeric cast geometry only.

Only user-supplied numerical evidence is read. No remote calls, save data,
runtime scripts, inferred spawns, clear grants or modifications outside HERE.
"""
from __future__ import annotations

import argparse
import gzip
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / "data/original-client"
E27 = DATA / "duties"
READINESS = HERE.parent / "expansion-duty/readiness.json"
R10 = ROOT.parent / "FFXIV_TW73_R10_2026-12-10"
TC = ROOT.parent / "素材提取/named_tables/exd"
ACTORS = "modules/enemies/data/actor_action_declarations.jsonl.gz"
ACTIONS = "modules/jobs/data/actions.jsonl.gz"
SNAPS = {"bossmod_global73", "reborn_global73"}
SCHEMA = "encounter-bridge-v1"
INDEX = "encounters.json"
HEADERS = {
    "Action": "94c1bd096ec5d747e376d86a8a6c860428555a4811423e2379a0563a5855f80d",
    "BNpcBase": "16fefa46af7acff88e5de7e2cd09ba4db31f5333780a96ad09c3d61a48f71261",
    "BNpcName": "3792f3ab9a9ab56e7efc87ca6a2b5753c43c7a524d0cb6ee547b99f1ca68159b",
    "Omen": "3725f8b77c52a863cee0bda4ad11af9028de6c65007ca5aa69d792dfc8646c5d",
}


def check(condition, issue):
    if not condition:
        raise ValueError(issue)


def path(p):
    check(p == p.resolve() and p.is_relative_to(ROOT.parent), f"untrusted path {p.name}")
    return p


def obj(p):
    return json.loads(path(p).read_bytes())


def records(name):
    with gzip.open(path(R10 / name), "rt", encoding="utf-8-sig") as stream:
        for line in stream:
            yield json.loads(line)


def native(name, keys):
    """Use the repository's bounded reader and reject silent layout changes."""
    src = path(ROOT / "tools/job_audit")
    check(sha256(path(TC / f"{name}.exh").read_bytes()).hexdigest() == HEADERS[name],
          f"recheck {name}.exh")
    sys.path.insert(0, str(src))
    try:
        import local_excel as ex
        check(Path(ex.__file__).resolve() == src / "local_excel.py", "wrong reader")
        schema = src / "schemas" if name == "Action" else None
        return ex.read_sheet(TC, name, schema, row_ids=set(keys)).rows
    finally:
        sys.path.pop(0)


def linked_sources(candidates, body, cfc):
    """No cross-duty sharing, especially between normal and harder variants."""
    if not candidates or not all(m["group_type"] == "CFC" and
                                 m["group_id"] == m["cfc_id"] == cfc for m in candidates):
        return False
    return any(m["class_qualified"].split(".")[-1] in body["modules"] for m in candidates)


def action_candidates(bodies):
    catalog = defaultdict(lambda: defaultdict(lambda: defaultdict(set)))
    for record in records(ACTORS):
        s = record["snapshot"]
        if s not in SNAPS or not record["is_global73_era"] or record["source_parse_has_error"]:
            continue
        cand = record["encounter_candidates"]
        if not cand:
            continue
        cfc = cand[0]["cfc_id"]
        key = cfc, record["bnpc_base_id"]
        body = bodies.get(key)
        if body is None or not linked_sources(cand, body, cfc):
            continue
        catalog[key][record["action_id"]][s].add(
            (record["cast_seconds_candidate"], record["target_raw"]))
    return catalog


def corroborated(src, fields):
    if set(src) != SNAPS:
        return "one-source"
    votes = set().union(*src.values())
    if len(votes) != 1:
        return "conflicting-declarations"
    sec, target = next(iter(votes))
    if fields is None:
        return "missing-tc-action"
    if fields["IsPlayerAction"] or fields["IsPvP"] or fields["AffectsPosition"]:
        return "pvp-job-or-movement"
    if fields["StatusGainSelf"]:
        return "requires-status"
    if sec is None or sec != fields["Cast100ms"] / 10:
        return "different-cast-time"
    if sec == 0:
        return "instant"
    if sec < 1 or sec > 20:
        return "unreviewed-duration"
    if not fields["Name"]:
        return "unnamed"
    return None


def source_bodies(rows, catalogue):
    """Do not turn a territory observation into a spawn, victory or boss order."""
    output, bodies = [], {}
    for r in rows:
        c = r["cfc"]
        reg, zone, ic = r["state"], r["zone"], r["content"]
        d = catalogue[c]
        check((d["territoryType"], d["members"]["totalPlayers"], d["instanceContent"]["id"]) ==
              (zone, r["party"], ic),
              f"CFC {c} territory or party")
        record = dict(cfc=c, zone=zone, content=ic, party=r["party"], tag=r["tag"], state=reg,
                      encounterGroups=r["encounterGroups"], victoryBound=r["victoryBound"],
                      flow=None, bodies=[], open=["spawns", "phase-order", "effect-tuning",
                                                 "clear-event", "loot", "client"])
        output.append(record)
        file = path(E27 / f'e27-{r["tag"]}/cfc-{c}.json')
        if reg != "registered-inert":
            check(not file.is_file(), f"recheck held CFC {c}")
            record["open"].insert(0, "body-identity")
            continue
        v = obj(file)
        check((v["cfc"], v["territoryType"], v["instanceContent"], v["party"]["total"]) ==
              (c, zone, ic, r["party"]), f"CFC {c} e27 mismatch")
        check(not v["registration"]["enabled"] and not v["completion"]["enabled"] and
              v["completion"]["finalDeathBinding"] is None, f"CFC {c} binding changed")
        flow = v["flow"]
        record["flow"] = {k: flow[k] for k in ("bgm", "winBgm", "cutsceneRow", "lgbEventRange", "clearExp")}
        b = v["boss"]
        denied = {(a["bnpcNameId"], a["bnpcBase"]) for a in (b["helperBodiesWithBossNames"] or [])}
        actors = [*(b["midBosses"] or []), b["finalBody"]]
        bases = Counter(a["bnpcBase"] for a in actors)
        names = Counter(a["bnpcNameId"] for a in actors)
        for a in actors:
            n, base = a["bnpcNameId"], a["bnpcBase"]
            modules = sorted({m["moduleClass"] for m in (b["bossmodReference"] or [])
                              if m["recordNameId"] == n and m["recordBase"] == base and
                              str(m["nameID"]).rstrip("u") == str(n)})
            body = dict(name=n, base=base, model=a["modelChara"], rank=a["rank"],
                        label=a["displayName"], modules=modules,
                        role="final" if a is actors[-1] else "mid", moves=[], held={})
            record["bodies"].append(body)
            if (n, base) in denied or body["model"] == 480 or body["rank"] <= 0:
                body["open"] = "helper"
            elif bases[base] > 1 or names[n] > 1:
                body["open"] = "ambiguous-body"
            elif len(modules) != 1:
                body["open"] = "no-unique-corroborated-module"
            else:
                bodies[c, base] = body
    all_bodies = [a for r in output for a in r["bodies"]]
    bn = native("BNpcName", (a["name"] for a in all_bodies))
    bb = native("BNpcBase", (a["base"] for a in all_bodies))
    for a in all_bodies:
        x = bb[a["base"]]
        check((bn[a["name"]]["Column0"], x["Column3"], x["Column10"]) ==
              (a.pop("label"), a["model"], a["rank"]), f"body mismatch {a['name']}/{a['base']}")
    return output, bodies


def footprint(src, f, omen):
    """Only direct shapes. Exclude self-centred do-nothing visuals and proxies."""
    sec, target = next(iter(next(iter(src.values()))))
    ty, reach, radius = f["CastType"], f["Range"], f["EffectRange"]
    if not 0 < radius <= 120 or not 0 <= reach <= 120:
        return None
    # A raw ground point does not tell us who chooses it. A helper or group
    # effect must not turn into a direct player hit.
    if target != "self" or f["AttackType"] not in (1, 2, 3, 4, 5) or not f["Omen"]:
        return None
    angle = inner = width = 0
    if ty in (3, 13) and reach == 0:
        m = re.search(r"fan(\d{3})", omen)
        if not m or not 0 < int(m[1]) <= 360:
            return None
        angle = int(m[1])
    elif ty == 2 and reach == 0 and f["Omen"] == 1 and radius <= 20:
        # Same centre as the caster. This is an avoidable telegraph, unlike
        # the large non-telegraphed type 2 attacks used by older ARR trials.
        pass
    elif ty == 10 and reach == 0:
        m = re.fullmatch(r"gl_(?:circle|sircle|sicle)_?(\d{2})(\d{2})_?[a-z0-9]+", omen)
        if not m or int(m[1]) != radius or not 0 < int(m[2]) < radius:
            return None
        inner = int(m[2])
    elif ty in (4, 12) and f["Omen"] == 2 and reach == 0:
        width = f["XAxisModifier"]
        if not 0 < width < 2 * radius:
            return None
    else:
        return None
    return dict(type=ty, seconds=sec, recast=f["Recast100ms"]/10, range=radius,
                angle=angle, width=width, inner=inner, omen=f["Omen"], attackType=f["AttackType"])


def compile_moves(rows, bodies):
    source = action_candidates(bodies)
    ids = {i for actions in source.values() for i in actions}
    actions = native("Action", ids)
    omens = native("Omen", (r["Omen"] for r in actions.values() if r["Omen"]))
    seen = set()
    columns = ["Name", "Cast100ms", "Recast100ms", "CastType", "Range", "EffectRange",
               "XAxisModifier", "AttackType", "Omen", "IsPvP", "IsPlayerAction", "AffectsPosition"]
    for action in records(ACTIONS):
        i = action["action_id"]
        if i in ids and i in actions:
            check(i not in seen and all(actions[i][k] == action["fields"][k] for k in columns),
                  f"TC action mismatch {i}")
            seen.add(i)
    check(seen == set(actions), "unlinked TC action")
    for key, a in bodies.items():
        reasons = defaultdict(list)
        for i, links in sorted(source.get(key, {}).items()):
            f = actions.get(i)
            issue = corroborated(links, f)
            if issue:
                reasons[issue].append(i)
                continue
            m = footprint(links, f, omens.get(f["Omen"], {}).get("Column0", ""))
            if m is None:
                reasons["unsupported-or-ambiguous-shape"].append(i)
                continue
            a["moves"].append({"action": i, **m})
        a["held"] = dict(sorted(reasons.items()))
        if not a["moves"]:
            a["open"] = "no-supported-casts" if reasons else "no-matching-declarations"

    kits, total = [], Counter()
    for row in rows:
        for actor in row["bodies"]:
            total.update({reason: len(ids) for reason, ids in actor["held"].items()})
            if not actor["moves"]:
                continue
            kit = {k: row[k] for k in ("cfc", "zone", "content", "party")}
            kit.update({k: actor[k] for k in ("name", "base", "model", "rank", "role", "moves")})
            kits.append(kit)
    return kits, dict(sorted(total.items()))


def harder_duties(catalogue):
    # These are separate identities. An ARR extreme encounter never borrows its
    # regular counterpart's scripted casts, victory or reward semantics.
    src = path(ROOT / "src/Reimagined.Runs/DutyDifficultyReferences.cs").read_text("utf-8-sig")
    kinds = {"savage", "extreme", "ultimate", "unreal", "chaotic", "criterion_savage"}
    arr_extreme = [63, 64, 65, 67, 68, 73, 78, 80]
    refs = {c: "extreme" for c in arr_extreme}
    refs.update({c: "savage" for c in range(103, 107)})
    for kind, ids in re.findall(r'Add\("(\w+)",([\d,\s]+)\);', src):
        if kind in kinds:
            for value in ids.split(","):
                if value.strip():
                    check(int(value) not in refs, "duplicate difficulty")
                    refs[int(value)] = kind
    result = []
    for c, kind in sorted(refs.items()):
        duty = catalogue[c]
        row = dict(cfc=c, zone=duty["territoryType"], kind=kind,
                   state="catalogue-only", candidates=[])
        if c in arr_extreme:
            data = obj(DATA / f"encounters/e28-x2-d2/{c}.json")
            check(not data["enabled"] and not data["registered"], f"review CFC {c}")
            b = data["x_d2"]
            names = b["winCondition"]["finalBnpcNames"]
            for a in b["abilities"]:
                tc = a.get("tcAction") or {}
                if a["ownerBnpcName"] in names and tc.get("tcRow") and tc.get("tcName"):
                    row["candidates"].append([a["ownerBnpcName"], a["casterOid"],
                                              tc["actionId"], tc["castSec"]])
            row["relativeEvents"] = len(b["timeline"]["entries"])
        result.append(row)
    return result


def generate():
    catalogue = {d["id"]: d for d in obj(DATA / "catalogue/duties.json")["duties"]}
    rows, bodies = source_bodies(obj(READINESS)["rows"], catalogue)
    kits, held = compile_moves(rows, bodies)
    harder = harder_duties(catalogue)
    live = obj(DATA / "spawns/encounters/duty-cast-rules.json")["duties"]
    active = [dict(cfc=d["cfc"], zone=d["territory"], adapter=d["adapter"],
                   actors=[dict(instance=a["instance"], name=a["name"], base=a["base"],
                                casts=[m["action"] for m in a["casts"]]) for a in d["actors"]]) for d in live]
    check(not ({d["cfc"] for d in active} & {d["cfc"] for d in rows+harder}), "scope changed")
    stats = dict(duties=len(rows), e27Inert=sum(bool(r["flow"]) for r in rows),
                 bodies=sum(len(r["bodies"]) for r in rows), heldByReason=held,
                 candidateDuties=len({k["cfc"] for k in kits}), candidateBodies=len(kits),
                 candidateCasts=sum(len(k["moves"]) for k in kits), highEnd=len(harder),
                 configuredDuties=len(active), configuredActors=sum(len(d["actors"]) for d in active),
                 configuredSteps=sum(len(a["casts"]) for d in active for a in d["actors"]))
    return dict(schema=SCHEMA, summary=stats, optIn=active, candidatesOnly=rows, highEnd=harder)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="refresh the local index under encounter-bridge")
    args = parser.parse_args()
    index = generate()
    dest = path(HERE / INDEX)
    # One compact line per duty keeps the generated diff local.
    parts = []
    for key, value in index.items():
        if isinstance(value, list):
            body = ",\n".join(json.dumps(r, separators=(",", ":")) for r in value)
            contents = "[\n" + body + "\n]"
        else:
            contents = json.dumps(value, sort_keys=True)
        parts.append(json.dumps(key) + ": " + contents)
    data = "{\n" + ",\n".join(parts) + "\n}\n"
    check(json.loads(data) == index, "json changed")
    if args.write:
        dest.write_text(data, encoding="ascii", newline="\n")
    else:
        check(dest.read_text("ascii") == data, "stale encounter index")
    print(index["summary"])


if __name__ == "__main__":
    main()
