"""Coverage of the shared action library: per Action row, which presentation stages resolve and can be drawn.

Reads state/conversion-cache/vfx/actions (built by prepare_action_library.py); reads no game archive.
"Drawable" mirrors NativeTimelineVisual.prepare_calls: Powder, Windmill, Model and Quad particles with a
primary texture and a life, plus LightModel with an embedded model. Everything else is counted by reason.
It also tests the AVFX frame-rate question on every carried (Linear/Spline binder) effect: the binder's
arrival frame must coincide with the target-side events of the same timeline if AVFX frames equal TMB frames.
Writes evidence/client/spell-chain/coverage.json and coverage.md.
"""
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
LIB = PROJECT/"state/conversion-cache/vfx/actions"
OUT = PROJECT/"evidence/client/spell-chain"
TYPES = ["Parameter", "Powder", "Windmill", "Line", "Laser", "Model", "Polyline", "Reserve0", "Quad", "Polygon",
         "Decal", "DecalRing", "Disc", "LightModel"]
DRAWN = {1, 2, 5, 8}
SHAPES = {3, 4, 6, 10, 11, 12}   # NativeParticleShapes.gd: geometry inferred from the particle's Data block
UNTEXTURED = {3, 6, 12}           # drawn from vertex colours alone
# Client clips packed for the player bodies (NativeActionLibrary.CLIP_NAMES).
PLAYER_CLIPS = {"cbbm_mgc_thm_1", "cbbm_mgc_thm_2lp", "cbbm_mgc_thm_3", "cbbm_mgc_thm_3b", "cbbm_mgc_thm_3c"}
# Rows the client still routes through an older typed presenter unless --generic-actions is given.
LEGACY = {97: "ArcherSkill", 98: "ArcherSkill", 100: "ArcherSkill", 101: "ArcherSkill", 110: "ArcherSkill",
          31: "MarauderSkill", 37: "MarauderSkill", 41: "MarauderSkill", 42: "MarauderSkill", 46: "MarauderSkill",
          48: "MarauderSkill", 7531: "MarauderSkill", 119: "ConjurerSpell", 120: "ConjurerSpell", 121: "ConjurerSpell",
          135: "ConjurerSpell", 136: "ConjurerSpell", 3573: "LeyLines", 364: "AcidMist", 114: "typed (ActionPresentation)",
          3561: "typed (ActionPresentation)", 7422: "typed (ActionPresentation)", 16507: "typed (ActionPresentation)",
          351: "typed enemy", 555: "typed enemy", 556: "typed enemy", 9: "typed", 25798: "typed"}


def stage(data, calls, in_hit=False):
    drawn, skipped, sides = 0, {}, {"caster": 0, "target": 0}
    for call in calls:
        if call.get("duplicateOfRelease"): continue
        effect = data["effects"].get(call.get("path", ""))
        if effect is None:
            skipped["effect-unresolved"] = skipped.get("effect-unresolved", 0)+1
            continue
        for dropped in effect.get("skippedBirths", []): skipped["bind-point-unsupported"] = skipped.get("bind-point-unsupported", 0)+1
        for birth in effect.get("births", []):
            particle = effect["particles"][int(birth["particle"])]
            kind = int(particle["type"])
            light = kind == 13 and particle.get("model") is not None
            others = [slot for slot in particle.get("textureSlots") or [] if slot != "TC1"]
            slotless = particle.get("texture") is None and "textureSlots" in particle and not others
            # NativeTimelineVisual.DRAW_MAPLESS_MODELS is off.
            plain = False and slotless and kind in (5, 13) and particle.get("model") is not None and int(particle["model"]) < len(effect.get("models", []))
            if particle.get("texture") is None and others: reason = "distortion-or-secondary-only:"+TYPES[kind]
            elif particle.get("texture") is None and kind in (5, 13): reason = "model-without-map:"+TYPES[kind]
            elif particle.get("texture") is None and not plain and not (slotless and kind in UNTEXTURED): reason = "no-texture:"+TYPES[kind]
            elif float(particle.get("life") or 0) <= 0: reason = "zero-life"
            elif kind not in DRAWN and kind not in SHAPES and not light: reason = "unsupported:"+TYPES[kind]
            elif particle.get("texture") is None: reason = None
            elif particle["texture"] not in data["textures"]: reason = "texture-missing"
            else: reason = None
            if reason:
                skipped[reason] = skipped.get(reason, 0)+1
                continue
            side = int(birth["anchor"])
            if side < 0: side = 1 if in_hit or int(call.get("actorIndex", 0)) == 1 else 0
            sides["target" if side else "caster"] += 1
            drawn += 1
    return {"calls": len([c for c in calls if not c.get("duplicateOfRelease")]), "drawn": drawn, "skipped": skipped, **sides}


