"""Join one registered MSQ operation to local, immutable synthetic test receipts. No host launch."""
from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[4]
TABLE = Path("data/original-client/quests/msq-batch")
RESULTS = Path("work/e27/suite/results")
TOOLS = Path("tools/quest_routes")
HOST = Path("work/codex/integration/msq-host")
DEFAULT = "msq-host-1ae78bcc573940349b8b7702f9371c74"
BASE = {"msq-host-b62083ef2ad84daea026134d2503f348": "msq-host-e17ba20c50544837a4486bfb5d7c8a53"}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def check(ok, why):
    if not ok:
        raise ValueError(why)


def read(rel):
    p = ROOT / rel
    check(ROOT in p.parents and p.resolve() == p, "unexpected file location")
    if not p.is_file():
        raise FileNotFoundError(rel.as_posix())
    check(p.stat().st_size < 12_000_000, "oversize evidence")
    return p.read_bytes()


def directory(name):
    check(re.fullmatch(r"msq-host-[0-9a-f]{32}", name), "invalid result id")
    return RESULTS / name


@lru_cache(None)
def catalog():
    raw = read(TABLE / "index.json").replace(b"\r\n", b"\n")
    index = json.loads(raw)
    check(index["schema"] == 1 and index["count"] == 724, "unknown catalog")
    return sha(raw), {r["version"]: r for r in index["versions"]}


@lru_cache(None)
def volume(version):
    check(re.fullmatch("[2-7]x", version), "unknown version")
    meta = catalog()[1][version]
    raw = read(TABLE / (version + ".json")).replace(b"\r\n", b"\n")
    check(sha(raw) == meta["sha256"], "volume hash mismatch")
    v = json.loads(raw)
    rows = {row["id"]: row for row in v["quests"]}
    check(v["version"] == version and len(rows) == len(v["quests"]) == meta["count"], "bad volume")
    return rows


@lru_cache(None)
def adapter():
    path = ROOT / TOOLS
    check(path.resolve() == path and (path / "msq_batch.py").resolve() == path / "msq_batch.py",
          "unexpected compiler path")
    sys.path.insert(0, str(path))
    try:
        # Actor projections import this helper lazily, after the temporary path is gone.
        import ambient_expansion
        check(Path(ambient_expansion.__file__).resolve() == path / "ambient_expansion.py",
              "unexpected appearance reader")
        import msq_batch
        check(Path(msq_batch.__file__).resolve() == path / "msq_batch.py", "unexpected compiler")
        return msq_batch, msq_batch.providers()
    finally:
        sys.path.pop(0)


def unique(rows, qid):
    found = [r for r in rows if r["id"] == qid]
    check(len(found) == 1, f"expected one row for {qid}")
    return found[0]


@lru_cache(None)
def baseline(name, expected=None):
    b = read(directory(name) / "baseline.json")
    check(not expected or sha(b) == expected, "baseline digest mismatch")
    doc = json.loads(b)
    check(doc["schema"] == 1 and len({r["id"] for r in doc["rows"]}) == len(doc["rows"]) == 723,
          "incomplete baseline")
    return doc


@lru_cache(maxsize=1)
def source_tools():
    """Optional diagnostic readers. Never install these as route providers."""
    path = ROOT / TOOLS
    names = ("msq_battle_location", "msq_battle_resident", "msq_trail_items")
    check(path.resolve() == path and all((path / (n + ".py")).resolve() == path / (n + ".py") for n in names),
          "unexpected source tool path")
    sys.path.insert(0, str(path))
    try:
        import msq_battle_location
        import msq_battle_resident
        import msq_trail_items
        tools = msq_battle_location, msq_battle_resident, msq_trail_items
        check(all(Path(m.__file__).resolve() == path / (n + ".py") for m, n in zip(tools, names)),
              "unexpected source tool")
        return tools
    finally:
        sys.path.pop(0)


