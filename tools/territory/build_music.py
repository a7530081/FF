"""Resolve the music of one TerritoryType from local TC sheets and scene markers, and convert its tracks.

    python tools/territory/build_music.py 130 [131 140 ...]       # records + conversion
    python tools/territory/build_music.py 130 --no-convert        # records only
    python tools/territory/build_music.py --coverage              # all territories -> work/map_inventory/music_coverage.csv

Writes state/conversion-cache/territories/<bg>/music/music.json (all territory rows that share the bg scene,
keyed by id) and evidence/territories/<bg>/music.json. Every field carries a basis: local-sheet / marker / assumed.
Read-only against the TC installation: sheets come from the exported EXD tables, files from single-file
AudioBridge / SceneBridge reads. Converted audio is cached under state/conversion-cache/audio/bgm/.
"""
from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "job_audit"))
from _scene_common import ASSET_BRIDGE, DOTNET, ROOT, SCENE_BRIDGE, SQPACK, TERRITORIES, EVIDENCE, bridge_env, read_json, write_json  # noqa: E402
from _music_sheets import (BGM_COLS, BGMSITUATION, EXD, fingerprint, read_sheet, read_subrow_sheet)  # noqa: E402
from build_dungeon_audio import ogg_metadata  # noqa: E402

AUDIO_BRIDGE = ROOT / "tools/audio_bridge/bin/Release/net10.0/AudioBridge.dll"
AUDIO_ROOT = ROOT / "state/conversion-cache/audio"
BGM_CACHE = AUDIO_ROOT / "bgm"
TOOL_VERSION = "territory-music/2026-12-04.1"
SLOTS = ["day", "night", "battle", "daybreak", "twilight"]
BGM_NULL_FILE = "music/ffxiv/bgm_null.scd"
INDEX_DB = ROOT / "state/assets.sqlite"
SWITCH_FIRST = 50000  # BGMSwitch row ids (TerritoryType.BGM >= 50000)


def path_hash(p: str) -> str:
    return f"{zlib.crc32(p.lower().encode()) ^ 0xffffffff:08x}"


