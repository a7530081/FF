"""Export the release takes named by the Action timelines of the archer/bard, marauder/warrior, conjurer/white mage
and gladiator/paladin rows, so the shared spell chain stops borrowing the thaumaturge `cast_release`.

Chain per row: Action row -> AnimationEnd ActionTimeline (Key, ActionTimelineIDMode) -> TMB C010 take names (already in
presentation.json `motion.release`) -> the PAP that holds that take:
  * mode 2 key `ws/<family>/<name>`      -> chara/human/c0101/animation/a0001/<family>/<key>.pap
  * mode 1 key `ability/...`, `rol_common/...` -> chara/human/c0101/animation/a0001/bt_common/<key>.pap
  * mode 0 key `magic/...`               -> no per-timeline file; the take is found by exact name in the shared caster
    container (catalog id 1077306, tools/engine_route/evidence/actor-c0101/caster/pap-name-matches.json)
Takes are exported with XAT against the c0101 body rig under state/conversion-cache/vfx/release-motions/takes and packed as
one AnimationLibrary per body (`release.res`, clip names `r<row>_<take>`) with build_story_clips.gd, exactly like the
polyglot and overpower libraries. The install tree is only read. Rows already animated by an older typed presenter's
`action_sequences` (ARC 97/98/100/101, MRD 31/37/46/48/7531, overpower 41, ballad 114) are not touched.
"""
import argparse
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"job_audit"))
from local_excel import read_sheet
from prepare_mounts import ACTOR, ENGINE, PROJECT, SQPACK, TABLES, XAT, Source, animation, export, run, skeleton, write_json

OUT = PROJECT/"state/conversion-cache/vfx/release-motions"
LIB = PROJECT/"state/conversion-cache/vfx/actions/presentation.json"
SCHEMA = PROJECT/"tools/job_audit/schemas"
BASE = "chara/human/c0101/animation/a0001/"
JOBS = {"ARC", "BRD", "MRD", "WAR", "CNJ", "WHM", "GLA", "PLD"}
OLDER = {97, 98, 100, 101, 31, 37, 46, 48, 7531, 41, 114}
CONTAINER_RECORD = 1077306


def sha(data):
    return hashlib.sha256(data).hexdigest()