def hints(ctx, seq):
    """Keep a location and the first stopped sequence distinct, even for the same quest."""
    sources = {}
    if ctx["story"].get("content", {}).get("questBattles"):
        instance, resident, _ = source_tools()
        arenas = [dict(family=family, atStop=(r["seq"] == seq if r["seq"] is not None else None),
                       **{k: r[k] for k in ("battle", "cfc", "territory", "seq", "scene")})
                  for family, loc in (("instance", instance), ("resident", resident)) for r in loc.locations(ctx)]
        if arenas:
            sources["battleLocations"] = arenas
            # Map each objective to its own entry, not the first blocked step.
            # Never infer victory from a listener or a matching territory alone.
            events = []
            for row in ctx["story"]["objectives"]["sequences"]:
                stage = row["seq"]
                if stage in (0, 255):
                    continue
                listeners = {a["id"] for a in row["listeners"] if a["role"] != "present"}
                prompts = sorted({(a["battle"], a["scene"]) for a in arenas if a["seq"] == stage})
                if prompts:
                    role = "battle-prompt" if len(prompts) == 1 else "ambiguous-prompt"
                elif 5020000 in listeners and any(a["seq"] == stage - 1 for a in arenas):
                    role = "post-battle-arrival"
                elif any(a["seq"] is not None and stage < a["seq"] for a in arenas):
                    role = "before-battle"
                else:
                    continue
                events.append(dict(sequence=stage, role=role, prompts=prompts))
            if events:
                sources["battleStages"] = events
    if ctx["id"] == 68009:
        _, _, trail = source_tools()
        item = trail.project(ctx)
        if item:
            sources["item"] = dict(id=item["item"], territory=item["territory"],
                                   rangeId=item["use"]["rangeId"], handoffs=len(item["trades"]),
                                   unresolved=item["unresolved"])
    return sources


def verified(file, digest):
    b = read(file)
    check(sha(b) == digest, "receipt digest mismatch")
    return json.loads(b)


def receipt(name, qid, expected=None, visited=(), *, reader=verified):
    # Unchanged quests can legitimately be older than dozens of releases.
    # Walk each distinct directory once and verify every hash and carried row.
    seen = set(visited)
    doc = baseline(name, expected)
    while True:
        check(name not in seen, "invalid evidence chain")
        seen.add(name)
        s = unique(doc["rows"], qid)
        file = directory(BASE.get(name, name)) / ("summary.json" if name in BASE else "delta.json")
        ev = reader(file, doc["evidenceHash"])
        check(ev["profile"] == "chapters-batch" and all(ev[k] == doc[k] for k in
              ("stage", "release", "profileHash", "modules", "catalogHash")), "inconsistent evidence")
        if name in BASE:
            row = unique(ev["rows"], qid)
        else:
            matches = [r for r in ev["changes"] if r["id"] == qid]
            if not matches:
                prior = baseline(ev["baseline"], ev["baselineHash"])
                check(unique(prior["rows"], qid) == s and prior["evidenceHash"] == ev["priorEvidenceHash"],
                      "unverified carried result")
                name, doc = ev["baseline"], prior
                continue
            check(len(matches) == 1, "duplicate delta")
            row = matches[0]["now"]
        check(row["id"] == qid and row["fault"] is None and row["stoppedAt"] == s["stop"] and
              all(row[k] == s[k] for k in ("blocker", "accepted", "paid")), "receipt row mismatch")
        return file, ev["release"], row, {}


def focus(name, qid):
    file = directory(name) / "focus.json"
    ev = json.loads(read(file))
    view = ev["result"]
    row = ev["steps"]
    check(ev["catalogHash"] == catalog()[0], "stale focused catalog")
    check(view["mode"] == "focus" and view["result"] == name and ev["profile"] == "chapters-batch"
          and ev["liveClient"] is False and view["quest"] == row["id"] == qid, "wrong focused test")
    check(re.fullmatch(r"v2-[a-z0-9_-]{6,40}", view["stage"]), "invalid stage")
    manifest = json.loads(read(RESULTS.parent / view["stage"] / "package/manifest.json"))
    check(view["release"] == manifest["release"] and len(ev["modules"]) == 5 and
          all(manifest["sha256"][k] == v for k, v in ev["modules"].items()), "mismatched host")
    return file, view["release"], row, view


