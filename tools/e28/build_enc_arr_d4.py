"""Lane enc-arr-d4 builder: per-encounter data for CFC 15, 16, 830 and the 2.x duties 27, 32, 59, 60, 61, 77 (all default-off, engineering data only).

Writes data/original-client/encounters/e28-arr-d4/{cfc}.json and index.json under --out (default: the repo root).
Reads, read-only:
  TC sheets   E27_EXD (Action, BNpcName, BNpcBase via tools/story/_msq_schema.py)
  pack tables work/world-evidence-pack/.../encounter_source_snapshots.zip (BossMod and cactbot source text) and tables/cactbot_timeline_entries
  repo data   data/original-client/duties/cfc-N.json, result-contracts/N.json, items/loot.json, monster-hp-v3.json
Nothing here ran in the client. Every ability row takes its name, cast and range from the TC Action sheet; the BossMod comment is kept as
community evidence next to it. Timelines exist only where a community timeline file exists (cactbot, CFC 60 only; 56/57/58 belong to the lanes enc-arr-d1/d2/d3); everything else is OPEN
and carries a 改編 fallback (auto-attack plus the listed abilities on cooldown).
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import zipfile
from importlib import import_module
import os
from pathlib import Path

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")

TOOL = "e28-arr-d4/2026-12-12.1"
EXD = Path(os.environ.get("E27_EXD") or (Path(__file__).resolve().parents[2].parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd"))
PACK = "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence"
ZIP = PACK + "/sources/encounters/encounter_source_snapshots.zip"
BM_COMMIT = "6e74941cb3ad427f04422e98bb1eb348433d8098"
BM_PREFIX = "bossmod_original/"
CB_PREFIX = "cactbot/"
HELPER_MODELCHARA = 480

E_MEAS = "MEASURED"                     # read from a local sheet or file
E_INF = "INFERRED"                      # community source (Global), not verified in the TC client
E_WEB = "web-sourced, to verify"
E_OPEN = "OPEN"
E_FALL = "改編 fallback"

BM = "RealmReborn/"
# order = boss order (blk-duty-bosses boss-N.json sequence); credit bases = the 7.3 observed body of each boss (blk-duty-bosses / duty-1/2/3)
CONFIG = {
    15: dict(bosses=[
        dict(role="mid", nameId=557, cs=[BM + "Dungeon/D14CastrumMeridianum/D141BlackEft.cs"], credit=[14538]),
        dict(role="mid", nameId=2116, cs=[BM + "Dungeon/D14CastrumMeridianum/D142MagitekVanguardF1.cs"], credit=[14541]),
        dict(role="final", nameId=2118, cs=[BM + "Dungeon/D14CastrumMeridianum/D143Livia.cs"], credit=[14542])]),
    16: dict(bosses=[
        dict(role="mid", nameId=2134, cs=[BM + "Dungeon/D15Praetorium/D151Colossus.cs"], credit=[14450]),
        dict(role="mid", nameId=2135, cs=[BM + "Dungeon/D15Praetorium/D152Nero.cs"], credit=[14451]),
        dict(role="final", nameId=2136, cs=[BM + "Dungeon/D15Praetorium/D153Gaius.cs"], credit=[14453])]),
    # 2.x duties with bosses: [] in duties/cfc-N.json; BossMod (original, pinned commit) modules exist; credit bases = blk-duty-bosses / duty-2 / duty-3
    27: dict(bosses=[
        dict(role="mid", nameId=3038, cs=[BM + "Dungeon/D26Snowcloak/D261Wandil.cs"], credit=[3335]),
        dict(role="mid", nameId=3040, cs=[BM + "Dungeon/D26Snowcloak/D262Yeti.cs"], credit=[14711]),
        dict(role="final", nameId=3044, cs=[BM + "Dungeon/D26Snowcloak/D263Fenrir.cs"], credit=[14713])]),
    32: dict(bosses=[
        dict(role="mid", nameId=3369, cs=[BM + "Dungeon/D29TheKeeperoftheLake/D291Einhander.cs"], credit=[14631]),
        dict(role="mid", nameId=3373, cs=[BM + "Dungeon/D29TheKeeperoftheLake/D292MagitekGunship.cs"], credit=[3688]),
        dict(role="final", nameId=3374, cs=[BM + "Dungeon/D29TheKeeperoftheLake/D293Midgardsormr.cs"], credit=[14634])]),
    59: dict(bosses=[dict(role="final", nameId=1185, cs=[BM + "Trial/T11IfritH/T11IfritH.cs"], credit=[209])]),
    60: dict(bosses=[dict(role="final", nameId=1801, cs=[BM + "Trial/T13TitanH/T13TitanH.cs"], credit=[247], cactbot="ui/raidboss/data/02-arr/trial/titan-hm.txt",
                          hpLog=dict(territory=293, maxHp=349333, line=106029))]),
    61: dict(bosses=[dict(role="final", nameId=1644, cs=[BM + "Trial/T12GarudaH/T12GarudaH.cs"], credit=[242])]),
    77: dict(bosses=[dict(role="final", nameId=2832, cs=[BM + "Trial/T16RamuhH/T16RamuhH.cs"], credit=[2987])]),
    830: dict(bosses=[dict(role="final", nameId=2137, cs=[BM + "Trial/T04PortaDecumana/T04PortaDecumana1.cs", BM + "Trial/T04PortaDecumana/T04PortaDecumana2.cs"],
                           credit=[14592], phaseBodies={"T04PortaDecumana1": 14587, "T04PortaDecumana2": 14592})]),
}

# Phase / add facts that a local file cannot give. Each is a hand-entered record with its source; symbols are resolved against the BossMod
# enum of the same boss by the builder (a missing symbol aborts the build).
WEB_CMGW = "https://ffxiv.consolegameswiki.com/wiki/"
PHASES_WEB = {
    2118: [dict(id="p1", hpFromPercent=100, hpToPercent=18, label="rotation", symbols=["AglaeaClimb", "ArtificialPlasma", "Roundhouse", "InfiniteReach", "ThermobaricStrike", "StunningSweep", "AngrySalamander"]),
           dict(id="p2", hpTriggerPercent=18, label="leaps to the centre, Artificial Boost, then a stronger Artificial Plasma (four unavoidable hits on the page), repeated until death",
                symbols=["ArtificialBoost", "ArtificialPlasmaBoostFirst", "ArtificialPlasmaBoostRest"])],
    2136: [dict(id="p1", hpFromPercent=100, hpToPercent=5, label="rotation",
                symbols=["Phantasmata", "TerminusEstTriple", "TerminusEstQuintuple", "HandOfTheEmpireAOE", "FestinaLente", "Innocence", "HorridaBella", "DuctusAOE"]),
           dict(id="p2", hpTriggerPercent=5, label="four Phantom Gaius adds, Veni Vidi Vici charge (instant wipe if the adds are not dead; 90 s in the BossMod comment), then a stronger Horrida Bella until death",
                symbols=["AddPhaseStart", "Heirsbane", "VeniVidiVici", "VeniVidiViciEnrage"])],
}
WEB_SOURCES = {
    2118: [dict(url=WEB_CMGW + "Castrum_Meridianum", says="Livia: phase 2 at 18% HP (leaps to centre, Artificial Boost, stronger Artificial Plasma with four hits). Black Eft: Request Assistance summons soldiers. No thresholds listed for the Vanguard.")],
    2136: [dict(url=WEB_CMGW + "The_Praetorium", says="Gaius: at 5% HP four Phantom Gaius adds and a Veni Vidi Vici charge (instant wipe if the adds live); stronger Horrida Bella afterwards. Colossus and Nero: no phases, thresholds, adds or enrage listed (the Death Claw is a cast-summoned add).")],
}
WEB_NEGATIVE = [
    dict(url="https://www.garlandtools.org/db/doc/mob/en/2/2460000001801.json", says="Titan mob record: name, id, zoneid, quest, lvl ('??'); no hp field."),
    dict(url="https://ffxiv.gamerescape.com/wiki/Castrum_Meridianum", says="HTTP 403 to an automated fetch (needs a browser); not read."),
    dict(url="https://ffxiv.gamerescape.com/wiki/The_Praetorium", says="HTTP 403 to an automated fetch; not read."),
    dict(url="https://ffxiv.consolegameswiki.com/wiki/The_Final_Steps_of_Faith", says="Page is the Heavensward Nidhogg trial, not the Ultima Weapon; nothing usable for CFC 830."),
]
# BossMod comments about adds (source: the module file itself). Spawn trigger and HP gate are OPEN unless a phase record above names them.
ADD_NOTES = {
    557: "BossMod D141BlackEft.cs: initial = 2x signifier + 2x laquearius; first wave = 3x signifier + 3x laquearius; second wave = 2x colossus; third wave = 2x colossus + 2x signifier + 2x laquearius (RequestAssistance, 4.0 s cast).",
    2135: "BossMod D152Nero.cs: Activate (3.0 s cast) spawns a Magitek Death Claw (OID spawn during fight); the claw is killed first (module target priority claw 2, boss 1).",
    2136: "BossMod D153Gaius.cs: PhantomGaiusSide x5 untargetable (shown by Phantasmata), PhantomGaiusAdd x4 become targetable on low HP, TerminusEst spawned by TerminusEstSummon.",
    2137: "BossMod T04PortaDecumana1/2.cs: phase 1 body and phase 2 body are different actors with the same BNpcName 2137.",
}


# explicit parent -> child links where the BossMod symbols do not share a stem (validated: a child that is not in the module enum is ignored)
FALLBACK_LINKS = {
    "PrototypeLaserAlpha": ["IronKissAlpha1", "IronKissAlpha2"], "PrototypeLaserBeta": ["IronKissBeta"],
    "ThermobaricStrike": ["ThermobaricCharge"], "Activate": ["TheHand"],
    "Phantasmata": ["PhantasmataShow", "TerminusEstSummon", "TerminusEstTriple", "TerminusEstQuintuple", "TerminusEstVisual"],
    "MagitekRayForward": ["MagitekRayAOEForward"], "MagitekRayRight": ["MagitekRayAOERight"], "MagitekRayLeft": ["MagitekRayAOELeft"],
    "AntipathyBoss": ["AntipathyCast1", "AntipathyCast2", "AntipathyCast3"], "AkhMornCast": ["AkhMornFollowup"],
    "CarpetBombCast": ["CarpetBombLinger"], "ThunderstormVisual": ["ThunderstormGround", "ThunderstormPlayer"],
}


# ------------------------------------------------------------------ helpers
def jload(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def zread(z: zipfile.ZipFile, name: str) -> str:
    return z.read(name).decode("utf-8-sig")


def enum_rows(src: str, name: str):
    """(symbol, value, comment, line) for every live (not commented out) member of `public enum <name>`."""
    m = re.search(r"public enum %s\s*:\s*\w+\s*\{(.*?)\n\}" % name, src, re.S)
    if not m:
        return []
    base_line = src[:m.start(1)].count("\n")
    out = []
    for i, line in enumerate(m.group(1).split("\n")):
        mm = re.match(r"\s*(\w+)\s*=\s*(0x[0-9A-Fa-f]+|\d+)\s*,?\s*(?://\s*(.*))?$", line)
        if mm:
            out.append((mm.group(1), int(mm.group(2), 0), (mm.group(3) or "").strip(), base_line + i + 1))
    return out


CAST = re.compile(r"^(?P<caster>[\w/]+)->(?P<target>[\w/ ]+?),\s*(?:(?P<nocast>no cast)|(?P<cast>\d+(?:\.\d+)?)(?:\+\d+(?:\.\d+)?)?s cast)(?P<rest>.*)$")


def comment_facts(comment: str) -> dict:
    f = dict(caster=None, targetKind=None, castSecBossMod=None, noCast=None, flags=[], shape=None, raw=comment)
    m = CAST.match(comment)
    if not m:
        f["flags"].append("comment-not-parsed")
        return f
    f["caster"] = m.group("caster")
    f["targetKind"] = m.group("target").strip()
    f["noCast"] = bool(m.group("nocast"))
    f["castSecBossMod"] = float(m.group("cast")) if m.group("cast") else 0.0
    rest = m.group("rest")
    for key in ("raidwide", "tankbuster", "visual", "knockback", "stack", "spread", "summon", "enrage", "suicide", "buff", "teleport", "interruptible", "wipe", "oneshot"):
        if key in rest.lower():
            f["flags"].append(key)
    sh = None
    r = re.search(r"range (\d+(?:\.\d+)?)(?:\+R)?(?:-(\d+(?:\.\d+)?))?\s*(?:(\d+)-degree )?(circle|donut|cone|cross)", rest)
    w = re.search(r"range (\d+(?:\.\d+)?)(?:\+R)? width (\d+(?:\.\d+)?) rect", rest)
    r2 = re.search(r"range (\d+(?:\.\d+)?)\+?R? (\d+)-degree cone", rest)
    if w:
        sh = dict(kind="rect", length=float(w.group(1)), width=float(w.group(2)))
    elif r2:
        sh = dict(kind="cone", radius=float(r2.group(1)), angleDeg=float(r2.group(2)))
    elif r:
        sh = dict(kind=r.group(4), radius=float(r.group(1)))
        if r.group(2):
            sh["outerRadius"] = float(r.group(2))
        if r.group(3):
            sh["angleDeg"] = float(r.group(3))
    if sh:
        sh["source"] = "BossMod AID comment (community, Global)"
    f["shape"] = sh
    return f


def ability_use(sym: str, aid: int, facts: dict) -> str:
    if aid in (870, 872) or sym.startswith("AutoAttack") or "auto-attack" in facts["raw"].lower():
        return "auto-attack"
    fl = facts["flags"]
    if facts["noCast"]:
        return "no-cast"
    if "visual" in fl and "knockback" not in fl:
        return "visual-parent"
    return "cast"


def parse_cactbot(text: str):
    entries, phase = [], None
    for ln, raw in enumerate(text.split("\n"), 1):
        s = raw.strip()
        if not s or s.startswith("hideall"):
            continue
        if s.startswith("#"):
            if re.match(r"#+\s*Phase", s) or re.match(r"#\s*\d+%", s):
                phase = s.lstrip("# ").strip()
            continue
        m = re.match(r'^(\d+(?:\.\d+)?)\s+"([^"]*)"(.*)$', s)
        if not m:
            continue
        rest = m.group(3).strip()
        w = re.match(r"(\w+)", rest)
        kind = w.group(1) if w else "marker"
        e = dict(t=float(m.group(1)), communityLabel=m.group(2), kind=kind if kind in ("Ability", "StartsUsing", "BattleTalk2", "InCombat") else "marker",
                 line=ln, phaseComment=phase)
        mi = re.search(r'\bid:\s*"([0-9A-Fa-f]+)"', rest)
        if mi:
            e["actionId"] = int(mi.group(1), 16)
        mt = re.search(r'instanceContentTextId:\s*"([0-9A-Fa-f]+)"', rest)
        if mt:
            e["instanceContentTextId"] = int(mt.group(1), 16)
        mj = re.search(r"\bjump\s+(\d+(?:\.\d+)?)", rest)
        if mj:
            e["jumpToT"] = float(mj.group(1))
        mw = re.search(r"\bwindow\s+(\d+(?:\.\d+)?),(\d+(?:\.\d+)?)", rest)
        if mw:
            e["syncWindow"] = [float(mw.group(1)), float(mw.group(2))]
        entries.append(e)
    return entries


def hp_seen(root: Path, territory: int, max_hp: int) -> bool:
    p = root / "work/world-evidence-pack/v5-runtime/live_logs/normalized/npc_hp_position_observations.jsonl.gz"
    with gzip.open(p, "rt", encoding="utf-8") as f:
        for line in f:
            if str(max_hp) in line:
                r = json.loads(line)
                if r.get("max_hp") == max_hp and r.get("territory_id") == territory:
                    return True
    return False


def observed_bases(status: str):
    m = re.search(r"observed bases \[([0-9, ]+)", status)
    return [int(x) for x in re.findall(r"\d+", m.group(1))] if m else []


# ------------------------------------------------------------------ main build
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    root = args.root.resolve()
    out = (args.out or root).resolve() / "data/original-client/encounters/e28-arr-d4"
    out.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(root / "tools" / "story"))
    sys.path.insert(0, str(root / "tools" / "job_audit"))
    S = import_module("_msq_schema")
    local_excel = import_module("local_excel")

    sd = root / "state/test-work/story-schemas"
    z = zipfile.ZipFile(root / ZIP)
    hpv3 = jload(root / "data/original-client/monster-hp-v3.json")
    loot = jload(root / "data/original-client/items/loot.json")["dungeonSources"]
    cb_rows = [json.loads(x) for x in gzip.open(root / PACK / "tables/cactbot_timeline_entries.jsonl.gz", "rt", encoding="utf-8")]
    names = local_excel.read_sheet(EXD, "BNpcName", source_columns={0})
    bases = local_excel.read_sheet(EXD, "BNpcBase")

    def bname(i):
        r = names.rows.get(i)
        return r["Column0"] if r and r.get("Column0") else None

    def base_row(b):
        r = bases.rows.get(b)
        return None if not r else dict(modelChara=r["Column3"], rank=r["Column10"])

    index = []
    for cfc, cfg in sorted(CONFIG.items()):
        duty_file = jload(root / ("data/original-client/duties/cfc-%d.json" % cfc))
        duty = duty_file["duty"] if "duty" in duty_file else duty_file
        contract_p = root / ("data/original-client/duties/result-contracts/%d.json" % cfc)
        contract = jload(contract_p) if contract_p.exists() else None
        boss_ids = {b["nameId"] for b in cfg["bosses"]}
        level_sync = duty["levelSync"]

        parsed, need = [], set()
        for b in cfg["bosses"]:
            aids, oids = [], []
            for path in b["cs"]:
                src = zread(z, BM_PREFIX + "BossMod.Modules/" + path)
                aids += [dict(r=r, file=path) for r in enum_rows(src, "AID")]
                oids += [dict(r=r, file=path) for r in enum_rows(src, "OID")]
            parsed.append((aids, oids))
            need |= {a["r"][1] for a in aids}
            if b.get("cactbot"):
                need |= {e["actionId"] for e in parse_cactbot(zread(z, CB_PREFIX + b["cactbot"])) if "actionId" in e}
        action = S.read(EXD, "Action", sd / "Action.yml", rows=need,
                        want={"Name", "Cast100ms", "Recast100ms", "EffectRange", "CastType", "Omen", "ActionCategory", "XAxisModifier"})

        def tc_action(aid):
            a = action.get(aid)
            if not a:
                return dict(actionId=aid, tcRow=False)
            return dict(actionId=aid, tcRow=True, tcName=a["Name"] or None, castSec=a["Cast100ms"] / 10, recastSec=a["Recast100ms"] / 10,
                        effectRange=a["EffectRange"], castType=a["CastType"], omen=a["Omen"], xAxisModifier=a["XAxisModifier"], actionCategory=a["ActionCategory"],
                        evidence=E_MEAS, source="tc_sheet:Action (pinned schema state/test-work/story-schemas/Action.yml; CastType/Omen meanings INFERRED)")

        # observed base -> BNpcName ids seen with it in this territory (for add names); helpers are excluded later
        base_to_name, legacy_to_name = {}, {}
        for g in duty_file["monsterGroups"]:
            legacy_to_name.setdefault(g["model"]["bnpcBase"], set()).add(g["placement"]["bnpcNameId"])
            for ob in observed_bases(g["placement"]["status"]):
                base_to_name.setdefault(ob, set()).add(g["placement"]["bnpcNameId"])
        for o in duty_file["observedOnlyNames"]:
            if o["tcName"]:
                base_to_name.setdefault(o["bnpcBase"], set()).add(o["bnpcNameId"])
        text_rows = {t["id"]: t["text"] for t in duty_file["text"]["instanceContentTextData"]}

        bosses = []
        for order, (b, (aids, oids)) in enumerate(zip(cfg["bosses"], parsed), 1):
            nid = b["nameId"]
            in_scope = True
            oid_map = {a["r"][0]: a["r"][1] for a in oids}
            abil = []
            boss_oid = oid_map.get("Boss")
            helper_oids = {v for k, v in oid_map.items() if "Helper" in k} | {0x233C}

            def resolve(tok):
                if tok in oid_map:
                    return oid_map[tok]
                return int(tok, 16) if re.fullmatch(r"[0-9A-Fa-f]{2,}", tok) else None
            for a in aids:
                sym, aid, cmt, line = a["r"]
                facts = comment_facts(cmt)
                tc = tc_action(aid)
                toks = [t for t in (facts["caster"] or "").split("/") if t]
                oids_c = [resolve(t) for t in toks]
                is_boss = ("Boss" in toks) or (boss_oid is not None and boss_oid in oids_c)
                is_helper = bool(toks) and all(("Helper" in t) or (o in helper_oids) for t, o in zip(toks, oids_c))
                abil.append(dict(actionId=aid, bossModSymbol=sym, module=Path(a["file"]).stem, tc=tc, caster=facts["caster"], casterOids=oids_c,
                                 casterIsBoss=is_boss and not is_helper, casterIsHelper=is_helper, targetKind=facts["targetKind"],
                                 use=ability_use(sym, aid, facts), flags=facts["flags"], shape=facts["shape"],
                                 castSecBossMod=facts["castSecBossMod"], castMatchesTc=(tc.get("castSec") == facts["castSecBossMod"]) if tc["tcRow"] else None,
                                 bossModComment=cmt, evidence=E_INF, evidenceNote="community BossMod comment (Global client); name/cast/range come from the TC Action row",
                                 sourceUrl="https://github.com/awgil/ffxiv_bossmod/blob/%s/BossMod.Modules/%s#L%d" % (BM_COMMIT, a["file"], line)))
            actors = []
            for a in oids:
                sym, val, cmt, line = a["r"]
                if sym == "Boss":
                    continue
                helper = "Helper" in sym
                nm = [] if helper else sorted(base_to_name.get(val, []))
                lg = [] if (helper or nm) else sorted(legacy_to_name.get(val, []))
                actors.append(dict(symbol=sym, module=Path(a["file"]).stem, bnpcBase=val, comment=cmt, helper=helper, bnpcNameIds=[dict(id=i, tcName=bname(i)) for i in nm or lg],
                                   nameEvidence=(E_MEAS + " (observed base in this territory -> TC BNpcName)") if nm else
                                   (E_INF + " (legacy layout base of a same-territory placement -> TC BNpcName; base identity not verified for 7.3)") if lg else
                                   ("helper: ModelChara 480 actors carry the boss name but are never credited" if helper else E_OPEN)))
            timeline, tl_status = [], dict(level=E_OPEN, note="TrivialPhase in BossMod: no order, no timers; no TC source")
            if b.get("cactbot"):
                rows = [r for r in cb_rows if r["source_path"] == b["cactbot"]]
                commit = rows[0]["source_commit"] if rows else None
                for e in parse_cactbot(zread(z, CB_PREFIX + b["cactbot"])):
                    ee = dict(e)
                    if "actionId" in e:
                        ee["tc"] = tc_action(e["actionId"])
                        ee["bossModSymbol"] = next((x["bossModSymbol"] for x in abil if x["actionId"] == e["actionId"]), None)
                    if "instanceContentTextId" in e:
                        ee["tcText"] = text_rows.get(e["instanceContentTextId"])
                    ee["evidence"] = E_INF
                    ee["sourceUrl"] = "https://github.com/OverlayPlugin/cactbot/blob/%s/%s#L%d" % (commit, b["cactbot"], e["line"])
                    timeline.append(ee)
                tl_status = dict(level=E_INF, note="community cactbot overlay timeline (Global client, normal mode); times are seconds from the last sync inside a segment, segments restart at phase syncs; not verified for TC 7.3",
                                 source=b["cactbot"], commit=commit)

            # ---- fallback rotation (改編), one body per BossMod module (CFC 830 has two bodies)
            first_use, spacing = 8.0, 8.0
            phase_defs = PHASES_WEB.get(nid, []) if in_scope else []
            base_syms = {x for pd in phase_defs if pd.get("hpFromPercent") == 100 for x in pd["symbols"]}
            gated = {x for pd in phase_defs for x in pd["symbols"]} - base_syms
            COND = {"enrage", "wipe", "oneshot", "summon", "suicide"}
            bodies = []
            for mod in dict.fromkeys(r["module"] for r in abil):
                ab = [r for r in abil if r["module"] == mod]
                bs = {r["bossModSymbol"]: r for r in ab}

                def kids_of(r):
                    k = [q["bossModSymbol"] for q in ab if q["bossModSymbol"] != r["bossModSymbol"] and q["bossModSymbol"].startswith(r["bossModSymbol"])]
                    k += [x for x in FALLBACK_LINKS.get(r["bossModSymbol"], []) if x in bs and x not in k]
                    return k

                def damaging_nocast(r):
                    return (r["use"] == "no-cast" and r["casterIsBoss"] and not ({"visual", "teleport", "buff"} & set(r["flags"])) and r["tc"].get("tcName")
                            and (r["shape"] or {"raidwide", "knockback"} & set(r["flags"]) or re.search(r"cleave|aoe|range", r["bossModComment"])))

                def is_parent_cast(r):
                    return r["casterIsBoss"] and (r["use"] == "cast" or (r["use"] == "visual-parent" and (kids_of(r) or r["tc"].get("castSec"))) or damaging_nocast(r))

                def entry(r):
                    return dict(actionId=r["actionId"], tcName=r["tc"].get("tcName"), bossModSymbol=r["bossModSymbol"], module=r["module"], castSec=r["tc"].get("castSec"),
                                recastSecTc=r["tc"].get("recastSec"), intervalSec=max(spacing, r["tc"].get("recastSec") or 0.0), noCast=(r["use"] == "no-cast"),
                                resolvesWith=kids_of(r), flags=r["flags"], shape=r["shape"], targetKind=r["targetKind"], caster=r["caster"])
                parents = [r for r in ab if is_parent_cast(r)]
                kid_set = {k for r in parents for k in kids_of(r)}
                cond = [r for r in ab if ((COND & set(r["flags"])) or re.search(r"on last add death|if adds aren't killed|wipe if|oneshot", r["bossModComment"])) and r["use"] != "auto-attack"]
                cond_syms = {r["bossModSymbol"] for r in cond}
                entries = [entry(r) for r in parents if r["bossModSymbol"] not in kid_set and r["bossModSymbol"] not in gated and r["bossModSymbol"] not in cond_syms]
                phase_entries = [dict(phaseId=pd["id"], hpTriggerPercent=pd.get("hpTriggerPercent"),
                                      entries=[entry(bs[x]) for x in pd["symbols"] if x in bs and is_parent_cast(bs[x]) and x not in cond_syms and x not in kid_set])
                                 for pd in phase_defs if pd.get("hpFromPercent") != 100]
                conditional = [dict(entry(r), trigger=E_OPEN, reason=sorted(COND & set(r["flags"]))) for r in cond]
                actor_casts = [dict(actionId=r["actionId"], tcName=r["tc"].get("tcName"), bossModSymbol=r["bossModSymbol"], caster=r["caster"], castSec=r["tc"].get("castSec"),
                                    flags=r["flags"], shape=r["shape"], note="cast by an actor other than the boss; fired by that actor's own script, not by the boss rotation")
                               for r in ab if not r["casterIsBoss"] and not r["casterIsHelper"] and r["use"] in ("cast", "no-cast") and r["bossModSymbol"] not in kid_set
                               and (r["use"] == "cast" or r["shape"] or re.search(r"cleave|aoe|range|raidwide", r["bossModComment"]))]
                bodies.append(dict(module=mod, bnpcBase=(b.get("phaseBodies") or {}).get(mod, b["credit"][0] if len(set(r["module"] for r in abil)) == 1 else None),
                                   autoAttackActionIds=sorted({r["actionId"] for r in ab if r["use"] == "auto-attack"}),
                                   entries=entries, phaseEntries=phase_entries, conditionalEntries=conditional, actorCasts=actor_casts))
            fallback = dict(label=E_FALL, status="proposal only, not a recreation of the original encounter script",
                            rules=["auto-attack with the first id of autoAttackActionIds at implementation_choice 3.0 s",
                                   "entries (boss casts and boss no-cast cleaves only) fire in listed order, each when off its own interval (max of TC Recast and %.1f s); first use %.1f s after combat starts (implementation_choice, no source)" % (spacing, first_use),
                                   "resolvesWith lists the helper or other-actor rows that belong to the entry (stem rule plus the explicit FALLBACK_LINKS map); their delay after the parent is OPEN",
                                   "phaseEntries run only after their phase trigger; a trigger without a percent is OPEN and the fallback never enters that phase",
                                   "conditionalEntries (enrage, wipe, one-shot, summon, suicide rows) are never part of the rotation: trigger OPEN, an integrator decides how and whether to fire them",
                                   "actorCasts are casts of other actors (adds, phase actors): listed for completeness, no timing",
                                   "bodies: one per BossMod module; CFC 830 has a phase-1 body and a phase-2 body that must not share one rotation"],
                            firstUseSec=first_use, spacingSec=spacing, bodies=bodies)

            by_sym = {}
            for r in abil:
                by_sym.setdefault(r["bossModSymbol"], r)
            # ---- phases
            phases = []
            for p in phase_defs:
                for s in p["symbols"]:
                    if s not in by_sym:
                        raise SystemExit("phase symbol %s not in the BossMod enum of boss %d" % (s, nid))
                phases.append(dict(id=p["id"], label=p["label"], hpFromPercent=p.get("hpFromPercent"), hpToPercent=p.get("hpToPercent"), hpTriggerPercent=p.get("hpTriggerPercent"),
                                   abilities=[dict(bossModSymbol=s, actionId=by_sym[s]["actionId"], tcName=by_sym[s]["tc"].get("tcName")) for s in p["symbols"]],
                                   evidence=E_WEB, sources=[w["url"] for w in WEB_SOURCES.get(nid, []) if in_scope]))
            if b.get("cactbot"):
                seen = set()
                for e in timeline:
                    pc = e.get("phaseComment")
                    if pc and pc not in seen:
                        seen.add(pc)
                        phases.append(dict(id="seg%d" % (len(phases) + 1), cactbotMarker=pc, firstEntryT=e["t"], evidence=E_INF, source="cactbot comment marker (percent in the marker = HP at which the segment starts, as the community file reads)"))

            # ---- HP
            grp = [g for g in duty_file["monsterGroups"] if g["placement"]["bnpcNameId"] == nid]
            lv = grp[0]["placement"]["level"][0] if grp else level_sync
            hl = b.get("hpLog")
            if hl and not hp_seen(root, hl["territory"], hl["maxHp"]):
                raise SystemExit("ACT log table has no max_hp %d in territory %d" % (hl["maxHp"], hl["territory"]))
            hv = next((x for x in hpv3["maxHpByLevel"] if x["level"] == lv), None)
            hp = dict(status=E_OPEN, recordedMaxHp=None,
                      checked=["work/world-evidence-pack/v5-runtime/live_logs/normalized/npc_hp_position_observations (only territory 293, CFC 60 hard, appears; not this duty)",
                               "tables/mappy_actor_observations (no row for this name id)", "data/original-client/spawns/encounters/*.hp.json (1036 only)"],
                      web=[w for w in WEB_NEGATIVE if "garland" in w["url"]] if (nid == 1801 and cfc == 60) else [],
                      **({} if not hl else dict(observedMaxHp=dict(value=hl["maxHp"], evidence=E_INF, source="work/world-evidence-pack/v5-runtime/live_logs/normalized/npc_hp_position_observations (public ACT log act_20240709_global, territory %d; actor identified as the 1801/247 body by work/e26/plan/duty-bosses.md section 3 row 60, source line %d)" % (hl["territory"], hl["line"]),
                                                  note="Global client, 2024 log; not TC 7.3; not verified for this build"))),
                      fallback=dict(label=E_FALL, rule="monster-hp-v3 baseObserved at the boss level for an ordinary actor; a boss multiplier has no source and stays OPEN",
                                    level=lv, levelBasis="placement level" if grp else "duty levelSync", baseObserved=hv["baseObserved"] if hv else None,
                                    maxHpOrdinary=hv["maxHp"] if hv else None, bossMultiplier=None, evidence=E_INF))
            credit = []
            for cb in b["credit"]:
                br = base_row(cb)
                credit.append(dict(bnpcBase=cb, modelChara=br["modelChara"] if br else None, rank=br["rank"] if br else None,
                                   evidence=E_MEAS + " sheet row; role INFERRED (blk-duty-bosses / duty-1..3 bindings)"))
            boss_place = [dict(groupKey=g["groupKey"], legacyBnpcBase=g["model"]["bnpcBase"], level=g["placement"]["level"], observedBases=observed_bases(g["placement"]["status"]),
                               status=g["placement"]["status"], points=[dict(instanceId=p["instanceId"], position=p["position"], rotationRad=p["rotationRad"]) for p in g["placement"]["points"]],
                               positionTier="legacy_layout_candidate (Sapphire 3.3 export; not verified for 7.3)", evidence=E_INF)
                          for g in grp]
            bosses.append(dict(
                order=order, role=b["role"], bnpcNameId=nid, tcName=bname(nid), creditBases=credit, phaseBodies=b.get("phaseBodies"), placements=boss_place, hp=hp,
                abilities=abil, actors=actors,
                adds=dict(note=ADD_NOTES.get(nid) if in_scope else None, evidence=E_INF if (nid in ADD_NOTES and in_scope) else E_OPEN, spawnTrigger=E_OPEN),
                timeline=timeline, timelineStatus=tl_status, phases=phases,
                phasesNote=("web-sourced thresholds are marked 'web-sourced, to verify'; nothing here is a TC-verified script" if (nid in WEB_SOURCES and in_scope)
                            else ("cactbot segments only" if b.get("cactbot") else "no phase source; fallback only")),
                web=WEB_SOURCES.get(nid, []) if in_scope else [], fallback=fallback,
                winCondition=dict(kind="boss-death", bnpcNameId=nid, creditBases=b["credit"],
                                  helpersNeverCredit="ModelChara %d actors (BNpcBase 9020 and the BossMod Helper OIDs)" % HELPER_MODELCHARA, evidence=E_OPEN,
                                  note="no local director script ties a death to the clear; the proposal for the integrator is credit by base id (改編)")))

        # ---- trash / adds + observed-only clusters
        rooms = {}
        for ri, r in enumerate(duty_file["rooms"], 1):
            for gk in r["monsterGroups"]:
                rooms[gk] = dict(roomId=r["roomId"], roomOrder=ri, placeName=(r["placeName"] or {}).get("tcName"))
        packs = []
        for g in duty_file["monsterGroups"]:
            pl = g["placement"]
            if pl["bnpcNameId"] in boss_ids:
                continue
            st = pl["status"]
            packs.append(dict(groupKey=g["groupKey"], room=rooms.get(g["groupKey"]), bnpcNameId=pl["bnpcNameId"], tcName=pl["tcName"], level=pl["level"], count=pl["count"],
                              layers=pl["layers"], legacyBnpcBase=g["model"]["bnpcBase"], observedBases=observed_bases(st),
                              placeable=not st.startswith("legacy-only"), status=st, positionTier="legacy_layout_candidate (Sapphire 3.3 export; not verified for 7.3)",
                              points=[dict(instanceId=p["instanceId"], position=p["position"], rotationRad=p["rotationRad"], wanderRadiusRaw=p["wanderRadiusRaw"], respawnRaw=p["respawnRaw"])
                                      for p in pl["points"]],
                              evidence=E_INF, nameEvidence=E_MEAS))
        observed = [dict(bnpcNameId=o["bnpcNameId"], tcName=o["tcName"], bnpcBase=o["bnpcBase"], rows=o["rows"], centroid=o["centroid"], bbox=o["bbox"], tier=o["tier"],
                         note="observed in this territory without a legacy placement; centroid is a wander centre, not a spawn", evidence=E_INF)
                    for o in duty_file["observedOnlyNames"] if o["tcName"] and o["bnpcNameId"] not in boss_ids and o["tcName"] != "木人"]
        excluded = [dict(bnpcNameId=o["bnpcNameId"], bnpcBase=o["bnpcBase"], rows=o["rows"],
                         reason=("TC BNpcName text is empty: never placed (names are verbatim)" if not o["tcName"] else "training dummy by name"))
                    for o in duty_file["observedOnlyNames"] if (not o["tcName"]) or o["tcName"] == "木人"]
        is_trial = duty["dutyClass"] == "trial"

        ldrop = [dict(x, evidence="community merged (Lumina supplemental, Global data, not TC-verified)") for x in loot["bossDrop"] if x["cfc"] == cfc]
        lother = [x for t in ("bossChest", "chestCandidates", "dungeonDrop") for x in loot[t] if x["cfc"] == cfc]
        rewards = duty_file["rewards"]
        doc = dict(
            schemaVersion=1, tool=TOOL, lane="enc-arr-d4", registered=False, enabled=False,
            status="default-off encounter data; engineering only; nothing seen in the client; names verbatim from the installed TC sheets",
            duty=dict(cfc=cfc, tcName=duty["tcName"], territoryType=duty["territoryType"], placeName=duty["placeName"], dutyClass=duty["dutyClass"],
                      totalPlayers=duty["totalPlayers"], levelRequired=duty["levelRequired"], levelSync=duty["levelSync"], timeLimitMin=duty["timeLimitMin"],
                      unlock=duty["unlock"], evidence=E_MEAS),
            bosses=bosses,
            trashPacks=[] if is_trial else packs, addPlacements=packs if is_trial else [], observedOnly=observed, excludedActors=excluded,
            trashNote=("dungeon trash: positions are the Sapphire 3.3 legacy layout joined to the 7.3 observed bases of the same name; 'placeable' false = the name was never observed in this territory"
                       if not is_trial else "trial: no trash; addPlacements are legacy-layout placements of non-boss names (adds)"),
            speech=dict(rows=duty_file["text"]["instanceContentTextData"], evidence=E_MEAS + " (TC InstanceContentTextData)"),
            coffers=dict(markers=duty_file["coffers"]["markers"], pools=E_OPEN,
                         note="no chest rows for this duty in data/original-client/items/loot.json (its level filter 1..50 includes this duty); DutyCatalog loads observedLootTables only, which is empty here",
                         bossDropRows=ldrop, otherLootRows=lother, evidence=E_MEAS + " (markers) / " + E_OPEN + " (pools)"),
            clear=dict(sequence=(contract["clearSequence"] if contract else None), quest=(contract["quest"] if contract else None), trigger=E_OPEN, finalDeathBinding=None,
                       exp_gil=rewards["exp_gil"], rewardsNote=rewards["tier"], evidence=E_MEAS if contract else E_OPEN),
            open=["death -> duty clear trigger (no local director script)", "boss HP (no recorded value for this duty; fallback only)",
                  "timeline / phase order for every boss except where a cactbot timeline is listed", "delay between a boss visual cast and its helper AOE casts",
                  "chest loot pools and the exit/return flow in the client", "name-plate text of every placed actor in the client"])
        doc["counts"] = dict(bosses=len(bosses), abilities=sum(len(b["abilities"]) for b in bosses), timelineEntries=sum(len(b["timeline"]) for b in bosses),
                             trashPacks=len(doc["trashPacks"]), addPlacements=len(doc["addPlacements"]),
                             placeable=sum(1 for p in packs if p["placeable"]), observedOnly=len(observed))
        (out / ("%d.json" % cfc)).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        index.append(dict(cfc=cfc, tcName=duty["tcName"], file="%d.json" % cfc, counts=doc["counts"]))
        print(cfc, duty["tcName"], doc["counts"])
    (out / "index.json").write_text(json.dumps(dict(schemaVersion=1, tool=TOOL, registered=False, enabled=False, encounters=index), ensure_ascii=False, indent=1) + "\n",
                                    encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
