"""Compare matched BLM draft seeds from quarry entry to settlement over the production HTTP API."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import socket
import tempfile
import time

from verify_polyglot_http import Character, PROJECT, edit_fixture, host
from quarry_build_report import write_capture

BUILDS=("blm.astral_artillery","blm.umbral_tempest","blm.thunder_weaver")
ROUTE="windcut.quarry"
EVIDENCE=PROJECT/"evidence/combat"
DATA=json.loads((PROJECT/"data/jobs/blackmage-v31.json").read_text("utf-8"))
ABILITIES={a["id"]:a for a in DATA["abilities"]}
PROFILES={b["id"]:b for b in DATA["builds"]}


def address():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        return f"http://127.0.0.1:{sock.getsockname()[1]}"


def score(skill, build):
    info=ABILITIES.get(skill,{})
    priority=build["abilityPriority"]
    return (len(priority)-priority.index(skill) if skill in priority else 0,
            info.get("familyId") in build["preferredFamilyIds"],len(set(info.get("tags",[]))&set(build["preferredTags"])),
            int(info.get("rank",0)),skill)


def inside(x,z,w):
    a,b=x-w["origin"]["x"],z-w["origin"]["z"]
    radius=w["radius"]
    length=math.hypot(a,b)
    dx,dz=w["direction"]["x"],w["direction"]["z"]
    if w["shape"]=="line":
        return -.15<=a*dx+b*dz<=radius+.15 and abs(a*dz-b*dx)<=max(.5,w["innerRadius"])+.15
    if length>radius+.15 or w["shape"]=="single":return False
    if w["shape"]=="donut":return length>=w["innerRadius"]-.15
    if w["shape"]=="cone" and length>.001:
        return (a*dx+b*dz)/length>=math.cos(math.radians(w["angleDegrees"]*.5+1))
    return True


def evade(actor,enemies):
    x,z=actor["position"]["x"],actor["position"]["z"]
    warnings=[enemy["telegraph"] for enemy in enemies if enemy["telegraph"]]
    if not any(inside(x,z,w) for w in warnings):return (0,0)
    best=None
    for steps in (1,2,3,4,5,6,7,8,9,10,12):
        for turn in range(16):
            u,v=math.cos(turn*math.tau/16),math.sin(turn*math.tau/16)
            px,pz=x+u*steps,z+v*steps
            if not(-9.9<px<9.9 and -8.9<pz<8.9):continue
            danger=sum(inside(px,pz,w) for w in warnings)
            mark=(danger,steps,(px+4)**2+(pz-4.6)**2,turn)
            if best is None or mark<best[0]:best=(mark,(u,v))
        if best and best[0][0]==0:break
    return (0,0) if best is None else best[1]


def drive(player,build_id,seed,limit):
    build=PROFILES[build_id]
    first=player.state()
    run_id=first["character"]["run"]["id"]
    assert first["character"]["run"]["dungeonId"]==ROUTE and first["character"]["run"]["level"]==1
    state=player.command("autocast",enabled=True)
    start=state["combat"]["tick"]
    seen=0
    selected=[]
    stages=[]
    log=[]
    confirmed_moves=[]
    prev=None
    moving_casts=set()
    walk=0.
    min_hp=state["combat"]["actors"][0]["health"]
    motion=(0,0)
    deadline=time.monotonic()+limit
    while time.monotonic()<deadline:
        fight=state["combat"]
        run=state["character"]["run"]
        actor=fight["actors"][0]
        encounter=fight["encounterId"]
        if not stages or stages[-1]["id"]!=encounter:stages.append({"id":encounter,"atTick":fight["tick"]})
        for event in fight["events"]:
            if event["sequence"]<=seen:continue
            seen=event["sequence"]
            log.append({k:event.get(k) for k in ("sequence","tick","kind","actorId","targetId","abilityId","amount","sourceActionId","instanceId","detail")})
        min_hp=min(min_hp,actor["health"])
        x,z=actor["position"]["x"],actor["position"]["z"]
        if prev and prev[0]==encounter:
            distance=math.hypot(x-prev[1],z-prev[2])
            walk+=distance
            if distance>.02 and (motion!=(0,0) or prev[4]) and actor.get("cast"):
                moving_casts.add(actor["cast"]["instanceId"])
        prev=(encounter,x,z,fight["tick"],motion!=(0,0))
        if run["phase"]!="active":break
        offers=run.get("offers")
        if offers:
            options=offers["options"]
            choice=max(options,key=lambda o:score(o["abilityId"],build))
            args={"offerId":offers["id"],"abilityId":choice["abilityId"]}
            if choice["replacementRequired"]:
                args["replacementAbilityId"]=min(choice["replaceableAbilityIds"],key=lambda k:score(k,build))
            selected.append({"tick":fight["tick"],"runLevel":offers["runLevel"],"options":[o["abilityId"] for o in options],"choice":choice["abilityId"],
                             "replaced":args.get("replacementAbilityId")})
            state=player.command("select",**args)
            continue
        rest=run.get("intermission")
        if rest and rest["status"]=="pending":
            state=player.command("intermission",choiceId=rest["id"],option="safe")
            continue
        direction=evade(actor,fight["enemies"])
        if direction!=(0,0) or direction!=motion:
            if direction!=motion:confirmed_moves.append({"tick":fight["tick"],"x":round(direction[0],3),"z":round(direction[1],3)})
            motion=direction
            state=player.command("move",x=direction[0],z=direction[1])
        time.sleep(.16)
        state=player.state()
    else:raise TimeoutError((build_id,seed,stages,state["combat"]["actors"][0]["health"],state["combat"]["tick"]))
    settled=player.command("settle",runId=run_id)
    assert settled["location"]=="town" and not settled["character"]["run"]
    award=settled["lastSettlement"]
    assert award["runId"]==run_id,award
    casts=Counter(e["abilityId"] for e in log if e["kind"]=="cast-completed" and e["actorId"]==player.id)
    damage=Counter()
    for e in log:
        if e["kind"]=="damage" and e["actorId"]==player.id:damage[e["abilityId"]]+=e["amount"]
    hits=[e for e in log if e["kind"]=="enemy-hit" and e["targetId"]==player.id]
    prevented=[e for e in log if e["kind"]=="cast-cancelled" and e["actorId"]==player.id]
    assert casts and selected and (run["phase"]!="completed" or (len(stages)==2 and set(run["defeatedBosses"])==set(run["requiredBossIds"])))
    return {"seed":seed,"build":build_id,"runId":run_id,"phase":run["phase"],"startTick":start,"finalTick":fight["tick"],
        "combatSeconds":round((fight["tick"]-start)/60,2),"encounters":stages,"bosses":run["defeatedBosses"],
        "settlement":award,"intermission":run.get("intermission"),"minHp":min_hp,"hitCount":len(hits),"incomingDamage":sum(e["amount"] for e in hits),
        "castingWhileMoving":len(moving_casts),"movementDistance":round(walk,2),"movementChanges":confirmed_moves,
        "casts":dict(casts),"damage":dict(damage),"interruptions":len(prevented),"choices":selected,"events":log}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path)
    parser.add_argument("--seeds", type=int, default=16, help="Number of three-build comparisons; default includes 8 short and 8 hashed 64-bit seeds.")
    parser.add_argument("--seed-offset", type=int, default=0, help="Start later in the same reproducible sequence for a separate cohort.")
    parser.add_argument("--timeout",type=int,default=165)
    parser.add_argument("--output", type=Path, default=EVIDENCE / "build-comparison.json")
    args=parser.parse_args()
    if args.server: host.DLL=args.server.resolve()
    if args.seeds < 1 or args.seed_offset < 0:
        parser.error("Seed count must be positive and offset must be nonnegative.")
    seeds = []
    for index in range(args.seed_offset + 1, args.seed_offset + args.seeds + 1):
        if index <= 8:
            seeds.append(index)
        else:
            digest = hashlib.sha256(f"quarry-draft-{index - 8}".encode()).digest()
            seeds.append(int.from_bytes(digest[:8], "little"))
    with tempfile.TemporaryDirectory(prefix="build-comparison-",dir=PROJECT/"state/test-work") as tmp:
        release=host.DLL
        binaries=Path(tmp)/"release"
        shutil.copytree(release.parent,binaries)
        host.DLL=binaries/release.name
        binary_hashes={"serverSha256":hashlib.sha256(host.DLL.read_bytes()).hexdigest(),
                       "combatDllSha256":hashlib.sha256((binaries/"Reimagined.Combat.dll").read_bytes()).hexdigest(),
                       "runsDllSha256":hashlib.sha256((binaries/"Reimagined.Runs.dll").read_bytes()).hexdigest(),
                       "routeSha256":hashlib.sha256((PROJECT/"config/dungeons/windcut-quarry.json").read_bytes()).hexdigest(),
                       "jobCatalogSha256":hashlib.sha256((PROJECT/"data/jobs/blackmage-v31.json").read_bytes()).hexdigest()}
        base=Path(tmp)/"characters";base.mkdir()
        origin=address()
        with host.serve(origin,base):
            people=[Character(origin,"cohort-"+str(seed)) for seed in seeds]
        def promote(save):
            for p in people:
                career=save["careers"][p.id]
                career.update(selectedJobId="BLM",autoBattle=False)
                career["qualifiedJobs"].append("BLM")
                career["unlockedJobs"].append("BLM")
                career["unlockFlags"].extend(f"jobquest.{q}" for q in (66609,65886,65889,66610,66611,66612,66614,67215,67218,67219,68128))  # promoted BLM has done its job quests (sheet gates)
                career["progress"]["THM"]["level"]=100
        edit_fixture(base,promote)
        matrix=[]
        with ExitStack() as services:
            for build in BUILDS:
                folder=Path(tmp)/build;folder.mkdir()
                for filename in ("sessions.json","careers.json"):shutil.copyfile(base/filename,folder/filename)
                url=address()
                players=[copy.copy(p) for p in people]
                with host.serve(url,folder):
                    ids={}
                    for seed,p in zip(seeds,players):
                        p.url=url;p.case=f"{build}/{seed}"
                        entered=host.req(url,"/api/command",{"requestId":f"comparison-entry-{seed}","characterId":p.id,
                            "kind":"enter","args":{"buildId":build,"routeId":ROUTE}},p.token)
                        assert entered["accepted"],entered
                        ids[seed]=entered["state"]["character"]["run"]["id"]
                def set_draft_rng(save):
                    for seed,run_id in ids.items():
                        run=save["runs"][run_id]
                        assert not run["offers"] and run["level"]==1
                        run["randomState"]=seed
                edit_fixture(folder,set_draft_rng)
                services.enter_context(host.serve(url,folder))
                matrix.extend((p,build,seed,args.timeout) for p,seed in zip(players,seeds))
            rows=[]
            with ThreadPoolExecutor(max_workers=len(matrix)) as pool:
                tasks=[pool.submit(drive,*job) for job in matrix]
                for result in as_completed(tasks):
                    row=result.result()
                    rows.append(row)
                    print(row["build"],row["seed"],row["phase"],row["combatSeconds"],row["hitCount"],flush=True)
    rows.sort(key=lambda row:(row["build"],row["seed"]))
    EVIDENCE.mkdir(exist_ok=True)
    output={"route":ROUTE,"level":100,"seedCount":len(seeds),**binary_hashes,
        "method":"For each seed all three isolated authorities start with the same normally created THM identity, starting gear and level-100 BLM qualification fixture. "
        "The API creates each real run. Only the initial draft randomState is then fixed. Run IDs, character IDs and combat RNG seeds match within each triple. "
        "Solo situational AUTO uses its build, all drafts use defeated enemy XP, no rerolls; card choice follows build priority, preferred family, tag overlaps, rank, then ID. "
        "All choose safe intermission. The same controller stands still until inside a live telegraph, then requests the shortest nearby safe position. "
        "Moving casts are distinct cast instances sampled with movement input and displacement; an interrupted cast may be included. "
        "Time is the real 60Hz encounter clock from enabling AUTO through the observed terminal state. No manual attacks.",
        "runs": rows}
    write_capture(output, args.output, include_markdown=True)
    print(json.dumps(output["summary"], ensure_ascii=False))


if __name__=="__main__":main()
