"""Tank/healer role duties read from the TC text model (skills.json): mitigation %, shields, heals,
HoTs, durations, recasts, MP; with simple efficiency numbers and a text-derived usage rule.
Out: role-duties.json"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(os.path.join(HERE, "skills.json"), encoding="utf-8"))["jobs"]
TANKS = ["GLA", "PLD", "MRD", "WAR", "DRK", "GNB"]
HEALERS = ["CNJ", "WHM", "SCH", "AST", "SGE"]
MIT = re.compile(r"(?:自身|目標|自身及周圍隊員|周圍隊員|自身和周圍隊員|自身與周圍隊員)?(?:所受(?:到)?的|受到的)(物理|魔法)?傷害(?:減輕|降低)([0-9]+)%")


def row(a, b):
    t = b["text"]
    mits = [{"kind": (m.group(1) or "all"), "percent": int(m.group(2)), "span": m.group(0)} for m in MIT.finditer(t)]
    for x in b["extra"]:
        if x["kind"] == "targetOutgoingDown":
            mits.append({"kind": "enemy outgoing", "physical": x["physical"], "magic": x["magic"]})
        if x["kind"] == "enemiesOutgoingDown":
            mits.append({"kind": "enemies outgoing", "percent": x["percent"]})
    dur = [d for d in b["durations"] if d.get("seconds")]
    sh = b["shields"]
    shp = re.findall(r"(?:防護罩|護盾)[^。\n]*?(?:恢復力|吸收量)?[：:]?\s*([0-9]+)", t)
    heal = b["heal"]; hot = b["hot"]
    party = ("隊員" in t) or ("周圍" in t and "敵人" not in t)
    invuln = "無法令HP減少到" in t or "不會減少" in t or "HP不會降到" in t or "無敵" in t
    mp = a["cost"]["mp"] or 0
    eff = {}
    if heal and mp:
        eff["healPotencyPer1000MP"] = round(heal / mp * 1000, 1)
    if heal and a["gcd"]:
        eff["healPotencyPerSecondOfGCD"] = round(heal / max(a["cast"] or 2.5, 2.5), 1)
    if heal and not a["gcd"] and a["recast"]:
        eff["healPotencyPerSecondOfRecast"] = round(heal / a["recast"], 2)
    if hot and hot.get("potency"):
        eff["hotTotal"] = hot["potency"] * (hot.get("seconds") or 15) // 3
    if not (mits or sh or heal or hot or invuln or shp):
        return None
    if invuln:
        rule = "lethal hit imminent or HP<20% with no heal coming (text: HP cannot drop below 1 / invulnerable)"
    elif mits and party:
        rule = "telegraphed raidwide within the duration (%ss)" % (dur[0]["seconds"] if dur else "?")
    elif mits:
        p = max([m.get("percent", 0) for m in mits] + [0])
        rule = "tankbuster or multi-mob pull while tanking; stack the %d%% tool with a different tool" % p if p else "enemy damage-down on a raidwide/tankbuster"
    elif heal or hot:
        rule = ("party HP deficit >= heal potency on 2+ members" if party else "single target deficit >= heal potency") + "; prefer free oGCD heals (recast) before MP GCD heals"
    else:
        rule = "shield before predictable damage"
    return {"id": a["id"], "name": a["name"], "level": a["level"], "quest": a["quest"], "gcd": a["gcd"], "cast": a["cast"], "recast": a["recast"],
            "charges": a["maxCharges"], "mp": mp, "levels": [b["from"], b["to"]], "mitigation": mits, "shields": sh, "shieldPotencyInText": [int(x) for x in shp],
            "healPotency": heal, "hot": hot, "durations": dur, "party": party, "invulnerability": invuln, "efficiency": eff,
            "autoRule_INF": rule, "text": t}


out = {}
for job in TANKS + HEALERS:
    rows = []
    for a in J[job]["actions"]:
        if a["limitBreakTier"] or a["level"] <= 0:
            continue
        for b in a["brackets"]:
            r = row(a, b)
            if r:
                rows.append(r)
    rows.sort(key=lambda r: (r["level"], r["id"], r["levels"][0]))
    out[job] = rows
json.dump({"basis": "skills.json (TC 7.3 tooltip text, T1); autoRule_INF are usage rules derived from the text effect, not from guides",
           "jobs": out}, open(os.path.join(HERE, "role-duties.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for job, rows in out.items():
    print(job, len(rows), [(r["name"], r["level"], [m.get("percent") for m in r["mitigation"]], r["healPotency"]) for r in rows][:8])
