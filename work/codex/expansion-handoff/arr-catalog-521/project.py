"""Compose the original 518 projection with the three missing ARR definition rows."""
import contextlib
import importlib.util
import json
import os
import runpy
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CODEX = ROOT / "work/codex"
IDS = {66053, 66280, 66282}

def read(path):
    return json.loads(path.read_bytes())

def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def additions():
    prior = module(CODEX / "expansion-handoff/job-quests/generate.py", "known_defs")
    duplicates = {q: names for q, names in prior.existing_catalogs().items() if q in IDS}
    if duplicates:
        raise ValueError(f"recheck existing proposals: {duplicates}")
    descriptors = read(CODEX / "arr-base/data-coverage/verification.json")["unknownDescriptors"]
    assert {r["quest"] for r in descriptors} == IDS and len(descriptors) == 3
    scope = {r["id"] for r in read(CODEX / "arr-base/quest-status.json")}
    current = {q["questId"] for q in read(ROOT / "data/original-client/quests/definitions-e25d.json")["quests"]}
    assert len(scope) == 521 and current == scope - IDS
    with TemporaryDirectory(dir=HERE) as temp, open(os.devnull,"w",encoding="utf8") as quiet:
        entry = ROOT / "work/e25d/tools/build_playable_e25d.py"
        args = sys.argv
        try:
            sys.argv = [str(entry), temp]
            with contextlib.redirect_stdout(quiet):
                gen = runpy.run_path(str(entry))
        finally:
            sys.argv = args
        out = []
        for evidence in sorted(descriptors,key=lambda r:r["quest"]):
            qid = evidence["quest"]
            native = read(ROOT / evidence["file"])
            record = gen["records"][str(qid)]
            scene = read(ROOT / f"data/original-client/quests/scenes/{qid}.json")
            record = gen["overlay"](qid, record, scene)
            gates, caps = gen["evaluate"](qid, record, scene)
            quest = gen["plan"](qid, record, scene, caps)
            assert quest["requirements"]["previous"] == [p["id"] for p in native["requirements"]["previousQuests"]]
            assert quest["requirements"]["previousJoin"] == native["requirements"]["previousQuestJoinMeaning"]
            assert quest["level"] == native["requirements"]["classJobLevel"]
            assert [quest[k]["enpcBaseId"] for k in ("issuer","receiver")] == [native[k]["id"] for k in ("issuer","target")]
            for k in ("gil","expFactor","items","optionalItems"):
                source = native["rewards"][k]
                if isinstance(source,list):
                    source = [{v:i[v] for v in ("itemId","name","count")} for i in source]
                assert quest["rewards"][k] == source
            step, = [s for s in quest["steps"] if s["type"] == "unknown"]
            assert step["seq"] == evidence["seq"] and evidence["measuredTrigger"] is None
            todo, = [t for t in native["objectives"]["todos"] if t["completesSeq"] == step["seq"]]
            area, = todo["levelDetails"]
            for key, field in (("territory","territoryId"),("level","levelId"),("object","object"),("position","position"),("sheetRadius","radius")):
                assert evidence[key] == area[field]
            listeners, = [s["listeners"] for s in native["objectives"]["sequences"] if s["seq"] == step["seq"]]
            assert listeners == evidence["listeners"] and todo["targets"] == evidence["targets"]
            assert step.get("emoteIds",[]) == evidence["emotes"]
            step["unresolvedEvidence"] = dict(evidence, originalInteractions=step["interactions"], originalScenes=step["scenes"])
            step.update(type="unresolved",interactions=[],scenes=[])
            quest.update(enabled=False,clientEvidenceComplete=False,gates=gates)
            out.append(quest)
    return dict(registered=False,count=len(out),quests=out)

def project(root, out):
    prior = module(HERE.parent / "arr-catalog/project.py","arr_518")
    out = Path(out).resolve()
    if not out.is_relative_to(Path(root).resolve()/"work/codex") or out.exists():
        raise ValueError("use a new output path under work/codex")
    with TemporaryDirectory(dir=HERE) as temp:
        original = prior.project(root,Path(temp)/"base.json")
    extra = read(HERE/"additions.json")
    assert len(extra["quests"])==3 and {q["questId"] for q in extra["quests"]}==IDS
    assert len(original["quests"])==518 and not IDS.intersection(q["questId"] for q in original["quests"])
    full=dict(original, count=521, quests=original["quests"]+extra["quests"])
    out.write_text(json.dumps(full,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf8")
    return full

if __name__=="__main__":
    if len(sys.argv)==2:
        project(ROOT,sys.argv[1])
    else:
        data=additions()
        (HERE/"additions.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