def rows_wanted(data):
    rows = {}
    for key, owner in data["owners"].items():
        jobs = {j for a in owner.get("abilities", []) for j in a.get("jobs", [])}
        if jobs & JOBS and int(key) in map(int, data["actions"]) and int(key) not in OLDER:
            rows[int(key)] = sorted(jobs & JOBS)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="comma separated Action rows")
    parser.add_argument("--races", help="comma separated body codes (default: all)")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--no-build", action="store_true", help="export takes and write the index only")
    options = parser.parse_args()
    data = json.loads(LIB.read_text("utf-8"))
    wanted = rows_wanted(data)
    if options.only: wanted = {r: j for r, j in wanted.items() if r in {int(x) for x in options.only.split(",")}}
    source = Source(SQPACK)
    action_sheet = read_sheet(TABLES, "Action", SCHEMA, row_ids=set(wanted))
    timeline_sheet = read_sheet(TABLES, "ActionTimeline", SCHEMA, row_ids={r["AnimationEnd"] for r in action_sheet.rows.values()})
    named = json.loads((PROJECT/"tools/engine_route/evidence/actor-c0101/caster/pap-name-matches.json").read_text("utf-8"))
    record = next(r for r in named if r["id"] == CONTAINER_RECORD)
    with ZipFile(record["archive"]) as archive:
        container = archive.read(record["member"])
    container_info = animation(container)
    rig_path = "chara/human/c0101/skeleton/base/b0001/skl_c0101b0001.sklb"
    rig = source.read(rig_path)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/"takes").mkdir(exist_ok=True)
    body = OUT/"body.hkt"
    body.write_bytes(rig[skeleton(rig)["havok_offset"]:])
    papcache = {}
    index = {"rows": {}, "gaps": {}, "source": {"rig": rig_path, "rigSha256": sha(rig), "container": {"catalogId": CONTAINER_RECORD,
        "archiveMember": record["member"], "sha256": sha(container)}}}
    takes = {}   # (row, take) -> fbx path

    def exported(row, entry, pap_bytes, info, evidence):
        take = next((a for a in info["animations"] if a["name"] == entry), None)
        if take is None: return None
        signature = sha((sha(pap_bytes) + entry + sha(rig)).encode())[:16]
        folder = OUT/"takes"/signature
        fbx = folder/"take.fbx"
        if not fbx.exists():
            folder.mkdir(parents=True, exist_ok=True)
            hkt = folder/"pap.hkt"
            hkt.write_bytes(pap_bytes[info["havok_offset"]:info["havok_offset"]+info["havok_bytes"]])
            result = export(XAT, hkt, body, take["havok_index"], fbx)
            write_json(folder/"source.json", {**evidence, "entry": entry, "havokIndex": take["havok_index"], "papSha256": sha(pap_bytes), "fbxSha256": result["output_sha256"]})
            for leftover in folder.glob("*.hkt"): leftover.unlink()
        return str(fbx)

    for row, jobs in sorted(wanted.items()):
        entry_row = action_sheet.rows[row]
        timeline_id = entry_row["AnimationEnd"]
        timeline = timeline_sheet.rows[timeline_id]
        key, mode = timeline["Key"], timeline["ActionTimelineIDMode"]
        cues = [c for c in data["actions"][str(row)]["motion"].get("release", []) if int(c["actorIndex"]) == 0]
        first = []
        for cue in cues:
            if cue["clip"] not in first: first.append(cue["clip"])
        if not first:
            index["gaps"][str(row)] = "no actor-0 C010 take in the release timeline"
            continue
        pap = None
        if mode == 2 and key.startswith("ws/"): pap = BASE + key.split("/")[1] + "/" + key + ".pap"
        elif mode == 1: pap = BASE + "bt_common/" + key + ".pap"
        row_clips = {}
        for take in first:
            evidence = {"actionRow": row, "jobs": jobs, "actionTimelineId": timeline_id, "timelineKey": key, "timelineMode": mode,
                        "tmb": f"chara/action/{key}.tmb"}
            fbx = None
            if pap and source.packed(pap) is not None:
                if pap not in papcache:
                    raw = source.read(pap)
                    papcache[pap] = (raw, animation(raw))
                raw, info = papcache[pap]
                fbx = exported(row, take, raw, info, {**evidence, "pap": pap})
            if fbx is None and any(a["name"] == take for a in container_info["animations"]):
                fbx = exported(row, take, container, container_info, {**evidence, "pap": f"catalog id {CONTAINER_RECORD} ({record['member']})"})
            if fbx is None:
                index["gaps"].setdefault(str(row), []).append(f"take {take} not found in {pap or 'any per-timeline PAP'} nor the shared container")
                continue
            row_clips[take] = {"clip": f"r{row}_{take}", "fbx": fbx}
        if row_clips: index["rows"][str(row)] = {"jobs": jobs, "timelineKey": key, "mode": mode, "takes": row_clips}
    write_json(OUT/"index.json", index)
    print(json.dumps({"rows": len(index["rows"]), "gaps": index["gaps"]}, ensure_ascii=False))
    if options.no_build: return
    identities = json.loads((PROJECT/"config/characters/appearance.json").read_text("utf-8"))["identities"]
    bodies = {}
    for identity in identities: bodies.setdefault(identity["modelRaceCode"], identity["sourceMenuId"])
    if options.races: bodies = {c: m for c, m in bodies.items() if c in options.races.split(",")}

    def build(entry):
        code, menu = entry
        folder = OUT/code
        folder.mkdir(exist_ok=True)
        spec = {}
        for row, item in index["rows"].items():
            for take, clip in item["takes"].items(): spec[clip["clip"]] = {"path": clip["fbx"], "retarget": code != "c0101"}
        write_json(folder/"poses.json", spec)
        scene = PROJECT/("state/conversion-cache/c0101/player-starter.scn" if code == "c0101" else f"state/conversion-cache/creation/races/{menu}/THM.scn")
        run([next((ENGINE/"godot").glob("*console.exe")), "--headless", "--log-file", folder/"build.log", "--path", ACTOR,
             "--script", "build_story_clips.gd", "--", folder/"poses.json", folder/"release.res", scene])
        return code
    with ThreadPoolExecutor(max_workers=min(options.workers, 3)) as workers:
        print("built", list(workers.map(build, bodies.items())))


if __name__ == "__main__":
    main()
