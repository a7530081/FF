"""E27 lane doh-LTW (皮革師 / Leatherworker, ClassJob 12, CraftType 4): shared readers. ENGINEERING DATA ONLY, nothing here ran in a client.

Reads (read-only): the repo data (data/story/jobquests/LTW.json, data/story/quests, data/story/scenes, data/original-client/*) and, for the sheet
facts, the installed TC tables (named_tables/exd, EXH SHA-256 compared with the R10 schema header hash) through tools/job_audit/local_excel.py.
Python: venv python with -I -B -X utf8. Env: E27_LTW_ROOT (repo root), E27_LTW_REG_DIR (folder of register.json, default <repo>/data/original-client/quests/e27-doh-LTW), E27_FFXIV_ROOT (install folder, default <repo>/../FINAL FANTASY XIV TC).
Writes nothing by itself.
"""
from __future__ import annotations
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(os.environ.get("E27_LTW_ROOT") or Path(__file__).resolve().parents[2])
FFXIV = Path(os.environ.get("E27_FFXIV_ROOT") or (ROOT.parent / "FINAL FANTASY XIV TC"))
EXD = FFXIV / "素材提取" / "named_tables" / "exd"
SCHEMA = FFXIV / "FFXIV_TW73_R10_2026-12-10" / "legacy" / "r6" / "catalog" / "schema"
REG_DIR = Path(os.environ.get("E27_LTW_REG_DIR") or (ROOT / "data/original-client/quests/e27-doh-LTW"))
CLASSJOB = 12
CRAFTTYPE = 4
GENRE = 167
CHAIN_IDS_LE50 = [65641, 65745, 65642, 65671, 65672, 65673, 65587, 65597, 65599, 65600, 65601, 65602]
GUILD_JOIN_QUEST = 65724


def jload(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def sheets_available() -> bool:
    return (EXD / "Recipe.exh").exists() and (SCHEMA / "Recipe.json").exists() and (ROOT / "tools/job_audit/local_excel.py").exists()


def _table(name: str, keys=None, ids=None):
    sys.path.insert(0, str(ROOT / "tools" / "job_audit"))
    from local_excel import read_sheet  # noqa: E402
    layout = json.loads((SCHEMA / (name + ".json")).read_bytes())
    header = hashlib.sha256((EXD / (name + ".exh")).read_bytes()).hexdigest()
    if header != layout["header_sha256"]:
        raise ValueError("EXH differs from the R10 schema header: " + name)
    fields = {f["name"]: f for f in layout["fields"] if keys is None or f["name"] in keys}
    if keys is not None and set(keys) - fields.keys():
        raise ValueError((name, set(keys) - fields.keys()))
    sheet = read_sheet(EXD, name, row_ids=ids, source_columns={f["original_index"] for f in fields.values()})
    physical = {c["sourceColumn"]: c for c in sheet.columns}
    mapping = {}
    for key, f in fields.items():
        c = physical[f["original_index"]]
        if (c["offset"], c["type"]) != (f["original_offset"], f["original_type_code"]):
            raise ValueError((name, key))
        mapping[key] = c["name"]
    return header, {i: {k: d[v] for k, v in mapping.items()} for i, d in sheet.rows.items()}


_RK = ["CraftType", "ItemResult", "AmountResult", "RecipeLevelTable", "Quest", "ItemRequired", "StatusRequired", "SecretRecipeBook",
       "RequiredCraftsmanship", "RequiredControl", "RequiredQuality", "CanHq", "IsSpecializationRequired", "IsExpert", "MaxAdjustableJobLevel"] + \
      [f"{k}[{i}]" for k in ("Ingredient", "AmountIngredient") for i in range(8)]
_cache: dict = {}


def sheets() -> dict:
    """Full Recipe (all 8 craft types), RecipeLevelTable, RecipeLookup, Item names, ClassJob 8-18, CraftType, Gathering chain."""
    if _cache:
        return _cache
    c = _cache
    c["hdr"] = {}
    for n, keys, ids in (
        ("Recipe", _RK, None), ("RecipeLevelTable", ["ClassJobLevel"], None), ("RecipeLookup", None, None), ("CraftType", ["Name"], None),
        ("ClassJob", ["Name", "Abbreviation", "NameEnglish", "ItemSoulCrystal", "UnlockQuest", "ClassJobCategory", "StartingLevel", "ExpArrayIndex", "DohDolJobIndex"], set(range(8, 19))),
        ("GatheringPoint", ["GatheringPointBase", "TerritoryType", "PlaceName", "Type"], None),
        ("GatheringPointBase", ["GatheringType", "GatheringLevel"] + [f"Item[{i}]" for i in range(8)], None),
        ("GatheringItem", ["Item", "GatheringItemLevel", "IsHidden"], None), ("GatheringType", ["Name"], None),
        ("Item", ["Name"], None),
    ):
        h, rows = _table(n, keys, ids)
        c["hdr"][n] = h
        c[n] = rows
    return c


def story_chain() -> dict:
    return jload("data/story/jobquests/LTW.json")


def quest_record(qid: int) -> dict:
    return jload(f"data/story/quests/quests/{qid}.json")


# ---- SeString item references of the journal rows (structure MEASURED on rawHex: 02 28 <len> ff <n> 'Item' ... <int>) ----
def _int_at(b: bytes, i: int):
    m = b[i]
    if m < 0xF0:
        return m, 1
    flags = (m - 0xF0) + 1
    n, v = 1, 0
    for bit, sh in ((8, 24), (4, 16), (2, 8), (1, 0)):
        if flags & bit:
            v |= b[i + n] << sh
            n += 1
    return v, n


def item_refs(raw: bytes):
    out, i = [], 0
    while True:
        j = raw.find(b"\x02\x28", i)
        if j < 0:
            break
        ln, n = _int_at(raw, j + 2)
        body = raw[j + 2 + n:j + 2 + n + ln]
        i = j + 2 + n + ln + 1
        k = body.find(b"Item")
        if k < 0:
            continue
        m = re.search(rb"\xe3\x80\x80([0-9]+)", body)
        if m:
            out.append(int(m.group(1)))
            continue
        t = k + 4
        while t < len(body) and body[t] in (0x48, 0x51):
            t += 1
        if t < len(body):
            out.append(_int_at(body, t)[0])
    return out


def journal_items(rec: dict) -> dict:
    """{SEQ_nn: [item ids in text order]} (ids are Item rows below 2000000, EventItem rows from 2000000 on)."""
    res = {}
    for x in rec.get("text", {}).get("journal", []):
        if x.get("rawHex") and x["key"].startswith("SEQ"):
            ids = item_refs(bytes.fromhex(x["rawHex"]))
            if ids:
                res[x["key"]] = ids
    return res


def served_capabilities():
    cs = (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8")
    m = re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs)
    rules = sorted(re.findall(r'"([a-z-]+)"', m.group(1))) if m else []
    ef = (ROOT / "work/original-client-run/event_flow.py").read_text(encoding="utf-8")
    m2 = re.search(r"SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", ef)
    front = sorted(re.findall(r"'([a-z-]+)'", m2.group(1))) if m2 else []
    return rules, front


def grep_line(rel: str, needle: str):
    """1-based line of the first line containing needle (None when absent): used to cite file:line evidence that the checker re-verifies."""
    for n, line in enumerate((ROOT / rel).read_text(encoding="utf-8").splitlines(), 1):
        if needle in line:
            return n
    return None