def line(file, token):
    lines = read(file).decode("utf-8-sig").splitlines()
    n = next((n for n, s in enumerate(lines, 1) if token in s), None)
    return f"{file.as_posix()}:{n}" if n else None


def projection(ctx, modules, seq, reason):
    """Trace this one compiler call only. Never trace player sessions or invoke a game."""
    batch, providers = modules
    paths = {str(Path(m.__file__).resolve()) for m in (batch, *providers)}
    picked = []

    def trace(fr, event, arg):
        if fr.f_code.co_filename not in paths:
            return None
        # Exception propagation may visit several frames. Preserve the innermost specific check.
        fn = fr.f_code.co_name
        at_branch = event == "exception" and str(arg[1]) == reason and fn != "_need"
        at_return = event == "return" and fn == "unbound_content" and arg == reason
        if at_return or (at_branch and fr.f_locals.get("seq", seq) == seq):
            picked.append(f"{Path(fr.f_code.co_filename).relative_to(ROOT).as_posix()}:{fr.f_lineno}")
        return trace

    previous = sys.gettrace()
    try:
        if reason and previous is None:
            sys.settrace(trace)
        compiled = batch.compile_row(ctx, providers)
    finally:
        sys.settrace(previous)
    if not picked and reason == "final-objective":
        picked.append(line(TOOLS / "msq_batch.py", 'blocked(255, "final-objective")'))
    return compiled, next((v for v in picked if v), None)


def source_info(stage, original):
    sites = [dict(s, origin="compiled") for s in stage["sites"]]
    if not sites:
        for k, typ, actor in (("targetEnpc", "npc", "enpcBaseId"), ("targetEobj", "eobj", "eobjId")):
            for v in original.get(k, []) or []:
                if not isinstance(v, dict):
                    continue
                sites.append(dict(origin="source-only", kind=typ, actor=v.get(actor),
                    instance=v.get("instanceId") or v.get("levelRow"), territory=v.get("territoryId"),
                    position=v.get("position"), scenes=[]))
    scenes = sorted({s["scene"] for s in original.get("scenes", []) or []
                     if isinstance(s, dict) and isinstance(s.get("scene"), int)})
    items = sorted({i["id"] for todo in original.get("todos", []) or []
                    for i in todo.get("textMacros", []) or [] if i.get("sheet") == "EventItem" and i.get("id")})
    return {"objective": original["type"], "sites": sites, "sourceScenes": scenes, "eventItems": items}