class Ctx:
    """Sheets and lookups shared by every territory."""

    def __init__(self):
        self.tt = read_sheet(EXD, "TerritoryType")
        self.sit = read_sheet(EXD, "BGMSituation")
        self.bgm = read_sheet(EXD, "BGM")
        self.cfc = read_sheet(EXD, "ContentFinderCondition")
        self.ic = read_sheet(EXD, "InstanceContent")
        self.quest = read_sheet(EXD, "Quest", source_columns={0})
        self.switch, self.switch_cols, self.switch_sources = read_subrow_sheet(EXD, "BGMSwitch")
        self.fade_sheets = {n: read_sheet(EXD, n) for n in ("BGMFade", "BGMFadeType", "BGMScene", "BGMSystemDefine")}
        self.db = sqlite3.connect(f"file:{INDEX_DB.as_posix()}?mode=ro", uri=True)
        self._index = {}
        self.existing = self._scan_existing()
        self.sheet_sources = {s.name: s.sources for s in (self.tt, self.sit, self.bgm, self.cfc, self.ic)}
        self.sheet_sources["BGMSwitch"] = self.switch_sources
        self.cfc_by_territory = {}
        for i, r in self.cfc.rows.items():
            if r["Column53"] and r["Column0"]:
                self.cfc_by_territory.setdefault(r["Column53"], []).append(i)

    # -- existing converted audio (any prior bridge run) -------------------------------------------------
    def _scan_existing(self):
        found = {}
        for p in AUDIO_ROOT.glob("**/audio-evidence.json"):
            try:
                ev = read_json(p)
            except ValueError:
                continue
            outs = [o for o in ev.get("outputs", []) if o.get("status") == "container-decoded"]
            if len(outs) == 1:
                found[ev["nativePath"].lower()] = (p, ev, outs[0])
        return found

    def in_index(self, native: str):
        key = native.lower()
        if key not in self._index:
            row = self.db.execute("select raw_size from assets where path_hash=? limit 1", (path_hash(native),)).fetchone()
            self._index[key] = row[0] if row else None
        return self._index[key]

    # -- BGM rows ----------------------------------------------------------------------------------------
    def bgm_record(self, bgm_id: int) -> dict:
        row = self.bgm.rows.get(bgm_id)
        if row is None:
            return {"bgmId": bgm_id, "kind": "unresolved", "reason": "no BGM row", "basis": "local-sheet"}
        f = row["Column0"]
        rec = {"bgmId": bgm_id, "basis": "local-sheet", "file": f}
        if not bgm_id or not f:
            rec["kind"] = "none"
            return rec
        if f.lower() == BGM_NULL_FILE:
            rec["kind"] = "silence"          # BGM 1 = native BGM_Null asset
        else:
            rec["kind"] = "track"
        rec.update({BGM_COLS[k]: v for k, v in row.items() if k in BGM_COLS and k != "Column0"})
        size = self.in_index(f)
        rec["inIndex"] = size is not None
        rec["indexRawSize"] = size
        return rec

    def classify(self, value: int) -> dict:
        """TerritoryType.BGM / MapRangeBGM / BGMSwitch.BGM reference -> situation, switch, bgm or none."""
        if not value:
            return {"value": value, "kind": "none"}
        if value >= SWITCH_FIRST and value in self.switch:
            return {"value": value, "kind": "switch"}
        if value in self.sit.rows:
            return {"value": value, "kind": "situation"}
        if value in self.bgm.rows:
            return {"value": value, "kind": "bgm"}
        return {"value": value, "kind": "unresolved"}

    def slots(self, situation_id: int) -> dict:
        row = self.sit.rows[situation_id]
        return {s: self.bgm_record(row[f"Column{i}"]) for i, s in enumerate(SLOTS)} | {"basis": "local-sheet"}

    def resolve_ref(self, value: int, situations: dict) -> dict:
        c = self.classify(value)
        if c["kind"] == "situation":
            situations.setdefault(str(value), self.slots(value))
        elif c["kind"] == "bgm":
            c["track"] = self.bgm_record(value)
        elif c["kind"] == "switch":
            c.update(self.switch_record(value, situations))
        return c

    def switch_record(self, rid: int, situations: dict) -> dict:
        subs = self.switch[rid]
        entries = []
        for sid in sorted(subs):
            v = subs[sid]
            quest, bgm_val, define, seq = v[1], v[3], v[0], v[2]
            ref = self.classify(bgm_val)
            if ref["kind"] == "situation":
                situations.setdefault(str(bgm_val), self.slots(bgm_val))
            elif ref["kind"] == "bgm":
                ref["track"] = self.bgm_record(bgm_val)
            entries.append({"subrow": sid, "quest": quest, "questName": self.quest.rows.get(quest, {}).get("Column0"),
                            "systemDefine": define, "questSequence": seq, "bgm": ref})
        ordered = [e["quest"] for e in entries if e["quest"]]
        return {"default": entries[0], "overrides": entries[1:],
                "questIdsNonIncreasing": all(a >= b for a, b in zip(ordered, ordered[1:])),
                "basis": "local-sheet", "evaluation": "assumed: first matching override in listed order, else subrow 0"}

    # -- instance content --------------------------------------------------------------------------------
    def instances(self, territory_id: int) -> list:
        out = []
        for c in self.cfc_by_territory.get(territory_id, []):
            r = self.cfc.rows[c]
            link_type, link_id = r["Column58"], r["Column54"]
            item = {"contentFinderCondition": c, "name": r["Column0"], "linkType": link_type, "linkId": link_id,
                    "basis": "local-sheet"}
            if link_type == 1 and link_id in self.ic.rows:
                ic = self.ic.rows[link_id]
                item["instanceContent"] = link_id
                item["bgmOverride"] = self.bgm_record(ic["Column45"]) if ic["Column45"] else {"bgmId": 0, "kind": "none"}
                item["winBgm"] = self.bgm_record(ic["Column46"]) if ic["Column46"] else {"bgmId": 0, "kind": "none"}
            out.append(item)
        return out


