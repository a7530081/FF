"""Data + icons for the web store front (store_web.py). 改編 store; layout 新製; icons and names from the TC client only.

Reads (read-only): catalogue.json, the TC Item sheet (source col 9 Name, col 10 Icon; work/item-data/build_all.py uses the same columns) and
LogMessage (col 5 text) from D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd; icon textures ui/icon/XXX000/XXXXXX.tex from the
installed sqpack through the project's own AssetBridge (--texture-batch, the path tools/engine_route/prepare_status_icons.py uses).
Writes into --out (default work/original-client-run/store-web/): data.json and icons/<icon>.png + icons/texture-export.json (source and PNG
sha256 per icon). Everything under work/ is git-ignored; icons stay local.
Usage: python -I -B build_web_data.py --catalogue <catalogue.json> [--out DIR] [--no-icons]
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from exdio import EXD, Exh, parse_exd, read_col  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
GAME = Path("D:/Download/FINAL FANTASY XIV TC")
DOTNET = REPO / "work/engine_route/dotnet10/dotnet.exe"
BRIDGE = REPO / "work/engine_route/cane-bridge/AssetBridge.dll"
LOG_ROWS = (1946, 5282, 1780, 1268, 1269, 4523, 1440)
CURRENCY = 36656
TABS = [  # (key, 新製 tab name, catalogue categories)
    ("outfit", "服裝・套裝", ("outfit-piece",)),
    ("mount", "坐騎", ("mount",)),
    ("minion", "寵物", ("minion",)),
    ("emote", "情感動作", ("emote",)),
    ("facewear", "臉部配件", ("facewear",)),
    ("hairstyle", "髮型", ("hairstyle",)),
    ("orchestrion", "樂譜", ("orchestrion",)),
]
MACRO = re.compile(rb"\x02(.)(.)", re.S)


def sheet_rows(sheet, ids):
    exh = Exh(sheet)
    out = {}
    for lo, n in exh.pages:
        if not any(lo <= i < lo + n for i in ids):
            continue
        p = EXD / exh.page_name(lo)
        if not p.exists():
            p = EXD / f"{sheet}_{lo}.exd"
        for rid, off, size, sub, body in parse_exd(p.read_bytes()):
            if rid in ids:
                out[rid] = (exh, body)
    return out


def item_name(exh, body):
    """TC Item col 9 Name; col 0 Singular when col 9 holds SeString macros. E21 (sheet read checked, 2026-12-08): TC row 12066 has
    col 9 = 「」。<NewLine>人工製作的卡邦庫爾…」 while its col 8 Description stops at 「…卡邦庫爾-橄欖石」 - the TC text itself spills the
    description tail into Name (neighbours 12065/12067 keep it in col 8); col 0 is 「卡邦庫爾-橄欖石」. Not a decode error."""
    name = read_col(exh, body, 9)
    return read_col(exh, body, 0) if name is None or "\x02" in name else name


def raw_str(exh, body, ci):
    """String column as raw SeString bytes (exdio.read_col decodes with errors='replace', which breaks macro payloads)."""
    import struct
    so = struct.unpack_from(">I", body, exh.cols[ci][1])[0]
    st = exh.dsz + so
    return bytes(body[st:body.index(b"\0", st)])


def template(text):
    """LogMessage SeString -> [str | {"p": k, "kind": "item"|"emote"|"int"}]; the k-th macro takes the k-th parameter (the store_flow
    parameter order: 1946 [currency, price, item, qty], 1268/1269/1440 [item])."""
    b = text if isinstance(text, bytes) else text.encode("utf-8")
    parts, i, k = [], 0, 0
    while i < len(b):
        j = b.find(b"\x02", i)
        if j < 0:
            parts.append(b[i:].decode("utf-8", "replace")); break
        if j > i:
            parts.append(b[i:j].decode("utf-8", "replace"))
        n = b[j + 2]                       # SeString macro: 02 type len(payload)+1 payload 03 (lengths here are < 0xF0)
        if n >= 0xF0:
            raise ValueError("long macro length not handled: %r" % b[j:j + 8])
        end = j + 3 + (n - 1)
        if b[end:end + 1] != b"\x03":
            raise ValueError("bad macro at %d: %r" % (j, b[j:end + 1]))
        body = b[j:end + 1]
        kind = "item" if b"Item" in body else "emote" if b"Emote" in body else "int"
        if body[1:2] == b"\x10":           # NewLine macro
            parts.append("\n")
        else:
            parts.append({"p": k, "kind": kind}); k += 1
        i = end + 1
    return parts


def build(catalogue, out, icons=True):
    cat = json.loads(Path(catalogue).read_text(encoding="utf-8"))
    ids = {int(i["item"]) for i in cat["items"]} | {CURRENCY}
    rows = sheet_rows("Item", ids)
    icon = {i: read_col(rows[i][0], rows[i][1], 10) for i in ids if i in rows}
    tcname = {i: item_name(rows[i][0], rows[i][1]) for i in ids if i in rows}
    lm = sheet_rows("LogMessage", set(LOG_ROWS))
    logs = {str(r): template(raw_str(lm[r][0], lm[r][1], 5)) for r in LOG_ROWS if r in lm}
    tab_of = {c: k for k, _, cs in TABS for c in cs}
    set_of = {}
    for s in cat.get("sets") or []:
        for p in s.get("pieces") or []:
            set_of.setdefault(p["item"], s["set"])
    items = []
    for i in cat["items"]:
        if not str(i.get("verdict", "")).startswith("sell"):
            continue
        it = int(i["item"])
        u = i.get("unlock") or {}
        items.append(dict(item=it, name=i["name"], tcName=tcname.get(it), tab=tab_of.get(i["category"], "other"), category=i["category"],
                          price=int(i["price"]), onSale=i.get("onSale") is not False, held=(cat.get("held") or {}).get(i["category"]),
                          icon=icon.get(it, 0), set=set_of.get(it),
                          unlock=dict(kind=u.get("kind"), row=u.get("row"), args=u.get("args"), order=u.get("order")) if u.get("kind") else None))
    sets = [dict(set=s["set"], name=s["name"], price=s.get("price"), pieces=[p["item"] for p in s.get("pieces") or [] if p.get("sold")])
            for s in cat.get("sets") or []]
    data = dict(schema="store-web-v1", label="改編 store front (web); layout 新製; names/icons TC", currency=CURRENCY,
                currencyName=tcname.get(CURRENCY), currencyIcon=icon.get(CURRENCY, 0),
                tabs=[dict(key=k, name=n) for k, n, _ in TABS], items=items, sets=sets, logText=logs,
                catalogueSha256=hashlib.sha256(Path(catalogue).read_bytes()).hexdigest())
    out = Path(out)
    (out / "icons").mkdir(parents=True, exist_ok=True)
    (out / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    if icons:
        need = sorted({x["icon"] for x in items if x["icon"]} | {data["currencyIcon"]})
        req = [{"nativePath": f"ui/icon/{n // 1000 * 1000:06d}/{n:06d}.tex", "filename": f"{n:06d}.png"} for n in need
               if not (out / "icons" / f"{n:06d}.png").exists()]
        if req:
            batch = out / "icons" / "requests.json"
            batch.write_text(json.dumps(req), encoding="utf-8")
            subprocess.run([str(DOTNET), str(BRIDGE), str(GAME / "game/sqpack"), str(batch), str(out / "icons"), "--texture-batch"], check=True)
    return data


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalogue", required=True)
    ap.add_argument("--out", default=str(HERE.parents[1] / "work" / "original-client-run" / "store-web"))
    ap.add_argument("--no-icons", action="store_true")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    d = build(a.catalogue, a.out, not a.no_icons)
    print("items", len(d["items"]), "logs", sorted(d["logText"]), "currency", d["currencyName"], d["currencyIcon"])


if __name__ == "__main__":
    main()