def arrivals(data, action):
    """Frame-rate test rows for carried effects of one action."""
    rows = []
    target_times = set()
    release = action["visualCalls"].get("release", [])
    for call in release:
        effect = data["effects"].get(call.get("path", ""), {})
        births = effect.get("births", [])
        carried = {int(b["binder"]) for b in births if int(b.get("binder", -1)) >= 0}
        target_only = births and all(int(b["anchor"]) == 1 or (int(b["anchor"]) < 0 and int(call.get("actorIndex", 0)) == 1) for b in births)
        if target_only: target_times.add(int(call["time"])+int(call.get("actorTime", 0))+int(call.get("trackTime", 0)))
    for call in release:
        effect = data["effects"].get(call.get("path", ""), {})
        for index, binder in enumerate(effect.get("binders", [])):
            if int(binder.get("type", 0)) not in (1, 2) or "carryOver" not in binder: continue
            if binder["goal"].get("BPT") == binder["start"].get("BPT"): continue
            keys = binder["carryOver"]
            full = next((k["time"] for k in keys if k["data"][2] >= 0.999), None)
            if full is None: continue
            first = min((int(b["frame"]) for b in effect.get("births", []) if int(b.get("binder", -1)) == index), default=None)
            if first is None: continue
            onset = int(call["time"])+int(call.get("actorTime", 0))+int(call.get("trackTime", 0))
            rows.append({"effect": call["path"], "binder": ["Point", "Linear", "Spline"][int(binder["type"])],
                "callFrame": onset, "firstBirth": first, "keysFull": full,
                "arrivalAt30": onset+full-first if first else onset+full, "arrivalAt60": onset+(full-first if first else full)/2})
    return rows, sorted(target_times)


def release_rows():
    """Rows whose first release take is exported in vfx/release-motions (prepare_release_motions.py)."""
    path = LIB.parent/"release-motions/index.json"
    return set(json.loads(path.read_text("utf-8"))["rows"]) if path.exists() else set()