def fade_rules(ctx: Ctx) -> dict:
    s = ctx.fade_sheets
    types = {k: dict(zip(["fadeOut", "fadeIn", "fadeInStart", "resumeFadeIn"], [v["Column0"], v["Column1"], v["Column2"], v["Column3"]]))
             for k, v in s["BGMFadeType"].rows.items()}
    scene_cols = ["EnableDisableRestart", "Resume", "EnablePassEnd", "ForceAutoReset", "IgnoreBattle"]
    return {
        "basis": "local-sheet values; field names from EXDSchema 83e965d (assumed); scene identities undecoded",
        "fadeTypes": types,
        "fadePairs": {k: {"sceneOut": v["Column0"], "sceneIn": v["Column1"], "fadeType": v["Column2"]}
                      for k, v in s["BGMFade"].rows.items() if v["Column0"] or v["Column1"] or v["Column2"]},
        "scenes": {k: {n: v[f"Column{i}"] for i, n in enumerate(scene_cols)} for k, v in s["BGMScene"].rows.items()},
        "systemDefine": {k: v["Column0"] for k, v in s["BGMSystemDefine"].rows.items()},
    }


# -- markers --------------------------------------------------------------------------------------------------
def norm_range(m: dict, source: str) -> dict:
    mat = m.get("matrix")
    inv = np.linalg.inv(np.reshape(mat, (4, 4))).reshape(16).tolist() if mat else None
    temp = m.get("effectiveTemporary") if m.get("effectiveTemporary") is not None else m.get("temporary")
    festival = m.get("festivalId", 0)
    return {"id": m["id"], "layer": m.get("layer"), "layerFile": m.get("layerFile"), "festivalId": festival,
            "temporary": bool(temp), "layerSets": m.get("layerSets"), "shape": m.get("shape"),
            "priority": m.get("priority", m.get("Priority")), "enabled": m.get("enabled"), "bgmEnabled": m.get("bgmEnabled"),
            "zoneInOnly": m.get("zoneInOnly"), "situation": m.get("situation"), "position": m.get("position"),
            "scale": (m.get("transform") or {}).get("scale"), "matrix": mat, "inverseMatrix": inv,
            "activation": "base" if not festival and not temp else "festival" if festival else "temporary",
            "basis": "marker", "markerSource": source}


def load_ranges(ctx: Ctx, bg_dir: str, bg: str, territory_id: int, work_dir: Path):
    scene = TERRITORIES / bg / "scene"
    markers = scene / "markers.json"
    ranges, used, notes = [], [], []
    done = False
    if markers.exists():
        try:
            doc = read_json(markers)
            ranges = [norm_range(m, "scene/markers.json") for m in doc["markers"]["musicRanges"]]
            used, notes, done = ["scene/markers.json"], [], True
        except (ValueError, KeyError):
            pass
    if done:
        return add_planner_ranges(ctx, bg_dir, work_dir, ranges, used, notes)
    for layer in ("planevent", "planmap", "planlive"):
        cached = scene / "layers" / f"{layer}.json"
        doc = None
        if cached.exists():
            try:
                doc = read_json(cached)
                src = f"scene/layers/{layer}.json"
            except ValueError:
                doc = None
        if doc is None or not doc.get("fullMarkers"):
            out = work_dir / "layers" / f"{layer}.json"
            if not out.exists():
                out.parent.mkdir(parents=True, exist_ok=True)
                r = subprocess.run([str(c) for c in (DOTNET, SCENE_BRIDGE, SQPACK, f"{bg_dir}/level/{layer}.lgb", out, "--full-markers")],
                                   capture_output=True, text=True, env=bridge_env(), errors="replace")
                if r.returncode not in (0, 3) or not out.exists():
                    notes.append(f"{layer}.lgb: SceneBridge exit {r.returncode}")
                    continue
            doc = read_json(out)
            src = f"music/layers/{layer}.json (SceneBridge run by build_music)"
        used.append(src)
        ranges += [norm_range(m, src) for m in doc["markers"] if m["type"] == "MapRangeBGM"]
    notes.append("bg.lgb not read (MapRangeBGM is not placed there in the scenes that have markers.json)")
    return add_planner_ranges(ctx, bg_dir, work_dir, ranges, used, notes)


