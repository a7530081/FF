"""Regenerate the machine inputs of the doh-BSM definitions with the project's own quest tools, outside the repo.

  python -I -B -X utf8 gen_inputs.py --out <empty scratch dir>

writes <out>/records.json (work/quest-data build_record for the 13 quests), <out>/scenes/<id>.json (work/lane-scenes build_one: the scene
map in the installed scenes/<id>.json shape) and <out>/definitions.json (work/e25d/tools/build_playable_e25d.py plan()).
The project tools are IMPORTED / COPIED, never edited: the two lane-scenes helpers and the e25d builder are copied into <out>/_tools
with string patches that are asserted (module paths, output dirs, the kept-list tail). Nothing is written to the repo.
Takes about 30 s (loads the quest sheets and the evidence pack indices).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import doh_bsm_common as C  # noqa: E402

IDS = [C.JOIN] + C.CHAIN


def patched(src: Path, dst: Path, pairs):
    text = src.read_text(encoding="utf-8")
    for old, new in pairs:
        if old not in text:
            raise SystemExit("patch anchor missing in %s: %r" % (src.name, old[:60]))
        text = text.replace(old, new)
    dst.write_text(text, encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out).resolve()
    if out == C.ROOT or C.ROOT in out.parents:
        raise SystemExit("refusing to write inside the repo: " + str(out))
    tools = out / "_tools"
    tools.mkdir(parents=True, exist_ok=True)
    R = C.ROOT
    # ---- 1. records (work/quest-data/build_quest_steps.build_record, imported read-only)
    sys.path.insert(0, str(R / "work/quest-data"))
    sys.dont_write_bytecode = True
    import build_quest_steps as B  # noqa: E402
    ctx = B.load_ctx()
    recs = {}
    for q in IDS:
        mem = [{"group": "class", "name": "BSM", "role": "chain", "phase": "class", "abbr": "BSM"}]
        recs[str(q)] = B.build_record(ctx, q, mem, None)
    (out / "records.json").write_text(json.dumps(recs, ensure_ascii=False), encoding="utf-8")
    # ---- 2. scene maps (work/lane-scenes copies with the output dirs redirected)
    for n in ("scene_mapper.py", "sapphire_ref.py"):
        shutil.copy(R / "work/lane-scenes" / n, tools / n)
    patched(R / "work/lane-scenes/build_scenes.py", tools / "build_scenes.py", [
        ('OUT = HERE / "changed/data/original-client/quests/scenes"', 'OUT = HERE / "o_scenes"'),
        ('RES = HERE / "results"', 'RES = HERE / "o_res"')])
    sys.path.insert(0, str(tools))
    import build_scenes as BS  # noqa: E402
    import scene_mapper as M  # noqa: E402
    import sapphire_ref as SR  # noqa: E402
    by = SR.load_methods()
    (out / "scenes").mkdir(exist_ok=True)
    for q, rec in sorted(recs.items(), key=lambda kv: int(kv[0])):
        doc = BS.build_one(q, rec, M.load_scene(q), by, None)
        (out / "scenes" / (q + ".json")).write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    # ---- 3. plan() via a patched copy of the e25d builder
    sm = C.jload(R / "data/story/quests/scene-map.json")["quests"]
    idx = {q: {"sceneDispatch": sm.get(q, {}).get("basis"), "clientEvidenceComplete": False} for q in recs}
    (out / "index.json").write_text(json.dumps(idx), encoding="utf-8")
    e25 = tools / "build_playable_e25d.py"
    patched(R / "work/e25d/tools/build_playable_e25d.py", e25, [
        ("ROOT = HERE.parents[2]", "ROOT = Path(%r)" % str(R)),
        ('records = json.load(open(ROOT / "work/quest-data/cache/records.json", encoding="utf8"))',
         "records = json.load(open(Path(%r), encoding=\"utf8\"))" % str(out / "records.json")),
        ('index = {q["questId"]: q for q in json.load(open(ROOT / "data/original-client/quests/index-quests.json", encoding="utf8"))["quests"]}',
         "index = {int(k): v for k, v in json.load(open(Path(%r), encoding=\"utf8\")).items()}" % str(out / "index.json")),
        ("COUNTER_HOLDS = held_counter_reasons()", "COUNTER_HOLDS = collections.defaultdict(list)"),
        ("\nbind_seagrot_result()\n", "\npass\n"),
        ("for quest in DEFS + ordered:", "for quest in DEFS:")])
    env = dict(os.environ, E25C_SCENES=str(out / "scenes"))
    gen = out / "gen"
    gen.mkdir(exist_ok=True)
    r = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(e25), str(gen)], env=env, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.stderr.write(r.stderr[-2000:])
        raise SystemExit("e25d builder failed")
    shutil.copy(gen / "definitions.json", out / "definitions.json")
    print("records %d, scenes %d, definitions %d -> %s" % (len(recs), len(recs), len(C.jload(out / "definitions.json")["quests"]), out))


if __name__ == "__main__":
    main()
