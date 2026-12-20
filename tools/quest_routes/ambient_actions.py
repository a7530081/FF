"""Join reviewed expansion field placements with R10 effects and the TC Action sheet.

The observed action IDs are historical evidence, not AI, potency or rotation
data. Only supported attack profiles are emitted. Units match MonsterSkills:
seconds, metres (before any caster hitbox), and degrees. No files are written.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXD = ROOT.parent / "素材提取/named_tables/exd"
REF = ROOT.parent / "FFXIV_TW73_R10_2026-12-10/modules/enemies/data"
AUDIT = ROOT / "tools/job_audit"
sys.path.insert(0, str(AUDIT))
try:
    from local_excel import read_sheet  # Handles the 70-column TC Action layout.
finally:
    sys.path.pop(0)

# Closed review list. AttackType alone cannot distinguish damage from statuses.
# TC name and aim matter: 38769 is a rear cone, 38751 has a ground target,
# 27689 is party-only and the unnamed 100 m action 36403 is not a melee auto.
# CastType 10/12 have no matching geometry in the field skill loader.
# 39722 has a fan but does not require facing its target. Direction is unresolved.
DIRECT = {870: "攻擊", 871: "攻擊", 872: "攻擊", 966: "火焰", 25908: "鋒刃喙",
          26800: "刺槍撞擊", 26802: "純正暴雪", 38767: "恐角", 38771: "狂野喧囂"}
CIRCLES = {24964: "汽油彈", 39058: "怒踏", 39714: "輪軸迴旋"}
FRONT = {38766: "烈焰吐息", 38768: "第三腿前掃"}
REVIEWED = DIRECT | CIRCLES | FRONT


def _rows(table):
    with gzip.open(REF / f"{table}.jsonl.gz", "rt", encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def _contexts(zones, observations):
    accepted = {(int(z), b, n) for z, pairs in zones.items() for b, n in pairs}
    contexts, seen = {}, set()
    for row in _rows("action_contexts"):
        key = row["context_id"]
        if key in seen:
            raise ValueError("duplicate R10 context")
        seen.add(key)
        c = row["context"]
        z, b, n, lv = (c[k] for k in ("territory_id", "bnpc_base_id", "bnpc_name_id", "level"))
        if not all(type(i) is int and i > 0 for i in (z, b, n, lv)):
            continue
        if (z, b, n) not in accepted:
            continue
        placement = observations.get(z, {}).get((b, n))
        if placement and lv in placement[1]:
            contexts[key] = (z, b, n, lv)
    return contexts


def _sheets():
    for sheet, digest in (
        ("Action", "94c1bd096ec5d747e376d86a8a6c860428555a4811423e2379a0563a5855f80d"),
        ("Omen", "3725f8b77c52a863cee0bda4ad11af9028de6c65007ca5aa69d792dfc8646c5d"),
    ):
        if hashlib.sha256((EXD / f"{sheet}.exh").read_bytes()).hexdigest() != digest:
            raise ValueError(f"review changed TC {sheet} layout")
    actions = read_sheet(EXD, "Action", AUDIT / "schemas", row_ids=set(REVIEWED)).rows
    ids = {a["Omen"] for a in actions.values() if a["Omen"]}
    omens = read_sheet(EXD, "Omen", row_ids=ids).rows
    if actions.keys() != REVIEWED.keys() or omens.keys() != ids:
        raise ValueError("incomplete TC field action or omen rows")
    return actions, {k: v["Column0"] for k, v in omens.items()}


def _profile(aid, a, omens):
    if (aid not in REVIEWED or a["Name"] != REVIEWED[aid] or
            a["ActionCategory"] not in (1, 2, 3) or a["AttackType"] not in (1, 2, 3, 5) or
            a["ActionTimelineHit"] not in (1875, 1903) or
            any(a[k] for k in ("IsPlayerAction", "IsPvP", "CanTargetAlly", "CanTargetParty",
                               "CanTargetAlliance", "TargetArea", "StatusGainSelf", "ActionProcStatus",
                               "AffectsPosition", "ExtraCastTime100ms", "OmenAlt", "XAxisModifier"))):
        return None
    cast, recast = a["Cast100ms"] / 10, a["Recast100ms"] / 10
    raw, effect, angle = a["Range"], a["EffectRange"], 70
    auto = a["ActionCategory"] == 1
    if auto != (aid in (870, 871, 872)) or (auto and (cast or recast)):
        return None
    if aid in DIRECT:
        if (a["CastType"] != 1 or not a["CanTargetHostile"] or a["CanTargetSelf"] or
                not 0 < raw <= 50 or effect or a["Omen"]):
            return None
        shape, origin, radius = "single", "target", max(3, raw)
    else:
        if (not a["CanTargetSelf"] or a["CanTargetHostile"] or raw or not 0 < effect <= 60
                or cast <= 0):
            return None
        origin, radius = "self", effect
        omen = omens.get(a["Omen"], "")
        if aid in CIRCLES and a["CastType"] == 2 and omen == "er_general_1f":
            shape = "circle"
        elif aid in FRONT and a["CastType"] == 13 and a["NeedToFaceTarget"]:
            fan = re.fullmatch(r"er_gl_fan(\d{3})_1bf", omen)
            if not fan or not 0 < int(fan[1]) <= 180:
                return None
            shape, angle = "cone", int(fan[1])
        else:
            return None
    return dict(actionId=aid, isAuto=auto, cast=cast, recast=recast, shape=shape,
                radius=radius, angle=angle, range=raw, origin=origin)


def _effect(d, profile):
    relation = "self" if profile["origin"] == "self" else "player_without_enmity_rank"
    if d["target_relation"] != relation:
        return False
    if not profile["cast"]:
        return d["anchor_kind"] == "effect" and d["outcome"] == "effect_without_observed_start"
    # R10 advertises starts 0.3 s short of TC Action. Emit the sheet value.
    seconds = d.get("advertised_cast_seconds")
    return (d["anchor_kind"] == "cast_start" and d["outcome"] == "cast_effect_pair" and
            type(seconds) in (int, float) and abs(seconds + 0.3 - profile["cast"]) < 0.01)


def build(zones=None, observations=None):
    """Use ambient_expansion.build's in-memory zones and observed groups if supplied."""
    if zones is None:
        zones = json.loads((ROOT / "data/original-client/ambient-expansion.json").read_bytes())["zones"]
    if observations is None:
        directory = str(Path(__file__).resolve().parent)
        if directory not in sys.path:
            sys.path.insert(0, directory)
        from ambient_expansion import observations as read_observations
        observations = read_observations()
    contexts = _contexts(zones, observations)
    if not contexts:
        return []
    actions, omens = _sheets()
    profiles = {i: _profile(i, a, omens) for i, a in actions.items()}
    hits, seen = defaultdict(Counter), set()
    for d in _rows("normalized_action_decisions"):
        key = contexts.get(d["context_id"])
        if key is None:
            continue
        aid = d["action_id"]
        profile = profiles.get(aid) if type(aid) is int else None
        if profile and _effect(d, profile):
            if d["decision_id"] in seen:
                raise ValueError("duplicate R10 field decision")
            seen.add(d["decision_id"])
            hits[key][aid] += 1
    result = []
    for (zone, base, name, level), counts in sorted(hits.items()):
        order = sorted(counts, key=lambda i: (not profiles[i]["isAuto"], i))
        if sum(profiles[i]["isAuto"] for i in order) > 1:
            raise ValueError(f"ambiguous auto-attack for {zone}/{base}/{name}/{level}")
        result.append(dict(zone=zone, baseId=base, nameId=name, level=level,
                           actions=[dict(profiles[i], observed=counts[i]) for i in order]))
    return result