def main():
    data = json.loads((LIB/"presentation.json").read_text("utf-8"))
    exported = release_rows()
    audio = json.loads((LIB/"audio-bindings.json").read_text("utf-8"))
    rows, rate = [], []
    for key, action in sorted(data["actions"].items(), key=lambda item: int(item[0])):
        row_id = int(key)
        owner = data.get("owners", {}).get(key, {})
        calls = action.get("visualCalls", {})
        sounds = {phase: [Path(e["path"]).name for e in audio["bindings"].get("%d.%s" % (row_id, phase), {}).get("release", {}).get("events", []) if e.get("decodedAudio")]
                  for phase in ("charge", "release", "impact", "hit")}
        takes = [m["clip"] for m in action.get("motion", {}).get("release", [])]
        is_player = bool(owner.get("abilities"))
        row = {"action": row_id, "name": action.get("name", ""),
            "owners": sorted({job for a in owner.get("abilities", []) for job in a.get("jobs", [])}) or sorted({a if isinstance(a, str) else a.get("attack", "") for a in owner.get("enemyAttacks", [])}),
            "kind": "player" if is_player else "enemy",
            "castTime100ms": action.get("castTime100ms", 0),
            "charge": stage(data, calls.get("charge", [])), "release": stage(data, calls.get("release", [])),
            "hit": stage(data, calls.get("hit", []), True),
            "sounds": sounds, "releaseTakes": takes,
            "releaseClip": ("release library" if key in exported else "packed" if takes and takes[0] in PLAYER_CLIPS else "substituted: cast_release" if takes and takes[0].startswith("cbbm_mgc_") else "not packed") if is_player else "enemy clip via encounter binding",
            "impactFrame": action.get("impactFrame"), "impactSource": action.get("impactSource"),
            "clientRoute": LEGACY.get(row_id, "shared chain")}
        found, target_times = arrivals(data, action)
        # Target-track sounds of the same timeline are target-side events too.
        target_times = sorted(set(target_times) | {int(e["time"])+int(e.get("actorTime", 0))+int(e.get("trackTime", 0))
            for e in audio["bindings"].get("%d.impact" % row_id, {}).get("release", {}).get("events", [])})
        for item in found:
            near = min(target_times, key=lambda t: abs(t-item["arrivalAt30"]), default=None)
            item.update({"action": row_id, "name": row["name"], "targetEventFrames": target_times, "nearestTargetEvent": near,
                "delta30": None if near is None else item["arrivalAt30"]-near,
                "delta60": None if near is None else round(item["arrivalAt60"]-min(target_times, key=lambda t: abs(t-item["arrivalAt60"])), 1)})
            rate.append(item)
        rows.append(row)
    missing = sorted(key for key, value in data.get("enemyAttacks", {}).items() if value.get("sourceActionId") is None)
    result = {"library": str(LIB.relative_to(PROJECT)).replace("\\", "/"), "actions": rows, "enemyAttacksWithoutActionRow": missing,
        "unresolved": data.get("unresolvedActions", {}), "frameRateTest": rate,
        "unsupportedSounds": audio.get("unsupportedSounds", {}), "unsupportedEmitterSounds": audio.get("unsupportedEmitterSounds", {}), "emptySounds": list(audio.get("emptySounds", {}))}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/"coverage.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), "utf-8")

    def cell(s):
        if not s["calls"]: return "none in source"
        text = "%d drawn" % s["drawn"]
        if s["skipped"]: text += "; skipped " + ", ".join("%s x%d" % kv for kv in sorted(s["skipped"].items()))
        return text
    lines = ["Evidence tiers: this table is static analysis of the built library (what resolves and what the interpreter can draw). "
        "Headless client results for the THM/BLM kit are in kit-summary.json. Rendered frames exist only for Fire 141, Blizzard 142 and Thunder 144 (core/).", "",
        "| Action | Name | Owner | Cast VFX | Release VFX (caster/target layers) | Hit-timeline VFX | Sounds cast/rel/impact/hit | Release take | Impact frame (source) | Client route |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %d | %s | %s | %s | %s (%d/%d) | %s | %d/%d/%d/%d | %s (%s) | %s (%s) | %s |" % (r["action"], r["name"], ",".join(r["owners"]),
            cell(r["charge"]), cell(r["release"]), r["release"]["caster"], r["release"]["target"], cell(r["hit"]),
            len(r["sounds"]["charge"]), len(r["sounds"]["release"]), len(r["sounds"]["impact"]), len(r["sounds"]["hit"]),
            ",".join(r["releaseTakes"]) or "-", r["releaseClip"], r["impactFrame"], r["impactSource"], r["clientRoute"]))
    lines += ["", "Enemy attacks without an Action row (no source chain; they keep their existing presentation): " + ", ".join(missing), "",
        "| Action | Carried effect | Binder | Call frame | Arrival @30 | Target events | delta @30 | delta @60 |", "|---|---|---|---|---|---|---|---|"]
    for item in rate:
        lines.append("| %d %s | %s | %s | %d | %s | %s | %s | %s |" % (item["action"], item["name"], Path(item["effect"]).name, item["binder"], item["callFrame"],
            item["arrivalAt30"], item["targetEventFrames"], item["delta30"], item["delta60"]))
    (OUT/"coverage.md").write_text("\n".join(lines)+"\n", "utf-8")
    totals = {"actions": len(rows), "releaseDrawn": sum(1 for r in rows if r["release"]["drawn"]), "noReleaseVfx": [r["action"] for r in rows if not r["release"]["drawn"]],
        "withImpactFrame": sum(1 for r in rows if r["impactFrame"] is not None), "carried": len(rate),
        "delta30": sorted(i["delta30"] for i in rate if i["delta30"] is not None), "delta60": sorted(i["delta60"] for i in rate if i["delta60"] is not None)}
    print(json.dumps(totals, ensure_ascii=False))


if __name__ == "__main__":
    main()