def locate(qid, name=DEFAULT, focus_id=None, requested=None, *, reader=verified, compact=False):
    check(type(qid) is int and 65536 <= qid <= 99999, "invalid quest id")
    check(qid != 66726, "66726 uses the dedicated crown-host probe")
    batch, providers = adapter()
    index = batch.inventory(ROOT)
    check(qid in index, "outside the generic MSQ set")
    version = batch.VERSIONS[index[qid][0].split("-")[0]]
    quest = volume(version)[qid]
    details = {}
    try:
        if focus_id:
            file, release, row, details = focus(focus_id, qid)
        else:
            check(baseline(name)["catalogHash"] == catalog()[0], "stale catalog; request fresh evidence")
            file, release, row, details = receipt(name, qid, reader=reader)
        origin = file.as_posix()
    except FileNotFoundError:
        if focus_id or name != DEFAULT:
            raise
        row, release, origin = None, None, None
    seq = row["stoppedAt"] if row else None
    if row and row["paid"]:
        seq = 255
    if requested is not None:
        check(any(s["seq"] == requested for s in quest["steps"]), "sequence missing from this quest")
    if seq is None:
        seq = requested if requested is not None else next((s["seq"] for s in quest["steps"] if s["block"]), 0)
    stage = next(s for s in quest["steps"] if s["seq"] == seq)
    code = row["blocker"] if row else None
    kind = details.get("source") or ("manifest" if stage["block"] else "placement" if code in
        {"territory-unavailable", "no-reachable-floor", "no-distant-floor"} else "host" if code else None)
    ctx = batch.context(ROOT, qid)
    if compact:
        compiled, branch = batch.compile_row(ctx, providers), None
    else:
        compiled, branch = projection(ctx, (batch, providers), seq, stage["block"])
    check(compiled == quest, "source differs from compiled catalog; regenerate before attributing a cause")
    original = next(s for s in ctx["definition"]["steps"] if s["seq"] == seq)
    if not compact and kind == "placement" and code:
        branch = line(HOST / "Session.cs", '"' + code.split("/")[-1] + '"')
    if row and not focus_id and kind == "manifest":
        check(code == "manifest/" + stage["block"], "observed stop differs from current manifest")
    if compact:
        return dict(quest=qid, sequence=seq, release=release, receipt=origin, source=kind,
                    paid=row["paid"] if row else None, code=code or stage["block"] or None,
                    sourceHints=hints(ctx, seq) if stage["block"] else {})
    progress = row["progress"] if row else []
    state = details.get("status") or ("catalog-only" if not row else "paid" if row["paid"] else "open")
    return dict(quest=qid, version=version, status=state, requested=requested, release=release, receipt=origin,
        accepted=row["accepted"] if row else None, paid=row["paid"] if row else None,
        requestedCompleted=(None if not row or requested is None else any(s["seq"] == requested for s in progress)),
        lastSuccess=progress[-1] if progress else None, sequence=seq, source=kind,
        code=details.get("code") or code or stage["block"] or None, hostCode=details.get("hostCode"),
        refusalSite=branch, stopCheck=line(HOST / "Actions.cs", 'ev.Blocker="manifest/') if stage["block"] else None,
        observedInClient=False, sourceHints=hints(ctx, seq) if stage["block"] else {}, **source_info(stage, original))


DUTY_RECEIPTS = [
    ("msq-host-9a48c94543ea48d8ababf7ace319f630",
     "71d620f022ad7b4230f4e1fb5ab61289034aed40645aed8660d14ddee1bb65a7",
     [(67890, 219, 6, 4, 6), (69945, 789, 4, 4, 6)]),
    ("msq-host-f8c42a352f304fa0bbac27cfeae42293",
     "ff98f13669c8fef5ec4fb05d172b86bef4fec66fa96868452a28e581c55f5256",
     [(67780, 171, 5, 4, 3),
      (67878, 182, 3, 4, 6),
      (68836, 676, 4, 4, 6),
      (68856, 657, 2, 8, 1),
      (69210, 692, 2, 4, 6),
      (69305, 714, 2, 4, 6),
      (69547, 746, 4, 4, 6),
      (69598, 777, 3, 4, 6),
      (69973, 787, 2, 4, 6),
      (70430, 832, 4, 8, 1),
      (70065, 844, 1, 4, 6),
      (70210, 896, 3, 4, 6),
      (70427, 824, 1, 4, 6)]),
]


@lru_cache(maxsize=1)
def supplemental_index():
    # Only explicitly catalogued local receipts. No scanning player or run folders.
    items = json.loads(read(Path("work/codex/integration/msq-triage/supplemental.json")))
    for qid in (67180, 68085):
        items.append(dict(quest=qid, kind="chapter-solo",
                          run="msq-host-8b9f841ae18b4ae582f9c12ff5321912",
                          sha256="b6d7def791b4cbb56f5cdf76b8afda8f9c5acffc018d806b27942c82ac745a5d"))
    for run, digest, bindings in DUTY_RECEIPTS:
        for qid, cfc, seq, party, count in bindings:
            items.append(dict(quest=qid, kind="duty-steps", run=run, sha256=digest,
                              binding=(cfc, seq, party, count)))
    check(len(items) == len({r["quest"] for r in items}), "duplicate supplemental quest")
    return {r["quest"]: r for r in items}


