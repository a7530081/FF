"""Part 1: structured skill model from the TC 7.3 text + sheet columns.

Reads data/jobs/generated/<job>/{actions,traits,statuses}.json (already parsed by
tools/job_audit/build_skill_defs.py from ActionTransient/TraitTransient/Status + Action columns)
and normalises it into one effect model per action per level bracket.  Extra regexes here close
gaps the generic parser left (trait multipliers, recast/cast changes, stack caps, durations,
'grants X' states).  Every fragment that is still not understood is kept verbatim under
`unparsed`, never guessed.

Run: python -B work/lane-rotations/derive/build_skills.py
Out: work/lane-rotations/derive/skills.json, parse-coverage.json
"""
import json, re, glob, os, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
GEN = os.path.join(ROOT, "data", "jobs", "generated")
OUT = os.path.dirname(os.path.abspath(__file__))

# ---- extra text rules (T1: these read the TC wording) -------------------------------------------
RX = [
    ("traitDamageMultiplier", re.compile(r"技能造成的傷害提高至基本值的([0-9.]+)倍"), lambda m: {"multiplier": float(m.group(1))}),
    ("traitHealMultiplier", re.compile(r"恢復量也提高至基本值的([0-9.]+)倍"), lambda m: {"multiplier": float(m.group(1))}),
    ("recastSetTo", re.compile(r"(\S+?)的冷卻時間縮短到([0-9.]+)秒"), lambda m: {"action": m.group(1), "seconds": float(m.group(2))}),
    ("durationSetTo", re.compile(r"(\S+?)的持續時間延長到([0-9.]+)秒"), lambda m: {"action": m.group(1), "seconds": float(m.group(2))}),
    ("effectAmountSetTo", re.compile(r"(\S+?)的效果量提高到([0-9.]+)%"), lambda m: {"status": m.group(1), "percent": float(m.group(2))}),
    ("stackCapSetTo", re.compile(r"(\S+?)(?:可以累積到|的累積次數增加到|最多可以累積)([0-9]+)(?:階|次)"), lambda m: {"subject": m.group(1), "max": int(m.group(2))}),
    ("instantCast", re.compile(r"發動(\S+?)不需要詠唱時間"), lambda m: {"action": m.group(1)}),
    ("chargesSetTo", re.compile(r"(\S+?)的(?:最大)?累積(?:次數|使用次數)(?:增加|提高)?(?:到|至)([0-9]+)"), lambda m: {"action": m.group(1), "charges": int(m.group(2))}),
    ("potencyUp", re.compile(r"(\S+?)的威力提高(?:到|至)?([0-9]+)"), lambda m: {"action": m.group(1), "value": int(m.group(2))}),
    ("damageUpPercent", re.compile(r"(?:自身)?(?:發動)?(\S*?)(?:攻擊)?造成的傷害提高([0-9]+)%"), lambda m: {"scope": m.group(1), "percent": int(m.group(2))}),
    ("damageTakenUpPercent", re.compile(r"(?:目標)?(?:受到|所受)(?:的)?(\S*?)傷害提高([0-9]+)%"), lambda m: {"scope": m.group(1), "percent": int(m.group(2))}),
    ("damageTakenDownPercent", re.compile(r"(?:受到|所受)(?:的)?(\S*?)傷害(?:減輕|降低)([0-9]+)%"), lambda m: {"scope": m.group(1), "percent": int(m.group(2))}),
    ("hasteRecastCast", re.compile(r"(?:詠唱時間和複唱時間|詠唱時間與複唱時間|複唱時間和詠唱時間|戰技與魔法的詠唱時間和複唱時間|自動攻擊間隔、戰技與魔法的詠唱時間和複唱時間)縮短([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("critRateUp", re.compile(r"暴擊發動率提高([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("dhRateUp", re.compile(r"直擊發動率提高([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("gainsStatus", re.compile(r"(?:可獲得|獲得|附加)([^\s，、。：]+?(?:預備|雲砧|火苗))"), lambda m: {"status": m.group(1)}),
    ("mpRestorePoints", re.compile(r"恢復([0-9]+)點MP"), lambda m: {"mp": int(m.group(1))}),
    ("aspectPotencyPercent", re.compile(r"(火|冰)屬性魔法威力(提高|降低)([0-9]+)%"), lambda m: {"element": m.group(1), "sign": 1 if m.group(2) == "提高" else -1, "percent": int(m.group(3))}),
    ("targetOutgoingDown", re.compile(r"令目標物理攻擊造成的傷害降低([0-9]+)%，魔法攻擊造成的傷害降低([0-9]+)%"), lambda m: {"physical": int(m.group(1)), "magic": int(m.group(2))}),
    ("enemiesOutgoingDown", re.compile(r"(?:使)?自身周圍的敵人攻擊傷害降低([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("nextSpellInstant", re.compile(r"下次詠唱的魔法沒有任何詠唱時間"), lambda m: {}),
    ("ignorePositionalRequirement", re.compile(r"無視技能的方向要求"), lambda m: {}),
    ("knockbackImmunity", re.compile(r"擊退與吸引效果失效"), lambda m: {}),
    ("castNotInterrupted", re.compile(r"詠唱的魔法不會被任何妨礙打斷"), lambda m: {}),
    ("partyPercentHeal", re.compile(r"恢復自身及周圍隊員最大HP的([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("lifesteal", re.compile(r"將自身物理攻擊所造成傷害的一部分轉化為自身的HP"), lambda m: {}),
    ("enmityUp", re.compile(r"(?:極大幅度增加戰鬥時獲得的仇恨量|令目標對自身仇恨提高|繼續提高自身仇恨)"), lambda m: {}),
    ("enmityTransfer", re.compile(r"將自身仇恨的([0-9]+)%轉移給目標隊員"), lambda m: {"percent": int(m.group(1))}),
    ("thunderheadOnAspectChange", re.compile(r"未處於星極火或靈極冰狀態時附加其中任意一種狀態，以及星極火與靈極冰狀態相互轉換時(?:可獲得雲砧)?"), lambda m: {"grants": "雲砧"}),
    ("summonsDemi", re.compile(r"召喚化身"), lambda m: {}),
    ("conditionalPotencyUp", re.compile(r"(\S+?)狀態下威力提升([0-9]+)"), lambda m: {"status": m.group(1), "value": int(m.group(2))}),
    ("partyDamageUpPercent", re.compile(r"令自身及周圍[0-9]*米?內?的隊員攻擊傷害提高([0-9]+)%"), lambda m: {"percent": int(m.group(1))}),
    ("aspectMpCost", re.compile(r"(火|冰)屬性魔法消耗的MP(提高2倍|變為0)"), lambda m: {"element": m.group(1), "rule": m.group(2)}),
]


def extra(text):
    out = []
    for kind, rx, f in RX:
        for m in rx.finditer(text or ""):
            d = {"kind": kind, "sourceSpan": m.group(0), "provenance": "T1-regex(derive)"}
            d.update(f(m))
            out.append(d)
    return out


def norm_bracket(b, sheet):
    items = b.get("items", [])
    e = {"from": b["fromLevel"], "to": b["toLevel"], "text": b["text"]}
    pot = None; combo = []; pos = []; cond = []; heal = None; hot = None; dot = None; falloff = None
    durs = []; grants = []; reqs = []; gg = []; gs = []; procs = []; pct = []; shields = []; charges = None; misc = []
    for it in items:
        k = it["kind"]
        if k == "potency" and pot is None: pot = it["value"]
        elif k == "comboPotency": combo.append({"value": it["value"], "after": it.get("comboPredecessor")})
        elif k in ("positionalPotency", "comboPositionalPotency"): pos.append({"value": it["value"], "position": it.get("position"), "combo": k.startswith("combo"), "after": it.get("comboPredecessor")})
        elif k == "conditionalPotency": cond.append({"value": it["value"], "condition": it.get("condition")})
        elif k == "perStackPotency": cond.append({"perStack": it["value"]})
        elif k == "healPotency" and heal is None: heal = it["value"]
        elif k == "conditionalHealPotency": cond.append({"heal": it["value"], "condition": it.get("condition")})
        elif k == "hotPotency": hot = it["value"]
        elif k == "dotPotency": dot = it["value"]
        elif k == "secondaryTargetFalloff": falloff = it["percent"]
        elif k == "duration": durs.append({"subject": it.get("subject"), "seconds": it.get("seconds"), "permanent": it.get("permanent", False)})
        elif k == "grantsEffect": grants.append({"name": it.get("name"), "target": it.get("target"), "trigger": it.get("trigger")})
        elif k == "requirement": reqs.append(it.get("conditions") or it.get("text"))
        elif k == "gaugeGain": gg.append({"resource": it.get("resource"), "amount": it.get("amount")})
        elif k in ("gaugeSpend", "gaugeDrain"): gs.append({"resource": it.get("resource"), "amount": it.get("amount"), "drain": k == "gaugeDrain"})
        elif k == "procChance": procs.append({"percent": it.get("percent"), "trigger": it.get("trigger")})
        elif k == "percentEffect": pct.append({"text": it.get("text"), "percent": it.get("percent")})
        elif k == "shield": shields.append({"percent": it.get("percent"), "basis": it.get("basis")})
        elif k == "charges": charges = it.get("value")
        elif k in ("attack", "healDescriptor", "shieldDescriptor", "healOverTimeDescriptor", "note", "notHotbarAssignable"): pass
        else: misc.append({k2: v for k2, v in it.items() if k2 not in ("confidence",)})
    # attach DoT duration: first duration whose subject mentions 持續傷害 or follows dotPotency
    dot_dur = next((d["seconds"] for d in durs if d.get("subject") and "持續傷害" in d["subject"] and d.get("seconds")), None)
    hot_dur = next((d["seconds"] for d in durs if d.get("subject") and ("恢復" in d["subject"] or d["subject"] == "hot") and d.get("seconds")), None)
    if dot and not dot_dur:
        dot_dur = next((d["seconds"] for d in durs if d.get("seconds")), None)
    if hot and not hot_dur:
        hot_dur = next((d["seconds"] for d in durs if d.get("seconds")), None)
    if not dot:
        lines = (b["text"] or "").split("\n")
        for i, ln in enumerate(lines):
            m = re.match(r"^\s*威力：(\d+)\s*持續時間：(\d+)秒", ln)
            prev = lines[i - 1] if i else ""
            if m and i and ("追加效果：" in prev or "持續傷害" in prev) and "恢復" not in prev:
                dot = int(m.group(1)); dot_dur = int(m.group(2))
                misc.append({"kind": "dotFromLinePair", "sourceSpan": prev.strip() + " / " + ln.strip(), "provenance": "T1-regex(derive)"})
                if pot == dot and sum(1 for x in items if x["kind"] == "potency") < 2:
                    pot = None
                break
    shape = None
    for it in items:
        if it["kind"] == "attack": shape = it.get("shape"); break
    aoe = bool(sheet.get("effectRangeMeters")) or (shape not in (None, "single"))
    unparsed = [u["residue"] for u in b.get("unparsedFragments", [])]
    ex = extra("\n".join(unparsed)) if unparsed else []
    still = []
    for u in unparsed:
        r = u
        for x in ex:
            r = r.replace(x["sourceSpan"], "")
        r = r.strip(" ，、。/|")
        if len(r) >= 2: still.append(r)
    e.update({"potency": pot, "comboPotency": combo, "positional": pos, "conditionalPotency": cond,
              "falloffPercent": falloff, "aoe": aoe, "dot": {"potency": dot, "seconds": dot_dur} if dot else None,
              "heal": heal, "hot": {"potency": hot, "seconds": hot_dur} if hot else None, "shields": shields,
              "durations": durs, "grants": grants, "requires": reqs, "gaugeGain": gg, "gaugeSpend": gs, "procs": procs,
              "percentEffects": pct, "charges": charges, "other": misc, "extra": ex, "unparsed": still,
              "lineCoverage": b.get("lineCoverage")})
    return e


def build():
    idx = json.load(open(os.path.join(GEN, "index.json"), encoding="utf-8"))
    jobs = {}; cov = {"perJob": {}, "unparsedSamples": collections.Counter()}
    for j in idx["jobs"]:
        ab = j["abbr"]; d = os.path.join(GEN, ab.lower())
        acts = json.load(open(os.path.join(d, "actions.json"), encoding="utf-8"))["actions"]
        trs = json.load(open(os.path.join(d, "traits.json"), encoding="utf-8"))["traits"]
        sts = json.load(open(os.path.join(d, "statuses.json"), encoding="utf-8"))["statuses"]
        A = []; nb = nfull = nun = nunx = 0
        for a in acts:
            s = a["sheet"]
            cost = s.get("primaryCost") or {}
            interp = cost.get("interpretation") or {}
            rec = {"id": a["id"], "name": a["name"], "ownedByJob": a["owner"]["ownedByThisJob"] or a["owner"]["ownedByBaseClass"],
                   "roleAction": a["flags"]["roleAction"], "limitBreakTier": a["flags"]["limitBreakTier"],
                   "playerAction": a["flags"]["isPlayerAction"], "conditionalOnly": a["flags"]["conditionalOnly"],
                   "level": s["unlockLevel"], "quest": (s.get("unlockQuest") or {}).get("id") if isinstance(s.get("unlockQuest"), dict) else s.get("unlockQuest"),
                   "category": (s.get("actionCategory") or {}).get("name"), "gcd": s["gcd"], "cast": s["castSeconds"],
                   "recast": s["recastSeconds"], "cdGroup": s["cooldownGroup"], "cdGroup2": s.get("additionalCooldownGroup"),
                   "maxCharges": s["maxCharges"],
                   "cost": {"type": cost.get("type"), "value": cost.get("value"), "mp": interp.get("amount") if interp.get("resource") == "MP" else None,
                            "requiresStatus": (interp.get("requiresStatus") or {}).get("name")},
                   "secondaryCost": s.get("secondaryCost"),
                   "range": s["rangeMeters"], "radius": s["effectRangeMeters"], "castType": s.get("castType"),
                   "targets": [k for k, v in (s.get("targets") or {}).items() if v],
                   "comboFrom": s.get("comboPredecessor"), "preservesCombo": s.get("preservesCombo"),
                   "procStatus": (s.get("procStatus") or {}).get("name"), "statusGainSelf": s.get("statusGainSelf"),
                   "replacedBy": [{"id": r["replacement"]["id"], "name": r["replacement"]["name"], "level": (r.get("trait") or {}).get("level"), "trait": (r.get("trait") or {}).get("id")}
                                  for r in a["replacements"]["replaceAction"]],
                   "followUps": a["replacements"].get("followUps"), "followsFrom": a["replacements"].get("followsFrom"),
                   "statusesGranted": [{"name": g["name"], "ids": [c["id"] for c in g.get("statusCandidates", [])], "seconds": g.get("durationSeconds")} for g in a["statuses"]["granted"]],
                   "brackets": [norm_bracket(b, s) for b in a["parsed"]["levelBrackets"]]}
            for b in rec["brackets"]:
                nb += 1
                if not b["unparsed"] and not a["parsed"]["levelBrackets"][rec["brackets"].index(b)].get("unparsedFragments"): nfull += 1
                if a["parsed"]["levelBrackets"][rec["brackets"].index(b)].get("unparsedFragments"): nun += 1
                if b["unparsed"]:
                    nunx += 1
                    for u in b["unparsed"]: cov["unparsedSamples"][u[:40]] += 1
            A.append(rec)
        T = []
        for t in trs:
            p = t["parsed"]
            ex = extra(t["description"])
            un = [u["residue"] for u in p.get("unparsedFragments", [])]
            still = []
            for u in un:
                r = u
                for x in ex:
                    r = r.replace(x["sourceSpan"], "")
                r = r.strip(" ，、。/|")
                if len(r) >= 2: still.append(r)
            T.append({"id": t["id"], "name": t["name"], "level": t["sheet"]["level"], "quest": (t["sheet"].get("quest") or {}).get("id"),
                      "text": t["description"], "mentions": p.get("mentionsActions"), "modifications": p.get("modifications"),
                      "items": p.get("items"), "extra": ex, "unparsed": still})
        S = []
        for st in sts:
            S.append({"id": st["id"], "name": st["name"], "text": st["sheet"]["description"], "maxStacks": st["sheet"]["maxStacks"],
                      "category": st["sheet"]["statusCategory"], "extra": extra(st["sheet"]["description"]),
                      "durationFromActionText": sorted({l.get("durationSeconds") for l in st.get("links", []) if l.get("durationSeconds")})})
        jobs[ab] = {"id": j["id"], "role": j["role"], "parent": j["parentAbbr"], "startingLevel": j["startingLevel"],
                    "unlockQuest": j["unlockQuestId"], "limitBreakActionIds": j["limitBreakActionIds"], "actions": A, "traits": T, "statuses": S}
        tun = sum(1 for t in T if t["unparsed"])
        cov["perJob"][ab] = {"actions": len(A), "brackets": nb, "bracketsWithUnparsedBefore": nun, "bracketsWithUnparsedAfter": nunx,
                             "traits": len(T), "traitsWithUnparsedAfter": tun,
                             "potencyKnown": sum(1 for a in A for b in a["brackets"] if b["potency"] or b["heal"] or b["dot"] or b["hot"] or b["shields"])}
    tot = {k: sum(v[k] for v in cov["perJob"].values()) for k in ("actions", "brackets", "bracketsWithUnparsedBefore", "bracketsWithUnparsedAfter", "traits", "traitsWithUnparsedAfter")}
    cov["totals"] = tot
    cov["unparsedSamples"] = cov["unparsedSamples"].most_common(80)
    json.dump({"schema": "derive-skills v1", "client": "TC 2026.11.05 (7.3)", "basis": "data/jobs/generated (ActionTransient/TraitTransient/Status text + Action columns) + derive regexes; label T1",
               "jobs": jobs}, open(os.path.join(OUT, "skills.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(cov, open(os.path.join(OUT, "parse-coverage.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(tot))


if __name__ == "__main__":
    build()
