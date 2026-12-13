"""doh-ALC lane library: read-only sheet access, Lua-hook parsing, item-source tables.

Run with: python -I -B -X utf8 (the callers add this folder to sys.path themselves).
Sheet column names come from the R10 schema folder; they are clues only: every field is accepted only when the installed EXH sha256 equals the
schema's header hash and the physical offset/type match (same validation as work/codex/systems/crafting/extract.py). Nothing here writes into the repo.
"""
from __future__ import annotations
import hashlib, json, os, re, sys
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parents[3]

ROOT = ROOT_DEFAULT   # callers set alc_lib.ROOT = <repo> when --root is given
ALC_QUESTS = [65726, 66111, 66113, 66114, 66116, 66117, 66118, 66119, 66120, 66183, 66184, 66185, 66186]
ALC_CLASSJOB, ALC_CRAFTTYPE = 14, 6
HEADERS: dict[str, str] = {}


def jload(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def table(name, keys, ids=None):
    """Rows of sheet `name` with the requested R10 field names (all rows when ids is None)."""
    sys.path.insert(0, str(ROOT / "tools" / "job_audit"))
    from local_excel import read_sheet   # noqa: E402  (repo reader, read-only)
    if not all(os.environ.get(key, "").strip() for key in ("E27_EXD", "E27_SCHEMA")):
        raise ValueError("Set E27_EXD and E27_SCHEMA to the local sheet and schema directories")
    ASSETS = Path(os.environ["E27_EXD"])
    SCHEMA = Path(os.environ["E27_SCHEMA"])
    layout = json.loads((SCHEMA / (name + ".json")).read_bytes())
    h = hashlib.sha256((ASSETS / (name + ".exh")).read_bytes()).hexdigest()
    if h != layout["header_sha256"]:
        raise ValueError("EXH differs from the schema header: " + name)
    fields = {f["name"]: f for f in layout["fields"] if f["name"] in keys}
    if fields.keys() != set(keys):
        raise ValueError((name, set(keys) - fields.keys()))
    sheet = read_sheet(ASSETS, name, row_ids=None if ids is None else set(ids),
                       source_columns={f["original_index"] for f in fields.values()})
    phys = {c["sourceColumn"]: c for c in sheet.columns}
    mp = {}
    for k, f in fields.items():
        c = phys[f["original_index"]]
        if (c["offset"], c["type"]) != (f["original_offset"], f["original_type_code"]):
            raise ValueError((name, k))
        mp[k] = c["name"]
    HEADERS[name] = h
    return {i: {k: d[v] for k, v in mp.items()} for i, d in sheet.rows.items()}


# ---- Lua hook parsing (data/story/scenes/<id>.json, client-lua-static) ------------------------------------------------------------------
_GNI = re.compile(r"GetNumOfItems\((RITEM\d+), (NUM_OF_ITEMS_FILTER_\w+), (\w+), (\w+)((?:, \d+)*)\)(?: < (\d+))?")


def lua_item_checks(scene_doc):
    """[(hook, slot, filter, extraArgs, lessThan|None)] for every GetNumOfItems(RITEMn, ...) in GetTodoArgs / IsQualified, verbatim."""
    out = []
    for hook in ("GetTodoArgs", "IsQualified"):
        for st in (scene_doc.get("hooks", {}).get(hook) or {}).get("steps", []):
            text = json.dumps(st, ensure_ascii=False)
            for expr in re.findall(r"GetNumOfItems\([^)]*\)(?: < \d+)?", text):
                m = _GNI.match(expr)
                if not m:
                    continue
                extra = [int(x) for x in re.findall(r"\d+", m.group(5))]
                out.append({"hook": hook, "slot": m.group(1), "filter": m.group(2).replace("NUM_OF_ITEMS_FILTER_", ""),
                            "extraArgs": extra, "lessThan": int(m.group(6)) if m.group(6) else None,
                            "todoArgsQty": (st.get("args") or [None, None])[1] if hook == "GetTodoArgs" else None})
    return out


def lua_listen_items(scene_doc):
    """GetListenItems rows: (condition, [(slot, hqFlag, extra)]) verbatim."""
    out = []
    for st in (scene_doc.get("hooks", {}).get("GetListenItems") or {}).get("steps", []):
        args = st.get("args") or []
        slots = []
        i = 0
        while i < len(args):
            a = args[i]
            if isinstance(a, dict) and str(a.get("define", "")).startswith("RITEM"):
                j = i + 1
                chunk = []
                while j < len(args) and not (isinstance(args[j], dict) and str(args[j].get("define", "")).startswith("RITEM")):
                    chunk.append(args[j]); j += 1
                slots.append({"slot": a["define"], "flag": chunk[0] if chunk else None, "extraArgs": chunk[1:]})
                i = j
            else:
                i += 1
        if slots:
            out.append({"condition": st.get("condition"), "items": slots})
    return out


def scene_summary(scene_doc):
    """Per scene: the structural kinds (offer/trade/reward/...) and the literal returns, for the definitions' sceneStructure."""
    keep = ("quest_offer", "quest_accepted", "trade", "quest_reward", "quest_completed", "yes_no", "cutscene", "howto", "screen_image", "log_message", "system_talk")
    res = []
    for sc in scene_doc["scenes"]:
        kinds = [(x["kind"], x.get("method"), x.get("id")) for x in sc["steps"] if x["kind"] in keep]
        rets = [{"cond": x.get("condition"), "args": x.get("args")} for x in sc["steps"] if x["kind"] == "return" and x.get("args")]
        res.append({"scene": sc["scene"], "steps": len(sc["steps"]), "kinds": kinds, "returns": rets})
    return res