def supplemental(qid, name, *, reader=None):
    ref = supplemental_index().get(qid)
    if not ref:
        return None
    mode, run = ref["kind"], ref["run"]
    check(mode in ("water", "deep-water", "ruby-dive", "water-batch", "duty-steps", "chapter-solo"), "unsupported supplemental kind")
    file = directory(run) / (mode + ".json")
    try:
        ev = (reader or verified)(file, ref["sha256"])
        view = ev["result"] if mode == "water" else ev
        if mode == "chapter-solo":
            check(ev["synthetic"] is True and ev["verifiedCombat"] is False and
                  ev["flag"] == "OF_CHAPTER_SOLO" and [r["id"] for r in ev["results"]] == [67180, 68085] and
                  all(r["paid"] is True and r["replayDenied"] is True and r["denied"] >= 15
                      for r in ev["results"]), "invalid chapter solo receipt")
        else:
            check(view["schema"] == 1 and view["mode"] == mode and
                  (mode == "duty-steps" or ev["syntheticScenes"] is True), "unexpected supplemental test")
        check(ev["liveClient"] is False and re.fullmatch(r"v2-[a-z0-9_-]{6,40}", view["stage"]),
              "unexpected supplemental test")
        manifest = json.loads(read(RESULTS.parent / view["stage"] / "package/manifest.json"))
    except FileNotFoundError:
        return {"status": "unavailable"}
    check(view["release"] == manifest["release"] and len(ev["modules"]) == 5 and
          all(manifest["sha256"][k] == v for k, v in ev["modules"].items()), "wrong supplemental build")
    if mode == "chapter-solo":
        outcome = dict(status="synthetic-solo-paid", verifiedCombat=False)
    elif mode == "duty-steps":
        proof = unique(ev["rows"], qid)
        result = proof["review"]
        check(ev["loads"] == 1 and ev["baseProfile"] == "chapters-batch" and
              ev["profileFlags"] == ["OF_DUTY", "OF_EXPANSION_DUTIES"] and ev["baselinePromotions"] == 0 and
              (proof["cfc"], proof["seq"], proof["party"], result["objectives"]) == ref["binding"] and
              proof["bound"] is True and proof["actual"] >= proof["required"] and
              proof["liveRegistration"] is proof["verifiedCombat"] is result["actualDutyClear"] is False and
              result["syntheticPlacements"] is result["syntheticArrival"] is result["syntheticDirector"] is True and
              result["credited"] == proof["seq"] + 1 and result["report"] == 255 and
              result["paid"] is result["repeatRefused"] is True, "invalid duty result")
        outcome = dict(status="synthetic-duty-paid", cfc=proof["cfc"], verifiedCombat=False,
                       nativeReportPredicate=result["nativeReportPredicate"])
    elif mode == "water":
        check(ev["profile"] == "chapters-batch" and view["quest"] == qid and view["result"] == run and
              view["dive"] is True and view["stepAccepted"] is True and view["paid"] is False and
              view["status"] == "advanced" and view["journalSeq"] == view["lastSuccess"] + 1,
              "expected a partial underwater check")
        outcome = dict(status="advanced", sequence=view["journalSeq"], blocker=view["nextBlock"])
    else:
        if mode == "water-batch":
            ids = [r["id"] for r in ev["rows"]]
            check(ev["loads"] == 1 and ev["assistedPlacement"] is True and
                  len(ids) == len(set(ids)) and set(ids) <= {68020, 68022, 68023, 69183, 69304, 69951} and
                  ev["totals"]["tested"] == ev["totals"]["paid"] == ev["totals"]["replayDenied"] == len(ids)
                  and ev["totals"]["faults"] == ev["totals"]["open"] == 0, "invalid underwater batch")
            proof = unique(ev["rows"], qid)
            check(proof["additional"] == ([] if qid == 68020 else [68020]), "wrong dive prerequisite")
        else:
            proof = ev["proof"]
        check(ev["baseProfile"] == "chapters-batch" and ev["optIn"] == "OF_DIVE" and proof["id"] == qid
              and proof["fault"] is None and proof["paid"] is True and proof["accepted"] is True
              and proof["claimReplayRejected"] is True and proof["progress"][-1]["seq"] == 255,
              "expected an underwater claim and replay denial")
        outcome = dict(status="paid")
    current = baseline(name)
    return dict(receipt=file.as_posix(), release=view["release"],
                optIn={"duty-steps": None, "chapter-solo": "OF_CHAPTER_SOLO"}.get(mode, "OF_DIVE"),
                sameBuild=current["release"] == view["release"] and current["modules"] == ev["modules"],
                sameCatalog=current["catalogHash"] == ev["catalogHash"], **outcome)