def planner_variant_note(bg_dir: str, work_dir: Path) -> str:
    """135/140/141 planner.lgb use a 32-byte file header and a longer LGP1 chunk header and a different layer record.
    SceneBridge retries after patching the first two (s1f2 then parses: 0 layers) but not the layer record. This scans the
    raw bytes for layer-name strings so the note says whether a BGM layer exists; it does not parse markers."""
    import re
    raw_dir = work_dir / "layers" / "planner-raw"
    try:
        if not (raw_dir / "native-lumina.mdl").exists():
            raw_dir.mkdir(parents=True, exist_ok=True)
            subprocess.run([str(c) for c in (DOTNET, ASSET_BRIDGE, SQPACK, f"{bg_dir}/level/planner.lgb", raw_dir, "--raw")],
                           capture_output=True, text=True, env=bridge_env(), errors="replace", check=True)
        data = (raw_dir / "native-lumina.mdl").read_bytes()
    except Exception as exc:  # noqa: BLE001
        return f"; raw scan failed ({str(exc)[:60]})"
    names = sorted({m.decode() for m in re.findall(rb"(?:LVD|BGM|Planner)[A-Za-z0-9_]*", data)})
    return f"; unparsed layout variant, {len(data)} bytes, layer names {names[:8]}, 'BGM' occurrences {data.count(b'BGM')}"


def add_planner_ranges(ctx: Ctx, bg_dir: str, work_dir: Path, ranges: list, used: list, notes: list):
    """planner.lgb is a fifth layer file next to planevent/planmap/planlive. Central Shroud (148) and Middle La Noscea (134)
    keep their `BGM` layer (MapRangeBGM) there; planevent has none. SceneBridge exit 4 (parser rejection, e.g. w1f1) is
    recorded as a note. Ranges already present from the other layers (same situation and matrix) are not added twice."""
    out = work_dir / "layers" / "planner.json"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run([str(c) for c in (DOTNET, SCENE_BRIDGE, SQPACK, f"{bg_dir}/level/planner.lgb", out, "--full-markers")],
                           capture_output=True, text=True, env=bridge_env(), errors="replace")
        if r.returncode not in (0, 3) or not out.exists():
            notes.append(f"planner.lgb: SceneBridge exit {r.returncode} (not usable)" + planner_variant_note(bg_dir, work_dir))
            return ranges, used, notes
    doc = read_json(out)
    if doc.get("parseFailed"):
        notes.append("planner.lgb: parse failed (" + str(doc.get("failure"))[:80] + ")" + planner_variant_note(bg_dir, work_dir))
        return ranges, used, notes
    seen = {(r["situation"], tuple(round(x, 3) for x in (r["matrix"] or []))) for r in ranges}
    add = [norm_range(m, "music/layers/planner.json (SceneBridge run by build_music)") for m in doc["markers"] if m["type"] == "MapRangeBGM"]
    add = [r for r in add if (r["situation"], tuple(round(x, 3) for x in (r["matrix"] or []))) not in seen]
    if add:
        ranges = ranges + add
        used = used + ["music/layers/planner.json"]
        notes.append(f"{len(add)} MapRangeBGM read from planner.lgb")
    return ranges, used, notes


