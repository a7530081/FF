"""Checker for data/original-client/encounters/e28-x2-d2 (inert encounter data of the 2.x late dungeons and trials).

  python -I -B -X utf8 check_enc_x2_d2.py [--data DIR] [--repo REPO] [--no-sheets] [--selftest]

REPO (or env E28_REPO) holds tools/job_audit and the TC sheets path is E28_TABLES (default the owner's install extract). --no-sheets = structure only.
Exit 0 = no issues. Reads only; never writes.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CFCS = [26, 28, 29, 30, 63, 64, 65, 67, 68, 73, 74, 75, 76, 78, 80, 81, 82, 85]


def load(path):
    raw = Path(path).read_bytes()
    return raw, json.loads(raw.decode("utf-8"))


def check_doc(cfc, doc, sheets, issues):
    def bad(msg):
        issues.append(f"{cfc}: {msg}")
    x = doc.get("x_d2") or {}
    for k in ("enabled", "registered", "runtimeReady"):
        if doc.get(k) is not False:
            bad(f"{k} must be false (inert)")
    if doc["duty"]["cfc"] != cfc:
        bad("cfc differs from file name")
    if "改編" not in (x.get("fallbackPolicy") or {}).get("label", ""):
        bad("fallback policy lacks the 改編 label")
    c = x.get("counts", {})
    for key, val in (("bosses", len(x.get("bosses", []))), ("abilities", len(x.get("abilities", []))),
                     ("timelineEntries", len(x.get("timeline", {}).get("entries", []))), ("ambientGroups", len(doc.get("ambient", []))),
                     ("trashPacks", len(x.get("trashPacks", []))), ("adds", len(x.get("adds", []))), ("lootFights", len(x.get("loot", {}).get("fights", [])))):
        if c.get(key) != val:
            bad(f"counts.{key} {c.get(key)} != {val}")
    if not x.get("bosses"):
        bad("no boss entry")
    finals = [b for b in x.get("bosses", []) if b["role"] == "final"]
    win = x.get("winCondition", {})
    if [b["bnpcName"] for b in finals] != win.get("finalBnpcNames"):
        bad("winCondition.finalBnpcNames differs from the boss roles")
    if "OPEN" not in str(win.get("deathToClearTrigger", "")):
        bad("deathToClearTrigger must stay OPEN (no source)")
    for b in x.get("bosses", []):
        if b["hp"]["value"] is not None and b["hp"]["tier"] == "OPEN":
            bad(f"boss {b['bnpcName']}: hp value with tier OPEN")
        if b["hp"]["value"] is None and b["hp"]["tier"] != "OPEN":
            bad(f"boss {b['bnpcName']}: hp null must be tier OPEN")
        fb = b.get("fallback") or {}
        if not str(fb.get("label", "")).startswith("改編") or fb.get("autoAttackActionId") != 870:
            bad(f"boss {b['bnpcName']}: missing 改編 fallback / auto attack")
        if "implementation_choice" not in str(fb.get("intervalTier", "")):
            bad(f"boss {b['bnpcName']}: fallback interval not labelled implementation_choice")
        if b["bnpcName"] is None and len(b.get("nameCandidates", [])) < 2:
            bad("boss without a name row must list its candidates")
        for i in b.get("abilityRefs", []):
            if not (0 <= i < len(x["abilities"])) or x["abilities"][i]["ownerBnpcName"] != b["bnpcName"]:
                bad(f"boss {b['bnpcName']}: abilityRefs index {i} wrong")
    for i, a in enumerate(x.get("abilities", [])):
        ev = a.get("evidence", {})
        if not ev.get("source", {}).get("url") or "REF" not in ev.get("tier", ""):
            bad(f"ability {i}: evidence url/tier missing")
        if a["ownerBnpcName"] is not None and not a.get("ownerRule"):
            bad(f"ability {i}: owner without a rule")
    for i, e in enumerate(x.get("timeline", {}).get("entries", [])):
        if not e.get("path") or not e.get("line"):
            bad(f"timeline entry {i}: source path/line missing")
    if x.get("timeline", {}).get("entries") and "REF" not in x["timeline"]["tier"]:
        bad("timeline tier not REF")
    for g in doc.get("ambient", []):
        if g["bnpcName"]["id"]["tier"] != "INFERRED" or g["bnpcBase"]["tier"] != "legacy_layout_candidate":
            bad(f"{g['groupKey']}: tier labels")
        if g["count"] != len(g["points"]) or not g["points"]:
            bad(f"{g['groupKey']}: count/points")
        for p in g["points"]:
            if len(p["position"]) != 3 or "aggroRaw" not in p or "instanceId" not in p:
                bad(f"{g['groupKey']}: point shape")
    for f in x.get("loot", {}).get("fights", []):
        for it in f["items"]:
            if not it.get("itemId") or not it.get("tcName"):
                bad(f"loot fight {f['fightIndex']}: item without id/name")
    if sheets:
        bnn, act = sheets
        for b in x.get("bosses", []):
            if b["bnpcName"] and (bnn.get(b["bnpcName"]) or {}).get("Column0") != b["tcName"]:
                bad(f"boss {b['bnpcName']}: tcName not verbatim from BNpcName")
            for cand in b.get("nameCandidates", []):
                if (bnn.get(cand["row"]) or {}).get("Column0") != cand["tcName"]:
                    bad(f"candidate {cand['row']}: tcName not verbatim")
        for g in doc.get("ambient", []):
            if (bnn.get(g["bnpcName"]["id"]["value"]) or {}).get("Column0") != g["bnpcName"]["tcName"]["value"]:
                bad(f"{g['groupKey']}: name not verbatim")
        for o in x.get("adds", []):
            if (bnn.get(o["bnpcName"]) or {}).get("Column0") != o["tcName"]:
                bad(f"add {o['bnpcName']}: name not verbatim")
        for i, a in enumerate(x.get("abilities", [])):
            t = a["tcAction"]
            row = act.get(t["actionId"])
            if bool(row) != t["tcRow"]:
                bad(f"ability {i}: tcRow flag")
            elif row and ((row["Name"] or None) != t["tcName"] or row["Cast100ms"] / 10 != t["castSec"] or row["CastType"] != t["castType"]):
                bad(f"ability {i}: Action row {t['actionId']} differs from the sheet")


def run(data, repo, no_sheets, mutate=None):
    issues = []
    sheets = None
    if not no_sheets:
        sys.path.insert(0, str(repo / "tools/job_audit"))
        from local_excel import read_sheet
        tables = Path(os.environ.get("E28_TABLES") or (Path(__file__).resolve().parents[3].parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd"))
        sheets = (read_sheet(tables, "BNpcName").rows, read_sheet(tables, "Action", repo / "tools/job_audit/schemas").rows)
    idx_raw, idx = load(data / "index.json")
    if [f["cfc"] for f in idx["files"]] != CFCS:
        issues.append("index: file list differs from the lane scope")
    for f in idx["files"]:
        raw, doc = load(data / f["file"])
        if mutate:
            doc = mutate(f["cfc"], copy.deepcopy(doc))
        elif hashlib.sha256(raw).hexdigest() != f["sha256"]:
            issues.append(f"{f['cfc']}: sha256 differs from index")
        if raw.startswith(b"\xef\xbb\xbf") or b"\r" in raw:
            issues.append(f"{f['cfc']}: BOM or CR")
        check_doc(f["cfc"], doc, sheets, issues)
    return issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(HERE.parents[2] / "data/original-client/encounters/e28-x2-d2"))
    ap.add_argument("--repo", default=os.environ.get("E28_REPO") or str(HERE.parents[2]))
    ap.add_argument("--no-sheets", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    data, repo = Path(a.data), Path(a.repo)
    issues = run(data, repo, a.no_sheets)
    print(f"issues: {len(issues)}")
    for i in issues[:40]:
        print(" ", i)
    rc = 1 if issues else 0
    if a.selftest:
        def m_flag(c, d): d["registered"] = True; return d
        def m_name(c, d): d["x_d2"]["bosses"][0]["tcName"] = (d["x_d2"]["bosses"][0]["tcName"] or "") + "X"; return d
        def m_hp(c, d): d["x_d2"]["bosses"][0]["hp"]["value"] = 1000; return d
        def m_fb(c, d): d["x_d2"]["bosses"][0]["fallback"]["label"] = "original"; return d
        def m_trig(c, d): d["x_d2"]["winCondition"]["deathToClearTrigger"] = "boss death clears"; return d
        def m_count(c, d): d["x_d2"]["counts"]["bosses"] += 1; return d
        def m_loot(c, d):
            for f in d["x_d2"]["loot"]["fights"]:
                for it in f["items"]:
                    it["tcName"] = None; return d
            d["x_d2"]["bosses"][0]["role"] = "final"; return d
        for name, m in (("registered", m_flag), ("name", m_name), ("hp", m_hp), ("fallback", m_fb), ("trigger", m_trig), ("count", m_count), ("loot", m_loot)):
            got = run(data, repo, a.no_sheets or name in ("name",) and False, mutate=m)
            caught = len(got) > 0
            print(f"selftest {name}: {'caught' if caught else 'MISSED'}")
            if not caught:
                rc = 1
    sys.exit(rc)


if __name__ == "__main__":
    main()
