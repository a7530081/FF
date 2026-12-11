"""Contact sheet (up to 16 NPCs) for one pack of data/territories/npcs/<bg>.appearance.json (phase 2, 2026-12-05).

Picks the 16 distinct appearances deliberately, not the first 16: greedy cover of race model codes (those absent from the first four packs first),
non-human, posed, weapon-attached families, weapon gaps and skeleton gaps; the rest are filled by placement order of tier.
Renders the standalone stills with tools/engine_route/render_town_npc_stills.gd (Godot, no server), then composes the 4x4 sheet with labels.
Run: python -I -X utf8 tools/territory/npcs/render_pack_sheet.py <bg> [--seed N]
Output: evidence/territories/town-npcs/<bg>/NNN_<base>_<key>.png, sheet.png, jobs.json, selection.json.  Engineering stills only; not the game client.
"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GODOT = ROOT / "work/engine_route/godot/Godot_v4.7.2-stable_win64_console.exe"
FIRST_FOUR = ("w1t1", "w1t2", "w1f1", "w1f2")


def load(bg):
    return json.loads((ROOT / f"data/territories/npcs/{bg}.appearance.json").read_text("utf-8"))


def seen_before(bg):
    """race models used by the first four packs and by earlier phase-2 packs in list order."""
    order = ["w1e4", "s1t1", "s1t2", "f1t1", "f1t2", "s1f4", "f1f1", "w1e6", "w1f3", "w1f4", "f1f2", "f1f3", "s1f5", "f1f4", "s1f2", "s1f3", "r1f1", "l1f1", "w1f5", "s1f1"]
    s = set()
    for b in list(FIRST_FOUR) + order[:order.index(bg)]:
        p = ROOT / f"data/territories/npcs/{b}.appearance.json"
        if p.exists():
            for a in json.loads(p.read_text("utf-8"))["appearances"].values():
                s.add(a.get("raceModel") or a.get("route"))
    return s


def select(doc, bg):
    apps = doc["appearances"]
    first = {}
    for p in doc["placements"]:        # first placement (by tier) of each appearance, for the label
        if p["appearance"] and p["appearance"] not in first:
            first[p["appearance"]] = p
    prior = seen_before(bg)
    cats = {}
    for k, a in apps.items():
        c = []
        rm = a.get("raceModel") or a.get("route")
        c.append(("race", rm, rm not in prior))
        if a.get("route"):
            c.append(("nonhuman", a.get("modelChara"), True))
        if a.get("pose") and a["pose"] != "standing":
            c.append(("pose", a["pose"], True))
        if a.get("weaponAttach"):
            c.append(("weapon", a["weaponAttach"]["family"], True))
        if a.get("weaponGap"):
            c.append(("weaponGap", a["weaponGap"]["kind"], True))
        if a.get("skeletonGaps"):
            c.append(("skeletonGap", "hair", True))
        cats[k] = c
    chosen, covered = [], set()
    while len(chosen) < 16:
        best, best_score = None, 0
        for k in apps:
            if k in chosen or k not in first:
                continue
            score = sum((3 if new else 1) for t, v, new in cats[k] if (t, v) not in covered)
            if score > best_score:
                best, best_score = k, score
        if best is None:
            break
        chosen.append(best)
        covered |= {(t, v) for t, v, _ in cats[best]}
    for k in apps:                       # fill up
        if len(chosen) >= 16:
            break
        if k not in chosen and k in first:
            chosen.append(k)
    return chosen, first, cats, prior


def main():
    bg = sys.argv[1]
    doc = load(bg)
    chosen, first, cats, prior = select(doc, bg)
    out = ROOT / f"evidence/territories/town-npcs/{bg}"
    out.mkdir(parents=True, exist_ok=True)
    jobs, sel = [], []
    for i, k in enumerate(chosen):
        a, p = doc["appearances"][k], first[k]
        png = out / f"{i:02d}_{p['baseId']}_{k[:8]}.png"
        if a.get("route"):
            job = {"scene": str(ROOT / a["root"] / a["scene"]), "out": str(png), "scale": 1.0, "clip": a["clip"], "frame": "bones"}
        else:
            job = {"scene": str(ROOT / a["root"] / a["scene"]), "out": str(png), "scale": (a.get("heightScale") or 1.0) * (p["scale"][1] if isinstance(p["scale"], list) else p["scale"]), "clip": "idle"}
            if a.get("pose") and a["pose"] != "standing":
                job["frame"] = "bones"
        jobs.append(job)
        sel.append({"i": i, "key": k, "baseId": p["baseId"], "name": p["name"], "raceModel": a.get("raceModel") or a.get("route"), "newRace": (a.get("raceModel") or a.get("route")) not in prior,
                    "weapon": (a.get("weaponAttach") or {}).get("family"), "weaponGap": (a.get("weaponGap") or {}).get("kind"), "pose": a.get("pose"),
                    "cats": [f"{t}:{v}" for t, v, _ in cats[k]], "png": png.name})
    (out / "jobs.json").write_text(json.dumps(jobs, indent=1), "utf-8")
    (out / "selection.json").write_text(json.dumps(sel, ensure_ascii=False, indent=1), "utf-8")
    r = subprocess.run([str(GODOT), "--path", str(ROOT / "tools/engine_route/NativeActor"), "--script", "../render_town_npc_stills.gd", "--", str(out / "jobs.json")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((r.stdout or "")[-600:], (r.stderr or "")[-300:])
    from PIL import Image, ImageDraw
    cw, ch = 300, 500
    sheet = Image.new("RGB", (cw * 4, ch * ((len(sel) + 3) // 4)), (40, 44, 50))
    d = ImageDraw.Draw(sheet)
    for s in sel:
        f = out / s["png"]
        if f.exists():
            im = Image.open(f).convert("RGB").resize((cw, ch))
            x, y = (s["i"] % 4) * cw, (s["i"] // 4) * ch
            sheet.paste(im, (x, y))
            d.text((x + 4, y + 2), f"{s['i']} {s['baseId']} {s['raceModel']}{'*' if s['newRace'] else ''} w={s['weapon'] or s['weaponGap'] or '-'}", fill=(255, 255, 0))
    sheet.save(out / "sheet.png")
    print("sheet", out / "sheet.png", "selected", len(sel))


if __name__ == "__main__":
    main()
