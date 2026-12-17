"""Shared offline guard for the same frozen inputs as DutyHealthModel.

The digest covers only reviewed numerical and provenance fields. It is a
review tripwire, not a credential. Changing the candidate, activating it or
recalibrating requires a fresh review, even if the rounded HP stays identical.
"""
from hashlib import sha256
import json
from statistics import median
from urllib.parse import urlsplit

MODEL = "arr-light-final-l2-v1"
REVIEWED = {"d2d91faa88d20181522f762b9779b51c710ce2287e060aa830206bd2d4127993"}
TARGET = "model role cfc territory instance base name level sync hp status historicalHp historicalUrl reworkUrl"
SAMPLE = "territory instance base name level sync hp source publisher"


def held_sites(profile, territory=None):
    """A hold applies to the placement, independently of the proposed body or source."""
    held = set()
    rows = profile.get("heldRows", [])
    if not isinstance(rows, list):
        raise ValueError("invalid heldRows")
    for row in rows:
        zone = row["territory"]
        if type(zone) is not int or not 0 < zone < 2**31:
            raise ValueError("invalid held territory")
        if territory is not None and zone != territory:
            continue
        site = row["instance"]
        if type(site) is not int or not 0 < site < 2**63 or (zone, site) in held:
            raise ValueError(f"invalid or duplicate held placement {zone}/{site}")
        held.add((zone, site))
    return held


def unheld_rows(profile, key, territory=None):
    """Validate one source as a unit. A damaged optional source must not remove its peers."""
    blocked = held_sites(profile, territory)
    rows = profile[key] if key == "rows" else profile.get(key, [])
    if not isinstance(rows, list):
        raise ValueError(f"invalid {key}")
    selected = []
    for row in rows:
        zone = row["territory"]
        if type(zone) is not int or not 0 < zone < 2**31:
            raise ValueError("invalid territory")
        if territory is not None and zone != territory:
            continue
        site = row["instance"]
        if type(site) is not int or not 0 < site < 2**63:
            raise ValueError("invalid placement")
        if (zone, site) in blocked:
            raise ValueError(f"held placement {zone}/{site} in {key}")
        selected.append(row)
    return selected


def _line(row, fields):
    values = []
    for key in fields.split():
        value = row[key]
        if key in {"model", "role", "status", "historicalUrl", "reworkUrl", "source", "publisher"}:
            if type(value) is not str or not value or not value.isascii() or any(c in value for c in "|\r\n"):
                raise ValueError("invalid model label")
        elif type(value) is not int or value <= 0:
            raise ValueError("invalid model number")
        values.append(str(value))
    return "|".join(values)


def eligible(profile, row):
    if row["model"] != MODEL or row["role"] != "final" or "source" in row or "phase" in row:
        raise ValueError("unreviewed model, phase or class")
    model = profile["models"][MODEL]
    if (not model["basis"].strip() or
        (model["fit"], model["dutyClass"], model["players"], model["parties"], model["role"]) !=
            ("median-hp-per-level-squared", "dungeon", 4, 1, "final")):
        raise ValueError("unreviewed duty class")
    data = model["calibration"]
    lines = [_line(row, TARGET), *(_line(x, SAMPLE) for x in data)]
    if sha256("\n".join(lines).encode("ascii")).hexdigest() not in REVIEWED:
        raise ValueError("estimate or evidence changed after review")
    if model["trainingDuties"] != sorted({x["territory"] for x in data}):
        raise ValueError("training duties")
    for sample in data:
        if sample["publisher"] == "layout":
            continue
        matching = [x for x in profile["rows"] if
                    (x["territory"], x["instance"]) == (sample["territory"], sample["instance"])]
        source = urlsplit(profile["sources"][sample["source"]]["url"])
        if (len(matching) != 1 or matching[0]["role"] != "final" or
                any(matching[0][k] != sample[k] for k in ("level","base","name","hp","source")) or
                source.scheme != "https" or source.hostname != sample["publisher"]):
            raise ValueError("calibration drift")
    predicted = round(median(x["hp"] / x["level"] ** 2 for x in data) * row["level"] ** 2)
    if predicted != row["hp"]:
        raise ValueError("stale prediction")
    return row["status"] == "approved" and abs(row["hp"] / row["historicalHp"] - 1) <= .30


def behavior(point):
    # Keep all raw AI, layer, spawn, aggro, path, link and quality fields.
    # Exclude placement metadata and the derived pack ID only.
    raw = {k: v for k, v in point.items()
           if k not in {"position", "rotationRad", "sourceRow", "instanceId", "x_arr"}}
    extra = {k: v for k, v in point.get("x_arr", {}).items() if k != "packId"}
    if extra:
        raw["x_arr"] = extra
    return raw


def variant_inputs(row, dataset, layout):
    """Validate the exact, same-variant layout proposal without estimated donors."""
    if (layout.get("schema") != "e25a/placement-hp/1" or
            layout.get("rule") != "original-front-duty-placement-hp-v1" or
            layout.get("mismatchedLayouts") != [] or
            not layout["territory"] == dataset["territory"]["territoryType"] == row["territory"]):
        raise ValueError("unverified layout")
    donors = row["donorInstances"]
    if (not isinstance(donors,list) or
            any(type(x) is not int or x<=0 for x in (*donors,*(row[k] for k in
                ("territory","instance","name","base","level","hp")))) or
            len(set(donors)) != len(donors) or row["instance"] in donors):
        raise ValueError("invalid variant identity")
    seen, peers = set(), {}
    for g in dataset["ambient"]:
        for p in g["points"]:
            site=p["instanceId"]
            if type(site) is not int or site <= 0 or site in seen:
                raise ValueError("duplicate layout placement")
            seen.add(site)
            if (g["bnpcBase"]["value"],g["bnpcName"]["id"]["value"],p["level"]) != (
                    row["base"],row["name"],row["level"]):
                continue
            pack = p["x_arr"]["packId"]
            if not isinstance(pack,str) or not pack or pack.strip()!=pack:
                raise ValueError("invalid pack ID")
            if site==row["instance"] and any(x["level"]==row["level"] for x in (g["hp"]["value"] or [])):
                raise ValueError("already observed")
            peers[site] = pack, json.dumps(behavior(p),sort_keys=True)
    pack, signature = peers[row["instance"]]
    found, distinct, assigned = set(), set(), set()
    for key,hp in layout["hp"].items():
        source=int(key)
        if (source not in seen or source in assigned or source==row["instance"] or
                type(hp) is not int or hp<=0):
            raise ValueError("invalid layout donor")
        assigned.add(source)
        if source not in peers:
            continue
        other, raw=peers[source]
        if other==pack or raw!=signature:
            continue
        if hp!=row["hp"]:
            raise ValueError("conflicting donor")
        distinct.add(other)
        found.add(source)
    if len(distinct)<3 or set(donors)!=found:
        raise ValueError("unresolved variant")
    return row["hp"]