def precheck(ids, name=DEFAULT, *, allow_empty=False):
    """Read each immutable receipt once per batch. No host, role, or promotion."""
    check((allow_empty or len(ids) > 0) and len(ids) <= 723 and all(type(v) is int and 65536 <= v <= 99999 and v != 66726 for v in ids),
          "expected 1..723 generic MSQ ids")
    cached = lru_cache(None)(verified)
    results = []
    reasons = {}
    for qid in dict.fromkeys(ids):
        info = locate(qid, name, reader=cached, compact=True)
        source = info["source"]
        route = ("source-only" if not info["receipt"] else
                 "previously-paid" if info["paid"] else
                 "manifest-blocked" if source == "manifest" else "review-host")
        results.append(dict(quest=qid, route=route, sequence=info["sequence"], code=info["code"],
                            release=info["release"], receipt=info["receipt"], sourceHints=info["sourceHints"]))
        if route == "review-host" or qid in supplemental_index():
            results[-1]["supplemental"] = supplemental(qid, name, reader=cached)
        if route == "manifest-blocked":
            reasons.setdefault(info["code"], []).append(qid)
    stats = cached.cache_info()
    return dict(requests=len(ids), unique=len(results), receiptFiles=stats.misses, reused=stats.hits,
                hostsStarted=0, newlyVerified=0, observedInClient=False,
                groups=dict(Counter(r["route"] for r in results)), blockers=reasons, rows=results)


def groups(name, limit):
    doc = baseline(name)
    check(doc["catalogHash"] == catalog()[0], "stale catalog")
    blocks = Counter(row["blocker"] for row in doc["rows"] if row["blocker"])
    return [dict(blocker=k, count=n, example=next(r["id"] for r in doc["rows"] if r["blocker"] == k))
            for k, n in blocks.most_common(limit)]


