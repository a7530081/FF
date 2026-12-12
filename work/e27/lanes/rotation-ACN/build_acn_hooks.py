"""E27 lane rotation-ACN: writes the activation edits (patch 0002) into a COPY of data/jobs.

Usage: python -I -B -X utf8 build_acn_hooks.py <copy-root>   (never the main tree)
Edits, all on ACN/SMN files only, CRLF and the files' own layout kept:
  data/jobs/catalog-manifest.json      + "arcanist-rotation.json" (one line)
  data/jobs/arcanist-starter.json      ACN/SMN allowedSkillIds + requiredRoleAbilityIds (acn.lucid_dreaming)
  data/jobs/curated/acn.kit.json       projectAbilities + 7 gauges
  data/jobs/curated/smn.kit.json       projectAbilities + 7 gauges
  data/jobs/spec-rotations/acn.json    brackets Lv1-51 rewritten (Lv52+ untouched)
  data/jobs/spec-rotations/smn.json    brackets Lv1-51 rewritten (Lv52+ untouched)
"""
from __future__ import annotations
import json, sys
from pathlib import Path

ROOT = Path(sys.argv[1])
J = ROOT / "data/jobs"

ACN_NEW = ["acn.summon_carbuncle", "acn.physick", "acn.aethercharge", "acn.summon_ruby", "acn.ruby_ruin", "acn.summon_topaz",
           "acn.topaz_ruin", "acn.summon_emerald", "acn.emerald_ruin", "acn.ruby_outburst", "acn.topaz_outburst",
           "acn.emerald_outburst", "acn.lucid_dreaming"]
SMN_NEW = ["smn.summon_ifrit", "smn.summon_titan", "smn.summon_garuda"]
ROLE = ["acn.lucid_dreaming"]


def read(p: Path) -> str:
    return p.read_bytes().decode("utf-8")


def write(p: Path, text: str) -> None:
    assert "\r\n" in text
    p.write_bytes(text.encode("utf-8"))


def insert_list(text: str, anchor: str, last_item: str, items: list[str], indent: str) -> str:
    """Insert items after last_item inside the first list that follows anchor (CRLF kept)."""
    a = text.index(anchor)
    i = text.index('"%s"' % last_item, a)
    end = i + len('"%s"' % last_item)
    add = "".join(',\r\n%s"%s"' % (indent, x) for x in items)
    return text[:end] + add + text[end:]


# 1. manifest
m = read(J / "catalog-manifest.json")
if "arcanist-rotation.json" not in m:
    m = m.replace('  "arcanist-starter.json"\r\n', '  "arcanist-starter.json",\r\n  "arcanist-rotation.json"\r\n')
    assert "arcanist-rotation.json" in m
    write(J / "catalog-manifest.json", m)

# 2. arcanist-starter.json (ACN then SMN job blocks)
s = read(J / "arcanist-starter.json")
if "acn.summon_carbuncle" not in s:
    acn = s.index('"id": "ACN"')
    smn = s.index('"id": "SMN"')
    head, acn_block, rest = s[:acn], s[acn:smn], s[smn:]
    sch = rest.index('"id": "SCH"')
    smn_block, tail = rest[:sch], rest[sch:]
    acn_block = insert_list(acn_block, '"requiredRoleAbilityIds"', "acn.resurrection", ROLE, "    ")
    acn_block = insert_list(acn_block, '"allowedSkillIds"', "acn.resurrection", ACN_NEW, "    ")
    smn_block = insert_list(smn_block, '"requiredRoleAbilityIds"', "acn.resurrection", ROLE, "    ")
    smn_block = insert_list(smn_block, '"allowedSkillIds"', "acn.resurrection", ACN_NEW + SMN_NEW, "    ")
    write(J / "arcanist-starter.json", head + acn_block + smn_block + tail)