# -- conversion -----------------------------------------------------------------------------------------------
def convert_track(ctx: Ctx, bgm_id: int, bindings: dict) -> dict:
    cue = f"bgm.{bgm_id}"
    rec = ctx.bgm_record(bgm_id)
    native = rec["file"]
    ex = ctx.existing.get(native.lower())
    status = "reused"   # converted earlier by another tool (areas/duties/totorak) or an earlier run
    if ex is None:
        dest = BGM_CACHE / str(bgm_id)
        r = subprocess.run([str(c) for c in (DOTNET, AUDIO_BRIDGE, SQPACK, native, dest)], capture_output=True, text=True,
                           env=bridge_env(), errors="replace")
        if r.returncode != 0:
            return {"cue": cue, "status": "failed", "reason": (r.stderr or r.stdout)[-400:]}
        ev = read_json(dest / "audio-evidence.json")
        outs = [o for o in ev["outputs"] if o["status"] == "container-decoded"]
        if len(outs) != 1:
            return {"cue": cue, "status": "failed", "reason": f"{len(outs)} decoded sections"}
        ex = (dest / "audio-evidence.json", ev, outs[0])
        ctx.existing[native.lower()] = ex
        status = "converted"
    _, ev, out = ex
    if status == "reused" and "/audio/bgm/" in Path(out["output"]).as_posix():
        status = "cached"   # converted by an earlier build_music run
    path = Path(out["output"])
    if not path.exists():
        return {"cue": cue, "status": "failed", "reason": "output missing " + str(path)}
    import hashlib
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if sha != out["sha256"]:
        return {"cue": cue, "status": "failed", "reason": "output hash differs from evidence"}
    # The project is reachable through two roots (D:/Download/remake and a same-content path under the TC folder);
    # bridge evidence may name either. Keep the project-relative part.
    posix = path.as_posix()
    rel = posix.split("/remake/", 1)[1] if "/remake/state/" in posix else posix
    if not (ROOT / rel).exists():
        return {"cue": cue, "status": "failed", "reason": "output not under project root: " + posix}
    binding = {"bgmId": bgm_id, "nativePath": native, "bgmRow": {k: rec[k] for k in BGM_COLS.values() if k in rec},
               "available": True, "output": rel, "sourceSha256": ev["sourceSha256"], "sha256": sha,
               "audio": ogg_metadata(path)}
    bindings[cue] = binding
    return {"cue": cue, "status": status, "nativePath": native, "sourceSha256": ev["sourceSha256"], "outputSha256": sha,
            "output": rel, "loop": binding["audio"]["loop"], "durationSeconds": binding["audio"]["durationSeconds"]}


def load_bindings() -> dict:
    p = BGM_CACHE / "music-bindings.json"
    return read_json(p).get("cues", {}) if p.exists() else {}


def save_bindings(cues: dict):
    write_json(BGM_CACHE / "music-bindings.json", {"toolVersion": TOOL_VERSION, "cues": dict(sorted(cues.items(), key=lambda kv: int(kv[0].split('.')[1])))}, indent=1)