def priorities(name, limit, *, expansion=None, single_step=False):
    """Rank by quests with a single remaining compiler cause, then by first stops.
    An unseen host failure beyond a block is never counted as a success.
    """
    doc = baseline(name)
    digest, versions = catalog()
    check(digest == doc["catalogHash"], "stale catalog")
    check(expansion is None or expansion in versions, "unknown version")
    all_rows = [(qid, version, q) for version in versions for qid, q in volume(version).items()
                if qid != 66726]
    by_id = {i: (v, q) for i, v, q in all_rows}
    check(len(all_rows) == 723 and set(by_id) == {r["id"] for r in doc["rows"]}, "catalog set mismatch")
    ranks = {}
    cached = lru_cache(None)(verified)
    for row in doc["rows"]:
        qid = row["id"]
        version, quest = by_id[qid]
        if expansion and version != expansion:
            continue
        stop = row["blocker"]
        if row["paid"]:
            check(not stop, "completed row has a stop")
            continue
        check(bool(stop), "open row missing stop")
        rank = ranks.setdefault(stop, dict(blocker=stop, firstStops=0, singleCause=0, ids=[]))
        rank["firstStops"] += 1
        if not stop.startswith("manifest/"):
            continue
        closed = [s for s in quest["steps"] if s["op"] == "blocked"]
        check(closed and closed[0]["seq"] == row["stop"] and "manifest/" + closed[0]["block"] == stop,
              "first blocker disagrees with receipt")
        if single_step and len(closed) != 1:
            continue
        if len({s["block"] for s in closed}) == 1:
            rank["singleCause"] += 1
            rank["ids"].append(qid)
            if stop == "manifest/quest-battle":
                review = supplemental(qid, name, reader=cached)
                if review and review["status"] == "synthetic-solo-paid":
                    rank.setdefault("syntheticSoloOnly", []).append(qid)
                else:
                    rank.setdefault("needsSoloReview", []).append(qid)
            if stop == "manifest/instance-entry":
                review = supplemental(qid, name, reader=cached)
                # Keep the default failure visible. A matching old rules receipt can
                # skip redundant simulation but never means the duty is playable.
                if review and review["status"] == "synthetic-duty-paid":
                    rank.setdefault("syntheticDutyOnly", []).append(qid)
                else:
                    rank.setdefault("needsDutyReview", []).append(qid)
    selected = [r for r in ranks.values() if not single_step or r["ids"]]
    return sorted(selected, key=lambda r: (-r["singleCause"], -r["firstStops"], r["blocker"]))[:limit]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quest", nargs="?", type=int)
    parser.add_argument("--seq", type=int, help="desired sequence; an earlier stop takes precedence")
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--result", default=DEFAULT, help="relative msq-host run id with a baseline")
    src.add_argument("--focus", help="relative single-test msq-host run id")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--batch", type=str, help="comma-separated quest ids or open for outstanding work")
    mode.add_argument("--top", type=int)
    mode.add_argument("--priority", type=int, help="rank by single remaining blocker, show candidate ids")
    parser.add_argument("--single-step", action="store_true", help="only list quests with one blocked step")
    parser.add_argument("--version", choices=[f"{v}x" for v in range(2, 8)])
    args = parser.parse_args()
    try:
        check(not args.version or args.priority is not None, "--version needs --priority")
        check(not args.single_step or args.priority is not None, "--single-step needs --priority")
        if args.batch is not None:
            check(args.quest is None and args.seq is None and not args.focus and
                  (args.batch == "open" or re.fullmatch(r"[1-9][0-9]{4}(?:,[1-9][0-9]{4}){0,722}", args.batch)),
                  "use --batch open or --batch id,id without a positional quest, --seq or --focus")
            if args.batch == "open":
                doc = baseline(args.result)
                check(doc["catalogHash"] == catalog()[0], "stale catalog")
                ids = [r["id"] for r in doc["rows"] if not r["paid"]]
                result = precheck(ids, args.result, allow_empty=True)
                rows = result.pop("rows")
                result["counts"] = {k: len(v) for k, v in result.pop("blockers").items()}
                result["review"] = [r for r in rows if r["route"] != "manifest-blocked" or r.get("supplemental")]
            else:
                result = precheck([int(v) for v in args.batch.split(",")], args.result)
        elif args.priority is not None:
            check(0 < args.priority < 101 and args.quest is None and args.seq is None and not args.focus,
                  "use --priority 1..100 without an id, --seq or --focus")
            result = priorities(args.result, args.priority, expansion=args.version, single_step=args.single_step)
        elif args.top is not None:
            check(0 < args.top < 101 and args.quest is None and args.seq is None and not args.focus,
                  "use --top 1..100 without an id, --seq or --focus")
            result = groups(args.result, args.top)
        else:
            result = locate(args.quest, args.result, args.focus, args.seq)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError, TypeError, StopIteration, IndexError) as exc:
        parser.error(str(exc) or "incomplete evidence")


if __name__ == "__main__":
    main()