# 3. kits
GAUGES = [
    ("carbuncle", "卡邦庫爾", 1, 2, None, "TC Action 25798 卡邦庫爾召喚 (Lv2) '召喚協助召喚士的卡邦庫爾'; 25800/25802-25804 '發動條件：…卡邦庫爾處於同行狀態'. The pet itself is not modelled: 1 = summoned (pet hits, position and despawn OPEN)."),
    ("rubyFavour", "紅寶石的奧秘", 1, 6, None, "TC Action 25800 乙太蓄能 Lv6 '追加效果：紅寶石的奧秘'; spent by 25802 紅寶石召喚 (PrimaryCostType 71 value 1). Not a Status row (job gauge state)."),
    ("topazFavour", "黃寶石的奧秘", 1, 15, "acn.summon_topaz", "TC Trait 466 乙太蓄能效果提高 (Lv15, Quest 66639 黃玉的魔紋) '對自身附加紅寶石的奧秘、黃寶石的奧秘狀態'; gated by the ability 66639 teaches (25803 UnlockLink 66639)."),
    ("emeraldFavour", "綠寶石的奧秘", 1, 22, None, "TC Trait 467 乙太蓄能效果提高II (Lv22, no quest) '…綠寶石的奧秘狀態'; spent by 25804 綠寶石召喚 (cost 71 value 3)."),
    ("fireAttunement", "火屬性乙太", 2, 6, None, "TC Action 25802 '為自身附加2階火屬性乙太狀態 持續時間：30秒'; spent by 25808/25814 (PrimaryCostType 72). The 30 s expiry is not modelled (OPEN)."),
    ("earthAttunement", "土屬性乙太", 4, 15, None, "TC Action 25803 '為自身附加4階土屬性乙太狀態 持續時間：30秒'; spent by 25809/25815 (PrimaryCostType 73). The 30 s expiry is not modelled (OPEN)."),
    ("windAttunement", "風屬性乙太", 4, 22, None, "TC Action 25804 '為自身附加4階風屬性乙太狀態 持續時間：30秒'; spent by 25810/25816 (PrimaryCostType 74). The 30 s expiry is not modelled (OPEN)."),
]


def gauge_json(indent: str) -> str:
    out = []
    for gid, name, mx, lv, req, src in GAUGES:
        d = {"id": gid, "name": name, "maximum": mx, "unlockLevel": lv}
        if req: d["requiresAbility"] = req
        d["kind"] = "gauge"
        d["source"] = src
        lines = json.dumps(d, ensure_ascii=False, indent=1).split("\n")
        out.append("\r\n".join(indent + l for l in lines))
    return ",\r\n".join(out)


def project_json(ids: list[str], indent: str) -> str:
    out = []
    for aid in ids:
        if aid == "acn.lucid_dreaming": continue   # tactical role action: not a pool ability
        d = {"abilityId": aid, "pool": False,
             "reason": "E27 rotation-ACN: original kit action from arcanist-rotation.json (TC Action row cited there); not a draft card"}
        lines = json.dumps(d, ensure_ascii=False, indent=1).split("\n")
        out.append("\r\n".join(indent + l for l in lines))
    return ",\r\n".join(out)


for kit, ids in (("acn", ACN_NEW), ("smn", ACN_NEW + SMN_NEW)):
    p = J / "curated" / (kit + ".kit.json")
    k = read(p)
    if '"carbuncle"' in k: continue
    k = k.replace(' "projectAbilities": [],\r\n', ' "projectAbilities": [\r\n' + project_json(ids, "  ") + "\r\n ],\r\n", 1)
    # append the gauges after the aetherflow resource (the only resource of both kits)
    r = k.index(' "resources": [')
    close = k.index("\r\n  }\r\n ],", r)
    k = k[:close] + "\r\n  },\r\n" + gauge_json("  ") + "\r\n ]," + k[close + len("\r\n  }\r\n ],"):]
    write(p, k)

# 4. spec rotations: Lv1-51 brackets rebuilt from one rule list, gated by level (owned/ready/quest are checked at run time)
CATALOG = {}
for f in ("arcanist-starter.json", "arcanist-rotation.json"):
    for a in json.loads(read(J / f))["abilities"]:
        CATALOG[a["id"]] = a
QUEST = {"acn.summon_topaz": 66639, "acn.ruin_ii": 65997, "smn.summon_ifrit": 66627, "smn.summon_titan": 66628,
         "smn.summon_garuda": 66631, "smn.painflare": 66629}
NO_ATTUNE = ["gauge:fireAttunement==0", "gauge:earthAttunement==0", "gauge:windAttunement==0"]
NO_ARCANA = ["gauge:rubyFavour==0", "gauge:topazFavour==0", "gauge:emeraldFavour==0"]
B_DER = "derived-rotations.json#ACN st_priority (乙太蓄能 when ATTUNE==0 && ARC==0; Ruin under 乙太蓄能; Gemshine ATTUNE>=1; summon ATTUNE==0; Ruin)"


def e(do: str, when: list[str], basis: str) -> dict:
    a = CATALOG[do]
    return {"do": do, "when": when, "basis": basis, "action": a["sourceActionIds"][0], "questLock": QUEST.get(do, 0)}


