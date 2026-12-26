"""Rebuild the four proposed layers and exercise dispatch inside a disposable, offline copy."""
import importlib.util
import io
import json
import os
import subprocess
import sys
import zipfile
from collections import Counter
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from router import Position, Router

HERE = Path(__file__).resolve().parent
HAND = HERE.parent
ROOT = HAND.parents[2]
BASE = "95e780ca362b1dd58e7c4aac5a723fec86efab68"
PATCHES = ["job-quests/job-quests.patch", "job-objectives/action-objectives.patch", "job-item-steps/items.patch",
           "job-battle-steps/job-battle.patch", "job-emote-locations/locations.patch"]
DEF = "data/original-client/quests/proposals/new-job-definitions.json"


def read(p):
    return json.loads(p.read_bytes())


def write(p, v):
    p.write_text(json.dumps(v, ensure_ascii=False, indent=1)+"\n", encoding="utf8")


def run(argv, cwd, env=None):
    p = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, capture_output=True)
    if p.returncode:
        raise RuntimeError((p.stdout+p.stderr).decode("utf8", "replace")[-3000:])


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def formal(tree, location_rows):
    cases = []
    for r in location_rows:
        for n in r["nodes"]:
            b = n["predicate"]
            if b and n["listener"] and n["slots"] and len(n["placements"]) == 1:
                p, z = n["placements"][0]
                cases.append([r["quest"], r["seq"], n["target"], z, p, r.get("emote",0), b["bit"]])
    write(tree/"cases.json", cases)
    probe = tree/"probe"
    probe.mkdir()
    (probe/"Program.cs").write_bytes((HERE/"StageProbe.cs").read_bytes())
    proj = probe/"Check.csproj"
    proj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
    cfg = tree/"offline.config"
    cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
    sdk = ROOT/"work/engine_route/dotnet/dotnet.exe"
    env = dict(os.environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"), NUGET_PACKAGES=str(tree/"nuget"),
               DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1")
    run([sdk,"restore",proj,"--configfile",cfg,"--disable-build-servers","-p:NuGetAudit=false"], tree, env)
    run([sdk,"run","--project",proj,"--no-restore","--disable-build-servers","-p:UseSharedCompilation=false",
         "--",tree/DEF,tree/"cases.json",tree/"formal.json"],tree,env)
    return read(tree/"formal.json")


def replay(tree):
    location_rows = read(HAND/"job-emote-locations/evidence.json")["eligible"]
    result = formal(tree, location_rows)
    stages = result["stages"]
    actions, items = read(tree/"job-objectives.json"), read(tree/"job-items.json")
    bdir = tree/"proposals/job-battle-steps"
    battles = {int(k):v for k,v in read(bdir/"bindings.json").items()}
    rules = (module("action", tree/"job_objective.py"),module("item", tree/"job_items.py"),module("battle", bdir/"rule.py"))
    args = stages, actions, items, battles, location_rows, rules
    router = Router(*args, enabled=True)
    off = Router(*args)
    types = Counter(s["type"] for s in stages)
    catalog = []
    for row in stages:
        caps = router.capabilities[row["quest"],row["sequence"]]
        values = list(caps.values())
        status = ("joint-condition-open" if len(values)>1 else values[0]) if caps else "baseline"
        catalog.append(dict(**row,capabilities=caps,decision=status))
    assert len({r["quest"] for r in stages}) == 153 and types["unresolved"] == 325
    expected = {(q["questId"],s["seq"],s["type"]) for q in read(tree/DEF)["quests"] for s in q["steps"]}
    assert {(r["quest"],r["sequence"],r["type"]) for r in stages} == expected

    issued = 0
    observed = Counter()
    def event(p, kind, data, expected, *, owner=None):
        nonlocal issued
        issued += 1
        receipt = f"effect-{issued}"
        assert off.dispatch(p,p,receipt,kind,data) == "ignored"
        assert router.dispatch(replace(p, character="unrelated"),p,receipt,kind,data) == "ignored"
        assert router.dispatch(replace(p, attempt="previous-run"),p,receipt,kind,data) == "ignored"
        assert router.dispatch(replace(p, sequence=-5),p,receipt,kind,data) == "ignored"
        actual = router.dispatch(p,p,receipt,kind,data)
        assert actual == expected, (p,kind,expected,actual)
        assert router.dispatch(p,p,receipt,kind,data) == "ignored"
        if actual != "ignored":
            other = replace(p,character="other-character")
            assert router.dispatch(other,other,receipt,kind,data) == "ignored"
        observed[kind,actual] += 1

    for a in actions:
        p = Position("source","action-run",a["quest"],a["sequence"])
        for i,t in enumerate(a["targets"]):
            payload = dict(target=t["base"],action=a["action"],resolved=True,match=(a["action"],a["action"],True))
            event(p,"action",{**payload,"resolved":False},"ignored")
            expected = "credit" if i+1==len(a["targets"]) else "partial"
            if expected=="credit" and len(router.capabilities[p.quest,p.sequence])>1: expected="joint-condition-open"
            event(p,"action",payload,expected)
    journey = []
    for r in sorted(items,key=lambda v:(v["quest"],v["seq"])):
        p = Position("source","item-run",r["quest"],r["seq"])
        for n in r["nodes"]:
            needed = dict(n["items"])
            payload = dict(target=n["target"],offered=needed,holdings=needed,flags=(),confirmed=True)
            event(p,"item",{**payload,"holdings":{}},"ignored")
            event(p,"item",{**payload,"confirmed":False},"guard")
            expected = "guard" if r["mode"]=="use-guard-only" else "credit"
            if expected=="credit" and len(router.capabilities[p.quest,p.sequence])>1: expected="joint-condition-open"
            event(p,"item",payload,expected)
            if p.quest == 68757:
                assert expected=="credit" and needed=={2002579:1}
                journey.append([p.sequence,n["target"]])
    assert [v[0] for v in journey] == [2,3,4,5]
    # A separate host walkthrough applies each credit once against the same active slot and unchanged bag.
    journey_router = Router(*args, enabled=True)
    bag = {2002579: 1}
    sequence_order = [r["sequence"] for r in stages if r["quest"] == 68757]
    active = Position("walker", "same-acceptance", 68757, 2)
    for seq, npc in journey:
        assert active.sequence == seq
        receipt = f"show-{seq}"
        payload = dict(target=npc, offered={2002579:1}, holdings=bag, flags=(), confirmed=True)
        assert journey_router.dispatch(active,replace(active,sequence=seq+1),receipt,"item",payload) == "ignored"
        assert journey_router.dispatch(active,active,receipt,"item",payload) == "credit"
        old = active
        active = replace(active,sequence=sequence_order[sequence_order.index(seq)+1])
        assert journey_router.dispatch(active,old,receipt,"item",payload) == "ignored"
        assert bag == {2002579:1}
    assert len(journey_router.credit)==4
    for q,b in battles.items():
        p = Position("source","battle-run",q,b["sequence"])
        identifier = f"instance-{q}"
        entry = dict(instance=identifier,scene=b["scene"],answer=True)
        event(p,"battle-entry",{**entry,"answer":False},"ignored")
        event(p,"battle-entry",entry,"guard")
        payload = dict(instance=identifier,eventInstance=(q,p.sequence,b["family"],b["content"],identifier),
                       family=b["family"],arg=b["content"])
        event(replace(p,character="stranger"),"battle-result",payload,"ignored")
        event(p,"battle-result",payload,"guard")
        assert p not in router.credit
    for r in result["locations"]:
        p = Position("source","location-run",r["quest"],r["seq"])
        event(p,"location",{**r,"permitted":False},"ignored")
        event(replace(p,character="stranger"),"location",r,"ignored")
        event(p,"location",r,"guard")
        assert p not in router.credit

    credit = [r for r in catalog if r["decision"]=="credit"]
    assert len(router.credit) == len(credit)
    write(HERE/"catalog.json",catalog)
    write(HERE/"verified.json",dict(base=BASE,quests=153,steps=len(stages),byType=types,
        decisions=Counter(r["decision"] for r in catalog),unresolved=Counter(r["decision"] for r in catalog if r["type"]=="unresolved"),
        overlays=Counter(k for r in catalog for k in r["capabilities"]),overlaps=[r for r in catalog if len(r["capabilities"])>1],
        formalLocationTargets=len(result["locations"]),events=issued,observed={f"{k}/{s}":n for (k,s),n in observed.items()},
        distinctCredit=len(router.credit),journey=journey,journeyHostNext=active.sequence))


if __name__ == "__main__":
    with TemporaryDirectory(dir=HERE) as td:
        tree = Path(td)
        run(["git","init","--quiet"],tree)
        archive = subprocess.check_output(["git","archive","--format=zip",BASE,"src/Reimagined.Runs"],cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            z.extractall(tree)
        for patch in PATCHES:
            run(["git","apply","--check",HAND/patch],tree)
            run(["git","apply",HAND/patch],tree)
        replay(tree)
    print((HERE/"verified.json").read_text("utf8"))

