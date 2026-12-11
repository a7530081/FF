"""Bind local TC weaponskills to their exact c0101 weapon-family PAP and TMB cues."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sys
import zlib

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT / "tools"), str(PROJECT / "tools/asset_formats"), str(PROJECT / "tools/job_audit")]
from asset_catalog import configuration, connect, materialize
from export_native_clip import export
from inspect_native import animation
from local_excel import read_sheet
from native_vfx import tmb


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("tables", "xat", "skeleton"):
        parser.add_argument("--" + arg, required=True, type=Path)
    parser.add_argument("--job",choices=["MRD","ARC"],default="MRD")
    args = parser.parse_args()
    prepare(args.job,args.tables,args.xat,args.skeleton)


def prepare(job, tables, xat, skeleton):
    name, family, ids = {"MRD":("marauder","bt_2ax_emp",{31,37,46,48,7531}),
                         "ARC":("archer","bt_2bw_emp",{97,98,100,101})}[job]
    actor = PROJECT / "state/conversion-cache/c0101"
    config_path = actor / f"source-config-{name}.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    raw_dir = actor / f"{name}-motion"
    raw_dir.mkdir(exist_ok=True)
    sources, exported, schedules = {}, {}, {}
    catalog = configuration()
    schemas = PROJECT / "tools/job_audit/schemas"
    action = read_sheet(tables, "Action", schemas, row_ids=ids)
    timeline = read_sheet(tables, "ActionTimeline", schemas, row_ids={x["AnimationEnd"] for x in action.rows.values()})
    animations = {}
    with closing(connect(catalog["catalog"])) as db:
        def read_source(native_path):
            key = f"{zlib.crc32(native_path.encode()) ^ 0xffffffff:08x}"
            rows = db.execute("SELECT id FROM assets WHERE path_hash=?", (key,)).fetchall()
            if len(rows) != 1:
                raise ValueError(f"Missing or ambiguous source {native_path}")
            item = materialize(db, rows[0][0], Path(catalog["cache"]))
            sources[native_path] = {"catalogId": rows[0][0], "sha256": item["sha256"]}
            return Path(item["output"]).read_bytes()

        def add_clip(path, name, clip):
            data = read_source(path)
            pap = animation(data)
            matches = [item["havok_index"] for item in pap["animations"] if item["name"] == name]
            if len(matches) != 1:
                raise ValueError(f"Unexpected animation name in {path}: {name}")
            source = raw_dir / (clip + ".hkt")
            source.write_bytes(data[pap["havok_offset"]:pap["tmb_offset"]])
            output = raw_dir / (clip + ".fbx")
            result = export(xat, source, skeleton, matches[0], output)
            exported[clip] = {"pap": path, "entry": name, "havokIndex": matches[0], "fbxSha256": result["output_sha256"]}
            animations[clip] = str(output)

        base = "chara/human/c0101/animation/a0001/"
        resident = base + family + "/resident/"
        add_clip(resident + "idle.pap", "cbbm_id0", "idle")
        for name, clip in [("cbbm_01f_lp0", "move_forward"), ("cbbm_01b_lp0", "move_backward"),
                           ("cbbm_02f_lp0", "run_forward"), ("cbbm_sprint_lp0", "sprint"),
                           ("cbbm_jump_1", "jump_start"), ("cbbm_jump_2", "jump_air"), ("cbbm_jump_3", "jump_land")]:
            add_clip(resident + "move_a.pap", name, clip)
        for row_id, row in action.rows.items():
            entry = timeline.rows[row["AnimationEnd"]]
            key = entry["Key"]
            mode = entry["ActionTimelineIDMode"]
            if mode == 2 and key.startswith("ws/"):
                pap = base + key.split("/")[1] + "/" + key + ".pap"
            elif mode == 1:
                pap = base + "bt_common/" + key + ".pap"
            else:
                raise ValueError(f"Unhandled PAP lookup mode {mode} for {key}")
            tmb_path = "chara/action/" + key + ".tmb"
            sequence = []
            for cue in tmb(read_source(tmb_path))["entries"]:
                if cue["tag"] != "C010" or cue.get("actorIndex") != 0:
                    continue
                name = cue["path"]
                clip = f"action_{row_id}_{name}"
                if clip not in animations:
                    add_clip(pap, name, clip)
                sequence.append({"clip": clip, "frame": cue["actorTime"] + cue["trackTime"] + cue["time"],
                                 "duration": cue["duration"], "sourceFrames": cue["animationFrameRange"],
                                 "timeControl": cue["timeControl"]})
            if not sequence:
                raise ValueError(f"No bound caster motion for {key}")
            schedules[str(row_id)] = sorted(sequence, key=lambda cue: cue["frame"])
    config.update(animations=animations, action_sequences=schedules,
                  one_shots=[clip for clip in animations if clip.startswith("action_")])
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    report = {"sourceTables": action.sources + timeline.sources, "sources": sources, "clips": exported,
              "actionSequences": schedules, "presentationFrameRate": 30,
              "scope": "Source PAP, weapon-specific directory, TMB C010 names and frame ranges. Presentation uses a 30-fps clock. Authoritative damage resolves separately."}
    (PROJECT / f"evidence/client/starter-{job.lower()}-motion-source.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
