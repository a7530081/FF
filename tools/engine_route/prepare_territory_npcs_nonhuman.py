"""Convert the non-human (monster / demihuman ModelChara) standing NPCs of the Ul'dah territories through the existing
territory-monster route (state/conversion-cache/territory-monsters: w1f1/convert.py convert() for monsters,
convert_territory.build_demihuman() for demihumans), written under state/conversion-cache/town-npcs/_nonhuman/.

Nothing of the territory-monsters tools is modified: the demihuman builder reads an NpcEquip row, so the ENpcBase
equipment fields are handed to it as a synthetic NpcEquip row (ids 9000000+ENpcBase id, only inside this process).
Run: python -I -X utf8 tools/engine_route/prepare_territory_npcs_nonhuman.py
Writes _nonhuman/index.json: ENpcBase id -> {kind, label, dir, scene, idleClip, clips, ok, failures}.
"""
import json, sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
HERE = PROJECT / "state/conversion-cache/territory-monsters"
OUT = PROJECT / "state/conversion-cache/town-npcs/_nonhuman"
sys.path.insert(0, str(HERE / "w1f1")); sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PROJECT / "tools/territory")); sys.path.insert(0, str(PROJECT / "tools/job_audit"))
import convert as c                     # noqa: E402
import convert_territory as ct          # noqa: E402
import build_spawns as bs               # noqa: E402
from build_job_trials import TABLES     # noqa: E402
from local_excel import read_sheet      # noqa: E402

BGS = ("w1t1", "w1t2", "w1f1", "w1f2")
if "--bgs" in sys.argv:        # phase 2: only these packs; existing index.json entries are kept
    BGS = tuple(sys.argv[sys.argv.index("--bgs") + 1].split(","))
SLOT_FIELDS = {"Head": 2, "Body": 3, "Hands": 4, "Legs": 5, "Feet": 6}


class _Sheet:
    def __init__(self, rows):
        self.rows = rows


def main():
    npc_rows = {}
    real_read = ct.read_sheet

    def read(table, sheet, row_ids=None, *a, **k):
        if sheet == "NpcEquip" and row_ids and all(r in npc_rows for r in row_ids):
            return _Sheet({r: npc_rows[r] for r in row_ids})
        return real_read(table, sheet, row_ids=row_ids, *a, **k)
    ct.read_sheet = read
    # Standing NPC demihumans (moogles, d0001) have no bt_swd_sld combat PAPs: only the common resident idle (cbnm_id0) is used.
    ct.DEMI_CLIPS = [("idle", "bt_common/resident/idle.pap", "cbnm_id0")]
    c.SOURCE = c.Source(c.SQPACK)
    # phase 2: god/event monsters (m8067, m8153, m8177, m8277, m8325) have the resident clips cbnm_id0/cbnm_idact1 but no cbbm_id0: the route
    # then wrote idle=null and the Godot build hung until its 300 s timeout.  The same NPC idle take the demihumans use is chosen instead.
    _pick = c.pick_clips
    def pick_clips(names):
        roles, chain = _pick(names)
        if roles["idle"] is None and "cbnm_id0" in set(names):
            roles["idle"] = "cbnm_id0"
        return roles, chain
    c.pick_clips = pick_clips
    c.OUT = OUT
    OUT.mkdir(parents=True, exist_ok=True)
    charas = real_read(TABLES, "ModelChara")
    todo = {}
    scope = set()   # the placements the appearance manifests list as non-human (same tiers as the human conversion)
    for bg in BGS:
        manifest = json.loads((PROJECT / f"data/territories/npcs/{bg}.appearance.json").read_text("utf-8"))
        scope |= {p["baseId"] for p in manifest["placements"] if p["modelKind"] in ("monster", "demihuman")}
    for bg in BGS:
        doc = json.loads((PROJECT / f"data/territories/npcs/{bg}.json").read_text("utf-8"))
        for bid in scope:
            if str(bid) in doc["bases"]:
                todo[bid] = doc["bases"][str(bid)]["appearance"]
    index = json.loads((OUT / "index.json").read_text("utf-8")) if ("--bgs" in sys.argv and (OUT / "index.json").exists()) else {}
    by_chara = {}
    for base_id, a in sorted(todo.items()):
        old = index.get(str(base_id))
        if "--bgs" in sys.argv and old and old.get("scene") and old.get("idleClip") and Path(old["scene"]).exists():
            continue        # phase 2: finished entries are kept, only missing or failed ones are converted
        mc_id = a["modelCharaId"]
        mc = charas.rows[mc_id]
        variant = mc["Column7"] or 1
        paths = bs.model_paths(mc, variant)
        if paths["type"] == "monster" and c.SOURCE.packed(paths["sklb"]) is None:
            m = paths["mdl"].split("/")[2]
            paths["sklb"] = f"chara/monster/{m}/skeleton/base/b0001/skl_{m}b0001.sklb"
        entry = {"modelChara": mc_id, "modelType": paths["type"], "nativePaths": paths, "status": "derived", "sePack": mc["Column4"],
                 "usedBy": [f"town-npcs.ambient.{base_id}.{base_id}"], "existingScenes": []}
        if paths["type"] == "monster" and mc_id in by_chara:        # phase 2: one conversion per monster ModelChara (a failing one is not retried for every base)
            index[str(base_id)] = by_chara[mc_id]
            continue
        if paths["type"] == "monster":
            log = c.convert(entry)
            scene = OUT / log["label"] / "enemy.scn" if (OUT / log["label"] / "enemy.scn").exists() else None
            if scene is None:
                alt = next((OUT / log["label"]).glob("*.scn"), None)
                scene = alt
            anim = (log.get("binding") or {}).get("value", {}).get("animations", {})
            index[str(base_id)] = {"kind": "monster", "modelChara": mc_id, "label": log["label"], "dir": str(OUT / log["label"]), "scene": str(scene) if scene else None,
                                   "idleClip": anim.get("idle"), "clips": anim, "ok": bool(log["ok"]),
                                   "failures": [f for f in log["failures"] if f.get("stage") != "clip-selection"] or None}
        else:
            eq = {f"Column{col}": (a["equipment"].get(slot) or {}).get("raw", 0) for slot, col in SLOT_FIELDS.items()}
            row_id = 9000000 + base_id
            npc_rows[row_id] = eq
            log = ct.build_demihuman(entry, base_id, row_id, OUT)
            anim = (log.get("binding") or {}).get("value", {}).get("animations", {})
            scene = OUT / log["label"] / "enemy.scn"
            index[str(base_id)] = {"kind": "demihuman", "modelChara": mc_id, "label": log["label"], "dir": str(OUT / log["label"]), "scene": str(scene) if scene.exists() else None,
                                   "idleClip": anim.get("idle"), "clips": anim, "ok": bool(log["ok"]), "slots": [s["slot"] for s in log.get("slots", [])],
                                   "failures": log["failures"] or None}
        if paths["type"] == "monster":
            by_chara[mc_id] = index[str(base_id)]
        print(base_id, json.dumps(index[str(base_id)], ensure_ascii=False)[:400], flush=True)
        (OUT / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False), "utf-8")
    (OUT / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False), "utf-8")


if __name__ == "__main__":
    main()