def needed_tracks(rec: dict, include_festival: bool = False) -> set:
    """Tracks the territory plays all year: base reference, instance overrides, non-festival ranges."""
    ids = set()

    def walk(node):
        if isinstance(node, dict):
            if node.get("kind") == "track" and node.get("inIndex"):
                ids.add(node["bgmId"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(rec["base"])
    walk(rec["instances"])
    sit = rec["situations"]
    if rec["base"].get("kind") == "situation" and str(rec["base"].get("value")) in sit:
        walk(sit[str(rec["base"]["value"])])   # base situation's day/night/battle slots (2026-12-04 gap: only ranges were walked)
    for r in rec.get("ranges", []):
        if (include_festival or r["activation"] == "base") and str(r["situation"]) in sit:
            walk(sit[str(r["situation"])])
    return ids


# -- one territory ----------------------------------------------------------------------------------------------
def build(ctx: Ctx, tid: int, convert: bool, include_festival: bool = False) -> tuple[str, dict]:
    row = ctx.tt.rows.get(tid)
    if not row or not row["Column1"]:
        raise SystemExit(f"TerritoryType {tid} has no row/bg")
    bg_dir = "bg/" + row["Column1"].split("/level/")[0]
    bg = bg_dir.rsplit("/", 1)[1]
    work_dir = TERRITORIES / bg / "music"
    situations: dict = {}
    base_ref = ctx.resolve_ref(row["Column12"], situations)
    base_ref["basis"] = "local-sheet (TerritoryType.Column12 = source column 19)"
    rec = {"territoryType": tid, "name": row["Column0"], "bg": bg_dir, "base": base_ref}
    rec["instances"] = ctx.instances(tid)
    ranges, source, notes = load_ranges(ctx, bg_dir, bg, tid, work_dir)
    for r in ranges:
        sid = r["situation"]
        c = ctx.classify(sid) if sid else {"kind": "none"}
        r["situationKind"] = c["kind"]
        if c["kind"] == "situation":
            situations.setdefault(str(sid), ctx.slots(sid))
    rec["ranges"] = ranges
    rec["rangeSource"] = source
    rec["rangeNotes"] = notes
    base = [r for r in ranges if r["activation"] == "base"]
    rec["rangeSummary"] = {"total": len(ranges), "base": len(base), "festival": sum(r["activation"] == "festival" for r in ranges),
                           "temporary": sum(r["activation"] == "temporary" for r in ranges),
                           "baseSituations": sorted({r["situation"] for r in base}),
                           "festivalSituations": sorted({r["situation"] for r in ranges if r["activation"] != "base"})}
    rec["situations"] = situations
    rec["fadeRules"] = "see fadeRules in this file (shared by every territory)"
    rec["conversion"] = []
    if convert:
        cues = load_bindings()
        for bid in sorted(needed_tracks(rec, include_festival)):
            res = convert_track(ctx, bid, cues)
            rec["conversion"].append(res)
        save_bindings(cues)
        # annotate converted state onto every track record
        def annotate(node):
            if isinstance(node, dict):
                if node.get("kind") == "track" and f"bgm.{node['bgmId']}" in cues:
                    node["converted"] = {"cue": f"bgm.{node['bgmId']}", "output": cues[f"bgm.{node['bgmId']}"]["output"],
                                         "sha256": cues[f"bgm.{node['bgmId']}"]["sha256"]}
                for v in node.values():
                    annotate(v)
            elif isinstance(node, list):
                for v in node:
                    annotate(v)
        annotate(rec)
    return bg, rec


def write_outputs(ctx: Ctx, bg: str, rec: dict):
    for path in (TERRITORIES / bg / "music" / "music.json", EVIDENCE / bg / "music.json"):
        doc = read_json(path) if path.exists() else {}
        doc.update({"toolVersion": TOOL_VERSION, "bg": rec["bg"]})
        doc.setdefault("territories", {})[str(rec["territoryType"])] = rec
        doc["fadeRules"] = fade_rules(ctx)
        doc["sources"] = {k: v for k, v in ctx.sheet_sources.items()}
        doc["basisLegend"] = {"local-sheet": "decoded from exported TC EXD rows", "marker": "read from the scene LGB through SceneBridge",
                              "assumed": "interpretation not proven by local data; see docs/territory-music.md"}
        write_json(path, doc, indent=1)


# -- coverage -------------------------------------------------------------------------------------------------
def coverage(ctx: Ctx):
    place = {}
    p = ROOT / "work/map_inventory/territories.csv"
    if p.exists():
        with open(p, encoding="utf-8-sig", newline="") as f:
            place = {int(r["territory_id"]): r for r in csv.DictReader(f)}
    rows, tally = [], {}
    for tid in sorted(ctx.tt.rows):
        r = ctx.tt.rows[tid]
        if not r["Column0"] or not r["Column1"]:
            continue
        sits: dict = {}
        ref = ctx.resolve_ref(r["Column12"], sits)
        slots = {}
        kind = ref["kind"]
        extra = ""
        if kind == "situation":
            slots = sits[str(ref["value"])]
        elif kind == "bgm":
            slots = {"day": ref["track"], "night": ref["track"]}
        elif kind == "switch":
            d = ref["default"]["bgm"]
            extra = f"switch default subrow, {len(ref['overrides'])} quest overrides"
            if d["kind"] == "situation":
                slots = sits[str(d["value"])]
            elif d["kind"] == "bgm":
                slots = {"day": d["track"], "night": d["track"]}
        insts = ctx.instances(tid)
        ic = [i for i in insts if "instanceContent" in i]
        ov = next((i["bgmOverride"] for i in ic if i["bgmOverride"].get("kind") == "track"), None)
        win = next((i["winBgm"] for i in ic if i["winBgm"].get("kind") == "track"), None)

        def cell(slot):
            t = slots.get(slot)
            if not t:
                return ""
            return f"{t['bgmId']}:{t.get('file', '').replace('music/ffxiv/', '').replace('.scd', '')}"
        tracks = [slots[s] for s in ("day", "night", "battle") if s in slots and isinstance(slots[s], dict)]
        real = [t for t in tracks if t.get("kind") == "track"]
        missing = [t for t in real if not t.get("inIndex")]
        daynight_real = all(slots.get(s, {}).get("kind") == "track" for s in ("day", "night")) if slots else False
        battle_real = slots.get("battle", {}).get("kind") == "track" if slots else False
        if ov:
            status = "instance-override" + ("" if ov.get("inIndex") else "-missing-file")
        elif kind == "none":
            status = "no-music-reference"
        elif missing:
            status = "file-missing-from-index"
        elif daynight_real and (battle_real or kind == "bgm"):
            status = "fixed-complete"
        elif daynight_real:
            status = "fixed-no-battle"
        elif real:
            status = "partial-silence-slots"
        else:
            status = "unresolved"
            if kind in ("situation", "switch"):
                status = "silent-base-duty-no-override (script music)" if ic else "silent-base (needs ranges)"
        # alt: the base is silent but another source exists
        alt = ""
        if ov and not daynight_real:
            alt = f"InstanceContent {ic[0]['instanceContent']} BGM {ov['bgmId']} {ov.get('file', '')}"
        if kind == "switch":
            alt = (alt + "; " if alt else "") + extra
        rows.append({
            "territory_id": tid, "name": r["Column0"], "place_name": place.get(tid, {}).get("place_name", ""),
            "category": place.get(tid, {}).get("category", ""), "bg": r["Column1"].split("/level/")[0].rsplit("/", 1)[-1],
            "bgm_field": r["Column12"], "ref_kind": kind,
            "day": cell("day"), "night": cell("night"), "battle": cell("battle"), "daybreak": cell("daybreak"), "twilight": cell("twilight"),
            "real_tracks": len(real), "all_real_in_index": (not missing) if real else "",
            "silent_slots": ";".join(s for s in ("day", "night", "battle") if s in slots and slots[s].get("kind") in ("silence", "none")),
            "instance_content": ";".join(str(i["instanceContent"]) for i in ic),
            "instance_bgm": f"{ov['bgmId']}:{ov.get('file', '')}" if ov else "", "instance_bgm_in_index": ov.get("inIndex", "") if ov else "",
            "instance_win_bgm": f"{win['bgmId']}:{win.get('file', '')}" if win else "",
            "alt_source": alt, "status": status})
        tally[status] = tally.get(status, 0) + 1
    out = ROOT / "work/map_inventory/music_coverage.csv"
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    kinds = {}
    for x in rows:
        kinds[x["ref_kind"]] = kinds.get(x["ref_kind"], 0) + 1
    print(json.dumps({"rows": len(rows), "status": dict(sorted(tally.items(), key=lambda kv: -kv[1])), "refKind": kinds}, ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("territory", nargs="*", type=int)
    ap.add_argument("--no-convert", action="store_true")
    ap.add_argument("--include-festival", action="store_true", help="also convert festival-only range situations")
    ap.add_argument("--coverage", action="store_true")
    a = ap.parse_args()
    ctx = Ctx()
    if a.coverage:
        coverage(ctx)
        return
    if not a.territory:
        ap.error("territory id or --coverage required")
    for tid in a.territory:
        bg, rec = build(ctx, tid, not a.no_convert, a.include_festival)
        write_outputs(ctx, bg, rec)
        conv = {}
        for c in rec["conversion"]:
            conv[c["status"]] = conv.get(c["status"], 0) + 1
        print(tid, bg, rec["base"]["kind"], rec["base"].get("value"), "ranges", rec["rangeSummary"]["total"],
              "base", rec["rangeSummary"]["base"], "conversion", conv)


if __name__ == "__main__":
    main()
