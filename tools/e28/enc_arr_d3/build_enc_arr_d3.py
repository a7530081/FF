"""Build data/original-client/encounters/e28-arr-d3/cfc-{9,11,12,13,58}.json (lane enc-arr-d3).

Inputs (read-only): TC sheets (Action, BNpcName, BNpcBase, InstanceContent, InstanceContentTextData), the existing
data/original-client/spawns/encounters/<territory>.json, data/original-client/items/loot.json, catalogue/duties.json,
monster-hp-v3.json and the pinned community encounter source snapshot zip of the world evidence pack.
Output: one inert encounter-script file per duty. Nothing reads these files yet.

Run: python -I -B -X utf8 tools/e28/enc_arr_d3/build_enc_arr_d3.py [--root <repo>] [--out <dir>]
"""
from __future__ import annotations
import json, re, sys, zipfile
import os
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = Path(sys.argv[sys.argv.index("--root") + 1]) if "--root" in sys.argv else HERE.parents[3]
OUT = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT / "data/original-client/encounters/e28-arr-d3"
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

TABLES = Path(os.environ.get("E27_EXD") or (Path(__file__).resolve().parents[3].parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd"))
SCHEMAS = ROOT / "tools/job_audit/schemas"
ZIP = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/sources/encounters/encounter_source_snapshots.zip"
ORIG = "bossmod_original/BossMod.Modules/RealmReborn/"
REBORN = "bossmodreborn/BossMod/Modules/RealmReborn/"
COMMIT_ORIG = "6e74941cb3ad427f04422e98bb1eb348433d8098"
LABELS = ("MEASURED", "INFERRED", "OPEN", "web-sourced, to verify", "改編 fallback")

# ------------------------------------------------------------------ authored boss tables
# ability row: (actionId, caster, bossmodShape (INFERRED), role note, source-file key)
# source keys: R = bossmodreborn module file, O = bossmod_original module file
def A(aid, caster, shape, note, src="R"):
    return dict(aid=aid, caster=caster, shape=shape, note=note, src=src)

CIRC = lambda r: {"kind": "circle", "radius": r}
CONE = lambda r, h: {"kind": "cone", "radius": r, "halfAngleDeg": h}
RECT = lambda l, w: {"kind": "rect", "length": l, "width": w}
NOSHAPE = {"kind": "single-target-or-visual"}

BOSSES = {
 9: [
  dict(role="mid", nameId=1567, bossmodBase=0x477A, files={"R": REBORN + "Dungeon/D08Qarn/D081Teratotaur.cs", "O": ORIG + "Dungeon/D08Qarn/D081Teratotaur.cs"},
       arenaCenter=(-70, -60), arenaNote="bossmod_original ArenaBoundsSquare(20) at (-70,-60)",
       adds=[dict(nameId=1568, base=0x477B, note="DungWespe R0.4, spawns during the fight; AI priority above the boss in both modules")],
       abilities=[A(870, "Boss", NOSHAPE, "auto-attack"), A(42231, "Boss", NOSHAPE, "tankbuster, single target"), A(42232, "Boss", CONE(8.24, 60), "frontal cone"),
                  A(42233, "Boss", CIRC(6), "circle around self"), A(42229, "Boss", CIRC(50), "raidwide, applies Doom (status 5187); the Doomed player stands on the glowing platform (3 EventObj 0x1E87E2-4)"),
                  A(871, "DungWespe", NOSHAPE, "add auto-attack"), A(42230, "DungWespe", NOSHAPE, "add 3.0 s cast on a player (FinalSting)")],
       sequence=[("MortalRay", "Doom must be cleansed on an active platform; platforms alternate on a timer between casts (bossmod_original comment B)")]),
  dict(role="mid", nameId=1569, bossmodBase=0x477C, files={"R": REBORN + "Dungeon/D08Qarn/D082TempleGuardian.cs", "O": ORIG + "Dungeon/D08Qarn/D082TempleGuardian.cs"},
       arenaCenter=(50, -10), arenaNote="bossmod_original ArenaBoundsCircle(15) at (50,-10)",
       adds=[dict(nameId=1490, base=0x477D, note="GolemSoulstone R2.2, Part type, more spawn during the fight; applies Vulnerability Down (350) to the boss while alive (bossmod_original comment)")],
       abilities=[A(872, "Boss", NOSHAPE, "auto-attack", "O"), A(42234, "Boss", CONE(14.2, 60), "frontal cone", "O"), A(42235, "Boss", CONE(14.2, 60), "frontal cone", "O"),
                  A(42236, "Boss", RECT(16.2, 8), "line", "O"), A(42237, "Boss", NOSHAPE, "no cast, random single target stun + knockback", "O"), A(42238, "Boss", CIRC(60), "raidwide", "O")],
       sequence=[]),
  dict(role="final", nameId=1570, bossmodBase=0x477E, files={"R": REBORN + "Dungeon/D08Qarn/D083Adjudicator.cs", "O": ORIG + "Dungeon/D08Qarn/D083Adjudicator.cs"},
       arenaCenter=(238, 0), arenaNote="bossmod_original ArenaBoundsCircle(20) at (238,0)",
       adds=[dict(nameId=1798, base=0x477F, note="MythrilVerge (line) R0.6, spawned by Summon 42243; casts 42244 rect"),
             dict(nameId=1798, base=0x4780, note="MythrilVerge (pulse) R0.6, spawned by Summon 42239; tethers a player (42240), 20 s rect cast 42241 or self-destruct 42242")],
       abilities=[A(872, "Boss", NOSHAPE, "auto-attack"), A(42245, "Boss", NOSHAPE, "tankbuster, single target"), A(42246, "Boss", CIRC(5), "ground circle"),
                  A(42248, "Boss", CONE(40, 60), "frontal cone"), A(42247, "Boss", CIRC(50), "raidwide"), A(42243, "Boss", NOSHAPE, "summons the line verge"),
                  A(42239, "Boss", NOSHAPE, "summons the pulse verge"), A(42244, "MythrilVergeLine", RECT(60.6, 4), "line rect"),
                  A(30506, "MythrilVergePulse", NOSHAPE, "stun before the pull"), A(42240, "MythrilVergePulse", NOSHAPE, "chain pull to the verge (bind, tether 31)"),
                  A(42241, "MythrilVergePulse", RECT(60.6, 4), "20 s rect cast"), A(42242, "MythrilVergeLine/Pulse", CIRC(60), "self-destruct raidwide")],
       sequence=[]),
 ],
 12: [
  dict(role="mid", nameId=1585, bossmodBase=0x48FB, files={"R": REBORN + "Dungeon/D09CuttersCry/D091MyrmidonPrincess.cs"},
       arenaCenter=None, arenaNote="custom polygon in bossmodreborn (not copied)",
       adds=[dict(nameId=1586, base=0x48FC, note="MyrmidonMarshal R2.4; casts Protection 44230 on the princess; AI priority 2"),
             dict(nameId=1587, base=0x48FD, note="MyrmidonGuard R1.95"), dict(nameId=1588, base=0x48FE, note="MyrmidonSoldier R1.05")],
       abilities=[A(870, "all", NOSHAPE, "auto-attack"), A(44226, "MyrmidonPrincess", NOSHAPE, "StoneII visual cast"), A(44227, "Helper", CIRC(5), "ground circle"),
                  A(44228, "MyrmidonPrincess", NOSHAPE, "5.0 s cast on a player, interruptible"), A(44229, "MyrmidonPrincess", CONE(9, 45), "frontal cone"),
                  A(44231, "MyrmidonSoldier/Guard", NOSHAPE, "TrapJaws, no cast"), A(44230, "MyrmidonMarshal", NOSHAPE, "Protection on the princess, no cast")],
       sequence=[]),
  dict(role="mid", nameId=1589, bossmodBase=0x48FF, files={"R": REBORN + "Dungeon/D09CuttersCry/D092GiantTunnelWorm.cs"},
       arenaCenter=None, arenaNote="custom polygon in bossmodreborn (not copied)", adds=[],
       abilities=[A(870, "GiantTunnelWorm", NOSHAPE, "auto-attack"), A(44235, "GiantTunnelWorm", NOSHAPE, "Sandstorm, no cast single target"),
                  A(44236, "GiantTunnelWorm", NOSHAPE, "SandCyclone, no cast, applies Sludge (270)"), A(44232, "Helper", CIRC(4), "SandPillar, 7 helper circles"),
                  A(44233, "GiantTunnelWorm", CIRC(10), "Earthbreak circle"), A(44234, "Helper", CIRC(65), "BottomlessDesert raidwide pull")],
       sequence=[("BottomlessDesert", "raidwide pull, then a big circle marks 3.1 s later (bossmodreborn SandPillarEarthbreak)"),
                 ("SandPillar", "7 circles 4 m apart along a line, one every 0.9 s (bossmodreborn SandPillarEarthbreak)"), ("Earthbreak", "ends the sequence and clears the pillar circles")]),
  dict(role="final", nameId=1590, bossmodBase=0x4900, files={"R": REBORN + "Dungeon/D09CuttersCry/D093Chimera.cs"},
       arenaCenter=None, arenaNote="custom polygon in bossmodreborn (not copied)",
       adds=[dict(nameId=1848, base=0x4901, note="Cacophony orb R1.0, spawned by Cacophony 44239; explodes as ChaoticChorus after about 10.5 s (bossmodreborn)")],
       abilities=[A(870, "Chimera", NOSHAPE, "auto-attack"), A(44241, "Chimera", CONE(9.7, 60), "cleave, no cast"), A(44243, "Chimera", CONE(9.7, 60), "cone"),
                  A(44242, "Chimera", CONE(9.7, 60), "cone"), A(44237, "Chimera", CIRC(9.7), "circle"), A(44238, "Chimera", {"kind": "donut", "inner": 8, "outer": 30}, "donut"),
                  A(44239, "Chimera", NOSHAPE, "5.0 s cast, icon 23 on a player; that player kites the orb"), A(44240, "Cacophony", CIRC(6), "orb explosion"),
                  A(44244, "Chimera", NOSHAPE, "visual"), A(44245, "Helper", CIRC(5), "ground circle")],
       sequence=[]),
 ],
 11: [
  dict(role="mid", nameId=1677, bossmodBase=0x5B5, files={"R": REBORN + "Dungeon/D10StoneVigil/D101ChudoYudo.cs", "O": ORIG + "Dungeon/D10StoneVigil/D101ChudoYudo.cs"},
       arenaCenter=(0, 115), arenaNote="bossmod_original ArenaBoundsSquare(20) at (0,115)", adds=[],
       abilities=[A(870, "Boss", NOSHAPE, "auto-attack"), A(901, "Boss", NOSHAPE, "Rake, extra attack on the tank, no cast"), A(902, "Boss", CONE(10.24, 60), "LionsBreath, 1.0 s cone"),
                  A(903, "Boss", CONE(44.24, 30), "Swinge, 4.0 s long narrow cone")],
       sequence=[]),
  dict(role="mid", nameId=1678, bossmodBase=0x38C7, files={"R": REBORN + "Dungeon/D10StoneVigil/D102Koshchei.cs", "O": ORIG + "Dungeon/D10StoneVigil/D102Koshchei.cs"},
       arenaCenter=(40, -80), arenaNote="bossmod_original ArenaBoundsSquare(10) at (40,-80)",
       adds=[dict(nameId=9910, base=0x38C8, note="Maelstrom visual (BNpcName 大漩渦), spawns during Typhoon and drifts along a line"), dict(nameId=None, base=0x38D0, note="Maelstrom helper, x4; carries Typhoon AOE 28731")],
       abilities=[A(870, "Boss", NOSHAPE, "auto-attack"), A(28732, "Boss", NOSHAPE, "SpikedTail tankbuster"), A(29053, "Boss", CIRC(6), "SonicStorm at a location"),
                  A(28730, "Boss", NOSHAPE, "Typhoon visual; spawns the maelstroms"), A(28731, "MaelstromHelper", CIRC(3), "TyphoonAOE, repeated along each line")],
       sequence=[("Typhoon", "each maelstrom advances 1.745 m every 0.6 s toward the wall; 4 pulses shown first (bossmod_original Typhoon component)")]),
  dict(role="final", nameId=1680, bossmodBase=0x5AF, files={"R": REBORN + "Dungeon/D10StoneVigil/D103Isgebind.cs", "O": ORIG + "Dungeon/D10StoneVigil/D103Isgebind.cs"},
       arenaCenter=(0, -248), arenaNote="bossmod_original ArenaBoundsSquare(20) at (0,-248)", adds=[],
       abilities=[A(870, "Boss", NOSHAPE, "auto-attack"), A(1025, "Boss", CIRC(100), "RimeWreath raidwide"), A(1022, "Boss", CONE(27, 60), "FrostBreath cleave"),
                  A(1023, "Boss", CIRC(5), "SheetOfIce at a location"), A(1024, "Helper", CIRC(5), "SheetOfIce helper circle"), A(1026, "Boss", RECT(48, 20), "Cauterize"),
                  A(1027, "Boss", CIRC(5), "Touchdown around the arena centre, no cast, after Cauterize while the boss is untargetable")],
       sequence=[("Cauterize", "followed by Touchdown at the arena centre (bossmod_original Touchdown component; timing OPEN)")]),
 ],
 58: [
  dict(role="final", nameId=1644, bossmodBase=0xEF, files={"R": REBORN + "Trial/T03GarudaN/T03GarudaN.cs", "O": ORIG + "Trial/T03GarudaN/T03GarudaN.cs"},
       arenaCenter=(0, 0), arenaNote="bossmod_original ArenaBoundsCircle(21) at (0,0)",
       adds=[dict(nameId=1647, base=0xEE, note="RazorPlume phase 1; Featherlance suicide if not killed in about 25 s"), dict(nameId=1647, base=0x2B0, note="RazorPlume phase 2"),
             dict(nameId=1649, base=0xED, note="Monolith x4 (BNpcName 石塔), line-of-sight blockers for Mistral Song; Friction/Wicked Wheel damage them")],
       abilities=[A(870, "Boss", NOSHAPE, "auto-attack"), A(656, "Boss", CIRC(5), "Friction, no cast, random target"), A(657, "Boss", CONE(11.7, 60), "Downburst cleave, no cast"),
                  A(658, "Boss", CIRC(8.7), "Wicked Wheel, no cast"), A(659, "Boss", CONE(11.7, 45), "Slipstream, 2.5 s, interruptible"),
                  A(667, "Boss", CIRC(31.7), "Mistral Song phase 1, 4.0 s, line-of-sight raidwide"), A(662, "Boss", CIRC(50), "Aerial Blast, 4.0 s, ends phase 1"),
                  A(664, "EyeOfTheStormHelper", {"kind": "donut", "inner": 12, "outer": 25}, "Eye of the Storm, repeats about every 6 s after Aerial Blast"),
                  A(660, "Boss", CONE(31.7, 60), "Mistral Song phase 2 cone"), A(661, "Boss", CIRC(24.7), "Mistral Shriek"), A(665, "RazorPlume", CIRC(8), "Featherlance")],
       sequence=[]),
 ],
}
# Dzemael: pre-7.4 version is what the TC 7.3 client holds; the only machine-readable modules are post-rework (ids blank in the TC sheet).
DZEMAEL = [
 dict(role="mid", nameId=1397, order=1, web=[("Blustering Blink", "frontal line AoE"), ("Eyes on Me", "room-wide AoE; before 7.4 the boss detonated it while patrolling for a fixed 1,001 damage")]),
 dict(role="mid", nameId=1415, order=2, web=[("Straight Punch", "instant melee"), ("Double Smash", "frontal cone"), ("Elbow Drop", "stronger frontal cone below half HP"),
                                            ("Deepvoid Slave adds: Firewater", "pre-7.4 a single AoE targeted on a player"), ("Deepvoid Slave adds: Boulderdash", "pre-7.4 instant cast on one random player")]),
 dict(role="final", nameId=1396, order=3, web=[("Grim Fate", "instant frontal heavy hit on one player"), ("Grim Cleaver", "instant ranged hit on a random player"), ("Grim Halo", "circle AoE; instant cast before 7.4"),
                                              ("Desolation", "frontal column AoE, can kill outright"), ("Hellssend", "about 30% HP after the third crystal dies; permanent damage-up and Desolation used at will")]),
]
GARUDA_WEB = [
 ("phase 1", "about 75% HP", "Garuda vanishes briefly, then Mistral Song (LOS, hide behind a monolith); Razor Plumes spawn afterwards and try to destroy monoliths"),
 ("phase 1", "about 50% HP", "Garuda reappears on the opposite side, Mistral Song again, Razor Plumes spawn at the room sides"),
 ("phase 1 end", "shortly after", "Aerial Blast from the centre; damage depends on how many monoliths remain"),
 ("phase 2", "after Aerial Blast", "Eye of the Storm confines the fight to the centre for the rest of the fight; Mistral Shriek when she teleports to a side; Mistral Song when she teleports to the centre; Downburst/Friction/Wicked Wheel/Slipstream continue"),
 ("phase 2", "about 25% HP", "Razor Plumes spawn (ranged attacks on random players); kill at once"),
]
WEB_URLS = {"dzemael": "https://ffxiv.consolegameswiki.com/wiki/Dzemael_Darkhold", "garuda": "https://ffxiv.consolegameswiki.com/wiki/The_Howling_Eye"}
DUTIES = {9: 1267, 11: 1042, 12: 1303, 13: 171, 58: 1047}
IC_ROW = {9: 9, 11: 11, 12: 12, 13: 13, 58: 20003}


def zread(zf, path):
    return zf.read(path).decode("utf-8-sig")


def line_of(text, aid):
    for n, ln in enumerate(text.splitlines(), 1):
        if re.search(r"=\s*%d\b" % aid, ln) and "//" in ln or re.search(r"=\s*%d\b" % aid, ln):
            return n, ln.strip()
    return None, None


def cast_claims(comment):
    return [float(x) for x in re.findall(r"(?<![\d,.])(\d+(?:\.\d+)?)s cast", comment or "")]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    zf = zipfile.ZipFile(ZIP)
    act = read_sheet(TABLES, "Action", SCHEMAS)
    names = read_sheet(TABLES, "BNpcName", source_columns={0})
    bases = read_sheet(TABLES, "BNpcBase")
    ic = read_sheet(TABLES, "InstanceContent")
    txt = read_sheet(TABLES, "InstanceContentTextData")
    catalogue = {d["id"]: d for d in json.loads(Path(ROOT / "data/original-client/catalogue/duties.json").read_text(encoding='utf8'))["duties"]}
    loot = json.loads(Path(ROOT / "data/original-client/items/loot.json").read_text(encoding='utf8'))
    hp3 = json.loads(Path(ROOT / "data/original-client/monster-hp-v3.json").read_text(encoding='utf8'))
    hp_by_level = {r["level"]: r["maxHp"] for r in hp3["maxHpByLevel"]}
    for cfc, terr in DUTIES.items():
        enc = json.loads(Path(ROOT / f"data/original-client/spawns/encounters/{terr}.json").read_text(encoding='utf8'))
        duty = catalogue[cfc]
        pts, ambient_by_name = {}, {}
        for g in enc["ambient"]:
            nid = g["bnpcName"]["id"]["value"]
            ambient_by_name.setdefault(nid, []).append(g)
            for p in g["points"]:
                pts[p["instanceId"]] = dict(instanceId=p["instanceId"], nameId=nid, tcName=g["bnpcName"]["tcName"]["value"], base=g["bnpcBase"]["value"],
                                            position=p["position"], level=p.get("level"), layer=p.get("layer"))
        obs = {}
        for g in enc["candidateClusters"]:
            nid = g["bnpcName"]["id"]["value"]
            for c in g["clusters"]:
                obs[c["clusterId"]] = dict(clusterId=c["clusterId"], nameId=nid, tcName=g["bnpcName"]["tcName"]["value"], base=g["bnpcBase"]["value"], centroid=c["centroid"], members=c["members"])
        boss_names = {b["nameId"] for b in (BOSSES.get(cfc) or DZEMAEL)}
        packs = []
        for pk in enc["x_arr"]["packs"]:
            fam = "legacy_layout_candidate" if ":legacy:" in pk["packId"] else "observation_cluster"
            mem = [pts[m] for m in pk["members"] if m in pts] if fam.startswith("legacy") else [obs[m] for m in pk["members"] if m in obs]
            if not mem:
                continue
            packs.append(dict(packId=pk["packId"], tier=fam, centroid=pk["centroid"], radiusM=pk["radiusM"], members=mem,
                              containsBoss=any(m["nameId"] in boss_names for m in mem), label="INFERRED (single linkage 12 m over " + fam + ")"))
        level_range = enc["x_arr"]["contentFinderCondition"]["levelRange"]
        d_ic = ic.rows[IC_ROW[cfc]]
        txt_ids = (d_ic.get("Column39"), d_ic.get("Column40"))
        if cfc == 58:
            txt_ids = (d_ic.get("Column39"), d_ic.get("Column40"))
        todo_text = [dict(textId=t, text=txt.rows[t].get("Column0") if t in txt.rows else None, label="MEASURED (InstanceContent Column39/40 -> InstanceContentTextData)") for t in txt_ids if t]
        bosses_out = []
        if cfc != 13:
            boss_defs = BOSSES[cfc]
            for order, b in enumerate(boss_defs, 1):
                src_text = {k: zread(zf, v) for k, v in b["files"].items()}
                abil = []
                for a in b["abilities"]:
                    row = act.rows.get(a["aid"])
                    if not row or not row["Name"]:
                        abil.append(dict(actionId=a["aid"], tcName=None, label="OPEN: no named TC Action row"))
                        continue
                    fk = a["src"] if a["src"] in src_text else next(iter(src_text))
                    ln, comment = line_of(src_text[fk], a["aid"])
                    claims = cast_claims(comment)
                    sheet_cast = row["Cast100ms"] / 10.0
                    abil.append(dict(
                        actionId=a["aid"], tcName=row["Name"], caster=a["caster"],
                        sheet=dict(castSec=sheet_cast, recastSec=row["Recast100ms"] / 10.0, range=row["Range"], castType=row["CastType"], effectRange=row["EffectRange"],
                                   xAxisModifier=row["XAxisModifier"], omen=row["Omen"], actionCategory=row["ActionCategory"], label="MEASURED (TC Action sheet row %d; field meanings INFERRED)" % a["aid"]),
                        bossmodShape=dict(shape=a["shape"], note=a["note"], label="INFERRED (community BossMod, Global, not TW-verified)"),
                        evidence=dict(file=b["files"][fk], line=ln, text=comment, repoCommitOrig=COMMIT_ORIG if fk == "O" else "bossmodreborn snapshot (pinned in encounter_sources_pinned_manifest.json)"),
                        castDisagreement=([c for c in claims if abs(c - sheet_cast) > 0.051] or None),
                        castDisagreementNote="sheet value is MEASURED and wins; the bossmod comment is INFERRED" if [c for c in claims if abs(c - sheet_cast) > 0.051] else None,
                        label="MEASURED name/cast/range, INFERRED caster+shape"))
                base = b["bossmodBase"]
                brow = bases.rows.get(base)
                nid = b["nameId"]
                legacy_pts = [p for p in pts.values() if p["nameId"] == nid]
                observed = [c for c in obs.values() if c["nameId"] == nid]
                base_agree = [c["base"] for c in observed if c["base"] == base] + [p["base"] for p in legacy_pts if p["base"] == base]
                center_agree = None
                if b["arenaCenter"] and legacy_pts:
                    cx, cz = b["arenaCenter"]
                    near = min(((p["position"][0] - cx) ** 2 + (p["position"][2] - cz) ** 2) ** 0.5 for p in legacy_pts)
                    center_agree = dict(minDistanceM=round(near, 1), withinArenaRadius=near <= 25, label="MEASURED distance between a legacy placement and the bossmod arena centre (bossmod coordinates INFERRED)")
                level = level_range[0] + {"mid": 0}.get(b["role"], 0)
                lvl = (legacy_pts[0]["level"] if legacy_pts and legacy_pts[0]["level"] else level_range[0])
                mult = 9 if b["role"] == "final" else 5
                adds = []
                for ad in b["adds"]:
                    adds.append(dict(ad, tcName=names.rows[ad["nameId"]]["Column0"] if ad["nameId"] else None, baseInSheet=ad["base"] in bases.rows,
                                     label="INFERRED (bossmod OID == BNpcBase for ARR modules; identity not verified for TW)"))
                entries = [dict(action=x["actionId"], tcName=x["tcName"], caster=x["caster"], castSec=x["sheet"]["castSec"], recastSec=x["sheet"]["recastSec"],
                                intervalSecInput=x["sheet"]["recastSec"] or None, shape=x["bossmodShape"]["shape"], label="改編 fallback: cooldown order, interval = recast if the sheet has one else 15 s (implementation_choice)")
                           for x in abil if x["tcName"] and x["caster"] in ("Boss", "GiantTunnelWorm", "Chimera", "MyrmidonPrincess") and x["actionId"] not in (870, 871, 872)]
                tl = [dict(order=i, entry=f"{n}: {t}", label="INFERRED (bossmod component sequence; no timer source)") for i, (n, t) in enumerate(b["sequence"], 1)]
                tl.append(dict(order=len(tl) + 1, entry="all other timing: OPEN (no timeline, phase or HP-threshold source; cactbot has 0 timeline rows for this zone, every BossMod state machine is TrivialPhase)", label="OPEN"))
                bosses_out.append(dict(
                    order=order, role=b["role"], bnpcNameId=nid, tcName=names.rows[nid]["Column0"], tcNameLabel="MEASURED (BNpcName Column0)",
                    bossBase=dict(value=base, inSheet=brow is not None, rank=brow and brow["Column10"], modelChara=brow and brow["Column3"], battalion=brow and brow["Column8"],
                                  observedAgreement=sorted(set(base_agree)), label="INFERRED (bossmod OID == BNpcBase); agreement with dataset bases is MEASURED"),
                    placement=dict(legacy=[dict(instanceId=p["instanceId"], base=p["base"], position=p["position"], level=p["level"]) for p in legacy_pts],
                                   observed=[dict(clusterId=c["clusterId"], base=c["base"], centroid=c["centroid"], members=c["members"]) for c in observed],
                                   arenaCenterCheck=center_agree, loaderNote="the server loader reads ambient (legacy bases) only; observed bases are the 7.3-era family and are not spawned by it",
                                   label="legacy_layout_candidate / observation_cluster, not verified for 7.3"),
                    level=dict(value=lvl, label="legacy placement level" if legacy_pts and legacy_pts[0]["level"] else "INFERRED (duty level range start)"),
                    hp=dict(value=None, label="OPEN: no HP observation for this boss in the pack (stats_monster_hp_* has no row for it); Kawari planmap exists for s1d1_re only",
                            fallback=dict(maxHp=hp_by_level.get(lvl, hp_by_level.get(level_range[0])) * mult, basis=f"monster-hp-v3 maxHpByLevel[{lvl}] x {mult} ('observed-x{mult}' rank label)",
                                          label="改編 fallback, implementation_choice")),
                    abilities=abil, addsAndHelpers=adds,
                    phases=[dict(name="single phase", trigger="engage", label="INFERRED (every BossMod state machine of this boss is TrivialPhase)")],
                    timeline=tl,
                    adaptedScript=dict(label="改編 (adapted)", status="proposal only, not a recreation of the original script",
                                       inputs=["TC Action rows (MEASURED)", "BossMod component names/shapes (INFERRED, community)", "no source for order, timers, phases, enrage (implementation_choice)"],
                                       autoAttack=dict(action=870 if cfc != 9 or nid == 1567 else 872, intervalSec=3.0, label="implementation_choice (weapon delay not in any source)"),
                                       entries=entries,
                                       rules=["entries fire in listed order when off cooldown", "adds listed in addsAndHelpers spawn on engage at the boss position unless a sequence line says otherwise (implementation_choice)"]),
                    winCondition=dict(boss="bossDeath" if b["role"] == "final" else "bossDeathOpensNext", clearsDuty=b["role"] == "final", registered=False, label="OPEN: death-to-clear trigger is not proven in the client; see lanes duty-1..3 / blk-duty-bosses"),
                ))
        elif cfc == 13:
            for d in DZEMAEL:
                nid = d["nameId"]
                legacy_pts = [p for p in pts.values() if p["nameId"] == nid]
                lvl = level_range[0]
                mult = 9 if d["role"] == "final" else 5
                bosses_out.append(dict(
                    order=d["order"], role=d["role"], bnpcNameId=nid, tcName=names.rows[nid]["Column0"], tcNameLabel="MEASURED (BNpcName Column0)",
                    bossBase=dict(value=None, label="OPEN: the module ids (BossMod OID 0x4A8A-E) are the 7.4 rework; the TC 7.3 client holds the older version whose base is not in any local source"),
                    placement=dict(legacy=[dict(instanceId=p["instanceId"], base=p["base"], position=p["position"], level=p["level"]) for p in legacy_pts], observed=[],
                                   label="legacy_layout_candidate" if legacy_pts else "OPEN: no placement for this BNpcName in the encounter dataset"),
                    level=dict(value=lvl, label="INFERRED (duty level range start)"),
                    hp=dict(value=None, label="OPEN", fallback=dict(maxHp=hp_by_level[lvl] * mult, basis=f"monster-hp-v3 maxHpByLevel[{lvl}] x {mult}", label="改編 fallback, implementation_choice")),
                    abilities=[dict(actionId=None, tcName=None, englishName=n, description=t, source=WEB_URLS["dzemael"], label="web-sourced, to verify (no TC Action row identified; action id and TC name OPEN)") for n, t in d["web"]],
                    addsAndHelpers=[], phases=[dict(name="OPEN", label="OPEN")],
                    timeline=[dict(order=1, entry="no timeline source; web page lists no cast times", label="OPEN")],
                    adaptedScript=dict(label="改編 (adapted)", status="auto-attack only until action ids are resolved", entries=[], autoAttack=dict(action=870, intervalSec=3.0, label="implementation_choice"),
                                       rules=["listed abilities cannot fire: they have no Action row in the local sheet (ids OPEN)"]),
                    winCondition=dict(boss="bossDeath" if d["role"] == "final" else "bossDeathOpensNext", clearsDuty=d["role"] == "final", registered=False, label="OPEN"),
                ))
        if cfc == 58:
            bosses_out[0]["phases"] = [dict(name=p, trigger=t, description=x, source=WEB_URLS["garuda"], label="web-sourced, to verify") for p, t, x in GARUDA_WEB]
            bosses_out[0]["timeline"] = [dict(order=i, entry=f"{p} / {t}: {x}", label="web-sourced, to verify") for i, (p, t, x) in enumerate(GARUDA_WEB, 1)] + [dict(order=len(GARUDA_WEB) + 1, entry="exact HP thresholds, intervals and enrage: OPEN", label="OPEN")]
            bosses_out[0]["note"] = "Phase order is web-sourced; every action id/cast below is MEASURED from the TC sheet. The server HP-threshold mapping is an implementation_choice."
        ds = loot["dungeonSources"]
        loot_rows = {k: [r for r in ds[k] if r.get("cfc") == cfc] for k in ("chestCandidates", "bossChest", "bossDrop", "dungeonDrop")}
        doc = dict(
            schema="e28-arr-d3-encounter/1", tool="enc-arr-d3/2026-12-12.1", registered=False, enabled=False,
            status="candidate data; engineering only; nothing read by any loader; not verified in the client; 改編 fallback wherever a timeline is OPEN",
            duty=dict(cfc=cfc, tcName=duty["name"], placeName=duty["placeName"], territoryType=terr, dutyClass=duty["dutyClass"], levelRequired=duty["classJobLevelRequired"], levelSync=duty["levelSync"],
                      totalPlayers=duty["members"]["totalPlayers"], timeLimitMin=duty["timeLimitMin"], levelRange=level_range, label="MEASURED (catalogue/duties.json from the TC sheet)"),
            encounterDataset=dict(path=f"data/original-client/spawns/encounters/{terr}.json", note="trash placements are copied from it; legacy bases (loader) and observed bases (7.3-era) are both kept"),
            objectives=todo_text,
            trash=dict(packs=packs, abilities=[], fallback=dict(autoAttack=870, label="OPEN: no per-monster ability source for these names (monster-skills.json has none of them); 改編 fallback = auto-attack only"),
                       counts=dict(packs=len(packs), legacyPacks=sum(1 for p in packs if p["tier"].startswith("legacy")), observedPacks=sum(1 for p in packs if p["tier"].startswith("obs"))), label="INFERRED packs over legacy/observed placements"),
            bosses=bosses_out,
            winCondition=dict(rule="clear when the final boss is dead", final=[b["bnpcNameId"] for b in bosses_out if b["role"] == "final"], label="OPEN (trigger unproven; no clear state is wired)"),
            rewards=dict(exp=dict(finalBossExp=d_ic.get("Column2"), bossExp0=d_ic.get("Column4"), bossExp1=d_ic.get("Column5"), clearExp=d_ic.get("Column9"), clearGil=d_ic.get("Column10"), label="MEASURED values, column meaning INFERRED (same mapping as duties/cfc-11.json)"),
                         lootRows=loot_rows, lootCounts={k: len(v) for k, v in loot_rows.items()},
                         lootNote="Global community rows (Gubal/Lodestone via LuminaSupplemental), not TC-verified; probabilities are community percentages; coffer positions: see duties/cfc-%d.json when present" % cfc,
                         label="web/community data, to verify"),
            web=dict(urls=[WEB_URLS["garuda"]] if cfc == 58 else ([WEB_URLS["dzemael"]] if cfc == 13 else []), note="page text is data; only names and described effects were used"),
            open=["boss clear trigger and chest/exit flow (see duty lanes)", "all timers and phases not marked web-sourced", "7.3 positions: ambient is the legacy export"] + (["13: pre-7.4 action ids, bases and Taulurd/Batraal placements"] if cfc == 13 else []),
        )
        path = OUT / f"cfc-{cfc}.json"
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print("wrote", path, len(bosses_out), "bosses", len(packs), "packs")


if __name__ == "__main__":
    main()