def st_list(job: str) -> list[dict]:
    gems = [e("acn.topaz_ruin", [], B_DER), e("acn.emerald_ruin", [], B_DER), e("acn.ruby_ruin", [], B_DER)]
    summons = []
    if job == "SMN": summons.append(e("smn.summon_titan", list(NO_ATTUNE), "trait 469: 黃寶石召喚 becomes 土神召喚 (replaced, not optional)"))
    summons.append(e("acn.summon_topaz", list(NO_ATTUNE), B_DER))
    if job == "SMN": summons.append(e("smn.summon_garuda", list(NO_ATTUNE), "trait 470: 綠寶石召喚 becomes 風神召喚 (replaced, not optional)"))
    summons.append(e("acn.summon_emerald", list(NO_ATTUNE), B_DER))
    if job == "SMN": summons.append(e("smn.summon_ifrit", list(NO_ATTUNE), "trait 468: 紅寶石召喚 becomes 火神召喚 (replaced, not optional)"))
    summons.append(e("acn.summon_ruby", list(NO_ATTUNE), B_DER))
    return ([e("acn.ruin_ii", ["status.self:aethercharge", "mp>=300"], B_DER), e("acn.ruin", ["status.self:aethercharge", "mp>=300"], B_DER)]
            + gems + summons + [e("acn.ruin_ii", ["mp>=300"], "derived"), e("acn.ruin", ["mp>=300"], "derived")])


def aoe_list(job: str) -> list[dict]:
    st = st_list(job)
    outs = [e("acn.topaz_outburst", [], "AoE: 110 x targets > 240 from 3 targets (sheet 25815 vs 25809)"),
            e("acn.emerald_outburst", [], "AoE: 70 x targets > 160 from 3 targets (sheet 25816 vs 25810)"),
            e("acn.ruby_outburst", [], "AoE: 160 x targets > 340 from 3 targets (sheet 25814 vs 25808)")]
    filler = [e("acn.outburst", ["mp>=300"], "AoE: 100 x targets > 270 (中毀滅) / 240 (毀滅) from 3 targets (sheet 16511 vs 172/163)")]
    # under 乙太蓄能 the AoE filler replaces Ruin; attuned AoE forms before the single-target forms (owned from Lv26)
    return ([e("acn.outburst", ["status.self:aethercharge", "mp>=300"], B_DER)] + st[:2] + outs + st[2:-2] + filler + st[-2:])


def ogcd_list(job: str) -> list[dict]:
    out = [e("acn.summon_carbuncle", ["gauge:carbuncle==0"], "Aethercharge and every gem summon need 卡邦庫爾處於同行狀態 (TC 25800/25802-25804)"),
           e("acn.aethercharge", NO_ATTUNE + NO_ARCANA, B_DER),
           e("acn.energy_drain", ["gauge:aetherflow==0"], "derived ogcd_priority (吸取能量 at AETHERFLOW==0)")]
    if job == "SMN":
        out.append(e("smn.painflare", ["gauge:aetherflow>=1", "enemies.near.target(5)>=3"], "AoE: 150 x targets > 340 from 3 targets (sheet 3578 vs 181)"))
    out.append(e("acn.fester", ["gauge:aetherflow>=1"], "derived ogcd_priority (潰爛爆發 at AETHERFLOW>=1)"))
    out.append(e("acn.lucid_dreaming", ["mp.pct<=70"], "implementation_choice: the healer weave Lucid rule (BMR MP <= 70%, RoleRotation.cs)"))
    return out


def solo_list(job: str) -> list[dict]:
    return [e("acn.physick", ["self.hp.pct<50"], "implementation_choice: solo self-heal below 50% (kit selfHealBelowFraction 0.5)")] + st_list(job)


def level_ok(entry: dict, to_level: int) -> bool:
    return CATALOG[entry["do"]]["minPermanentLevel"] <= to_level


for job in ("acn", "smn"):
    p = J / "spec-rotations" / (job + ".json")
    doc = json.loads(read(p))
    J_ = job.upper()
    for b in doc["brackets"]:
        if b["fromLevel"] > 51: continue
        hi = b["toLevel"]
        b["st"] = [x for x in st_list(J_) if level_ok(x, hi)]
        b["aoe"] = [x for x in aoe_list(J_) if level_ok(x, hi)] if hi >= 26 else [x for x in st_list(J_) if level_ok(x, hi)]
        b["aoeMinTargets"] = 3 if hi >= 26 else None
        b["solo"] = [x for x in solo_list(J_) if level_ok(x, hi)]
        b["ogcd"] = [x for x in ogcd_list(J_) if level_ok(x, hi)]
        b["soloOgcd"] = None
        b["fidelityGaps"] = sorted(set(b.get("fidelityGaps") or []) | {
            "E27 rotation-ACN hand rules (work/e27/lanes/rotation-ACN/STATUS.md); 乙太蓄能 +50 Ruin potency not modelled; attunement 30 s expiry not modelled; Carbuncle/Aethercharge are instant utilities in the engine (sheet: GCD)"})
    doc["note"] = (doc.get("note") or "") + " Lv1-51 brackets: E27 rotation-ACN hand rules (build_acn_hooks.py), not the generator output."
    text = json.dumps(doc, ensure_ascii=False, indent=1).replace("\n", "\r\n")
    write(p, text)
print("ok")
