"""Build the in-memory sheet pages for the 商城 page (InclusionShop window driven by our server).

改編 / 新製 labels:
  - Window, item list, cost column, owned-count column, category list, series dropdown: the client's own InclusionShop UI (reused, no new art).
  - Strings 「商城」, the 7 tab names, the dropdown labels and the banner text: 新製 (no TC sheet text exists for a store of this kind;
    checked InclusionShop / InclusionShopCategory / InclusionShopWelcomText / Addon / MainCommand in named_tables/exd).
  - Items, icons, item names: the TC Item sheet (verbatim; the client renders them from Item).

Reads (read-only): D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd/{InclusionShop,InclusionShopCategory,InclusionShopSeries,
  InclusionShopWelcomText,SpecialShop,MainCommand}.exh/.exd and the store catalogue.
Writes: --out DIR (default work/original-client-run/store-pages/, local only: work/ is git-ignored, pages are 8 MB) + the page map JSON (path given by --map).

Rows used (all inside the existing EXH page ranges, so no EXH change):
  InclusionShop 3801100            empty row in TC (all categories 0, no name)          -> handler 0x3A000C
  InclusionShopCategory 63..69     63..67 = 狼印戰績 categories of 3801098 (shop row name is a JP placeholder 「●対人戦績の取引」),
                                   68, 69 = empty rows                                   -> overwritten
  InclusionShopSeries 63..69       subrows of the same ids                               -> overwritten
  InclusionShopWelcomText 7, 8     banner of InclusionShopWelcom 4 (used by 3801098 only) -> overwritten
  SpecialShop <free ids>           ids inside page 1769472 (+1506) that have no TC row   -> added
  MainCommand 90 「官方網站」 strings -> 「商城」 (only with --main-command; the entry hook needs it)
Usage: python -I -B build_store_pages.py --catalogue <catalogue.json> --map <store-page-map.json> [--out DIR] [--main-command]
"""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from exdio import EXD, Exh, parse_exd, read_col  # noqa: E402

SCHEMA = "store-page-v1"
SHOP_ROW = 3801100                      # handler id = row id (0x3A000C); InclusionShop handler type 0x3A (REF Kawari HandlerType)
WELCOME_ROW = 4                         # InclusionShopWelcom 4 -> texts 7 (title) / 8 (body)
SS_PAGE = 1769472
SS_TEMPLATE = 1770588                   # 「戰利水晶（戰鬥精英武器）」: TC row whose cost is item 36656 (column template)
CURRENCY = 36656
PER_SHOP = 60                           # SpecialShop holds 60 entries (EXH column runs of 60)
PATCH_TAG = 700                         # per-entry ushort (cols 1981..2040); TC rows carry 610/700. INF: patch/sort tag
TABS = [  # (category row, catalogue category, 新製 tab name)
    (63, "outfit-piece", "服裝・套裝"),
    (64, "mount", "坐騎"),
    (65, "minion", "寵物"),
    (66, "emote", "情感動作"),
    (67, "facewear", "臉部配件"),            # TC wording (MainCommand 95, item names 「臉部配件：…」)
    (68, "hairstyle", "髮型"),
    (69, "orchestrion", "樂譜"),
]
SHOP_NAME = "商城"                      # 新製
BANNER_TITLE = "歡迎光臨商城！"         # 新製
BANNER_BODY = ("這裡可以用戰利水晶交換服裝、坐騎、寵物、情感動作與臉部配件。\x02\x10\x01\x03"
               "戰利水晶可以在討伐敵人或通關副本時取得。")  # 新製 (\x02\x10\x01\x03 = the NewLine macro used by TC rows 2/4/8)
MAIN_COMMAND_ROW = 90                   # 「官方網站」 (system menu, hotbar-assignable)
MAIN_COMMAND_NAME = "商城"              # 新製
MAIN_COMMAND_HELP = "打開商城，使用戰利水晶交換服裝、坐騎、寵物等道具。"  # 新製

LANG_PAGES = {  # sheet -> page file actually loaded by the TC client (language 8 = _tc when the sheet is localised)
    "InclusionShop": "InclusionShop_3801088_tc.exd",
    "InclusionShopCategory": "InclusionShopCategory_0_tc.exd",
    "InclusionShopSeries": "InclusionShopSeries_0.exd",
    "InclusionShopWelcomText": "InclusionShopWelcomText_0_tc.exd",
    "SpecialShop": "SpecialShop_1769472_tc.exd",
    "MainCommand": "MainCommand_0_tc.exd",
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- page (de)serialisation
class Page:
    def __init__(self, sheet, root=EXD):
        self.sheet = sheet
        self.exh = Exh(sheet, root)
        self.path = Path(root) / LANG_PAGES[sheet]
        self.raw = self.path.read_bytes()
        self.rows = {rid: [sub, body] for rid, off, size, sub, body in parse_exd(self.raw)}
        self.order = [rid for rid, *_ in parse_exd(self.raw)]
        self.changed = set()

    def fingerprint(self):
        """What the cave compares: the first 0x28 bytes of the ORIGINAL page (EXDF header + first offset entry)."""
        return self.raw[:0x28]

    def set_row(self, rid, sub, body):
        lo, n = self.exh.pages[0]
        if not lo <= rid < lo + n:
            raise ValueError("%s row %d outside the EXH page %d+%d" % (self.sheet, rid, lo, n))
        if rid not in self.rows:
            self.order.append(rid)
            self.order.sort()
        self.rows[rid] = [sub, bytes(body)]
        self.changed.add(rid)

    def build(self):
        """Rebuild exactly like the TC export: offset table sorted by id, records (u32 size, u16 subrows, body) packed back to back;
        each record padded so the next starts 4-aligned (checked byte-identical against the unmodified pages by the tests)."""
        ot = bytearray()
        data = bytearray()
        base = 0x20 + 8 * len(self.order)
        for rid in self.order:
            sub, body = self.rows[rid]
            ot += struct.pack(">II", rid, base + len(data))
            data += struct.pack(">IH", len(body), sub) + body
        hdr = bytearray(self.raw[:0x20])
        struct.pack_into(">II", hdr, 8, len(ot), len(data))
        return bytes(hdr) + bytes(ot) + bytes(data)


def write_col(exh, fixed, ci, value, sub_base=0):
    t, o = exh.cols[ci]
    o += sub_base
    if 0x19 <= t <= 0x20:
        bit = t - 0x19
        fixed[o] = (fixed[o] & ~(1 << bit)) | ((1 << bit) if value else 0)
        return
    fm = {1: ">?", 2: ">b", 3: ">B", 4: ">h", 5: ">H", 6: ">i", 7: ">I", 9: ">f", 0xA: ">q", 0xB: ">Q", 0: ">I"}[t]
    struct.pack_into(fm, fixed, o, value)


def string_row(exh, fixed, strings):
    """fixed: bytearray(dsz) with string columns set to offsets; strings: list of (col, text). Returns body."""
    tail = bytearray()
    for ci, text in strings:
        write_col(exh, fixed, ci, len(tail))
        tail += text.encode("utf-8") + b"\0"
    body = bytes(fixed) + bytes(tail)
    body += b"\0" * ((-(len(body) + 6)) % 4)
    return body


# ---------------------------------------------------------------- plan
def plan_entries(cat, include_held=False):
    """-> [(category row, tab name, [items])] in display order. Outfit pieces keep their sets together (catalogue `sets` order)."""
    items = [i for i in cat["items"] if str(i.get("verdict", "sell")).startswith("sell")]   # sell + sell-gift (onSale gates held ones)
    by_cat = {}
    for i in items:
        if not include_held and i.get("onSale") is False:
            continue
        by_cat.setdefault(i["category"], []).append(i)
    out = []
    for row, key, name in TABS:
        lst = by_cat.get(key, [])
        if key == "outfit-piece":
            pos = {}
            for k, s in enumerate(cat.get("sets") or []):
                for j, p in enumerate(s.get("pieces") or []):
                    pos.setdefault(p["item"], (k, j))
            lst = sorted(lst, key=lambda i: (pos.get(i["item"], (1 << 30, 0)), i["item"]))
        else:
            lst = sorted(lst, key=lambda i: i["item"])
        if lst:
            out.append((row, name, lst))
    return out


def free_special_shop_ids(page, n):
    lo, cnt = page.exh.pages[0]
    free = [i for i in range(lo, lo + cnt) if i not in page.rows]
    if len(free) < n:
        raise ValueError("need %d free SpecialShop ids, page has %d" % (n, len(free)))
    return free[:n]


def build(catalogue, include_held=False, main_command=False, root=EXD):
    cat = json.loads(Path(catalogue).read_text(encoding="utf-8"))
    pages = {s: Page(s, root) for s in LANG_PAGES if main_command or s != "MainCommand"}
    plan = plan_entries(cat, include_held)
    chunks = []  # (category row, tab name, dropdown label, items)
    for row, name, lst in plan:
        parts = [lst[k:k + PER_SHOP] for k in range(0, len(lst), PER_SHOP)]
        for k, part in enumerate(parts):
            label = name if len(parts) == 1 else "%s（%d/%d）" % (name, k + 1, len(parts))  # 新製 dropdown label
            chunks.append((row, name, label, part))
    ss = pages["SpecialShop"]
    ids = free_special_shop_ids(ss, len(chunks))
    # SpecialShop rows (template = 1770588; only the per-entry columns are rewritten, every other byte is the template's)
    tsub, tbody = ss.rows[SS_TEMPLATE]
    exh = ss.exh
    entries = []
    for sid, (row, name, label, part) in zip(ids, chunks):
        fixed = bytearray(tbody[:exh.dsz])
        for i in range(PER_SHOP):
            for base in (1, 121, 481, 541, 1921, 1981):
                write_col(exh, fixed, base + i, 0)
        for i, it in enumerate(part):
            write_col(exh, fixed, 1 + i, int(it["item"]))           # receive item
            write_col(exh, fixed, 61 + i, 1)                        # receive count (template already 1)
            write_col(exh, fixed, 121 + i, 1)                       # per-entry int, template value 1 (INF: receive category)
            write_col(exh, fixed, 481 + i, CURRENCY)                # cost item 36656
            write_col(exh, fixed, 541 + i, int(it["price"]))        # cost count
            write_col(exh, fixed, 1921 + i, 100)                    # per-entry byte, template 100 (INF)
            write_col(exh, fixed, 1981 + i, PATCH_TAG)
            entries.append(dict(specialShop=sid, index=i, item=int(it["item"]), name=it["name"], price=int(it["price"]),
                                category=it["category"], tab=row, onSale=it.get("onSale", True) is not False))
        ss.set_row(sid, tsub, string_row(exh, fixed, [(0, label)]))
    # InclusionShopSeries: row = category id, one subrow per SpecialShop chunk
    ser = pages["InclusionShopSeries"]
    tabs_used = []
    for row, name, lst in plan:
        sids = [sid for sid, c in zip(ids, chunks) if c[0] == row]
        body = b"".join(struct.pack(">HI", k, sid) for k, sid in enumerate(sids))
        body += b"\0" * ((-len(body)) % 4)   # subrow sheets: body padded to 4 (all 87 TC rows); variant-1 rows pad (body+6) instead
        ser.set_row(row, len(sids), body)
        tabs_used.append(dict(category=row, name=name, specialShops=sids))
    # InclusionShopCategory rows
    cp = pages["InclusionShopCategory"]
    for row, name, lst in plan:
        fixed = bytearray(cp.exh.dsz)
        write_col(cp.exh, fixed, 1, 0)       # ClassJobCategory 0 = no job filter (as TC 戰鬥相關道具 rows) INF
        write_col(cp.exh, fixed, 2, row)     # series row = same id (TC convention)
        cp.set_row(row, 1, string_row(cp.exh, fixed, [(0, name)]))
    # InclusionShop 3801100
    sp = pages["InclusionShop"]
    fixed = bytearray(sp.exh.dsz)
    write_col(sp.exh, fixed, 0, 0)            # unlock quest none
    write_col(sp.exh, fixed, 1, WELCOME_ROW)
    for k in range(30):
        write_col(sp.exh, fixed, 3 + k, plan[k][0] if k < len(plan) else 0)
    sp.set_row(SHOP_ROW, 1, string_row(sp.exh, fixed, [(2, SHOP_NAME)]))
    # banner
    wp = pages["InclusionShopWelcomText"]
    for rid, text in ((7, BANNER_TITLE), (8, BANNER_BODY)):
        wp.set_row(rid, 1, string_row(wp.exh, bytearray(wp.exh.dsz), [(0, text)]))
    if main_command:
        mp = pages["MainCommand"]
        sub, body = mp.rows[MAIN_COMMAND_ROW]
        fixed = bytearray(body[:mp.exh.dsz])
        mp.set_row(MAIN_COMMAND_ROW, sub, string_row(mp.exh, fixed, [(5, MAIN_COMMAND_NAME), (6, MAIN_COMMAND_HELP)]))
    built = {s: p.build() for s, p in pages.items()}
    return cat, pages, built, entries, tabs_used


def page_map(cat_path, pages, built, entries, tabs):
    pm = dict(schema=SCHEMA, label="改編 store page: client InclusionShop window + injected rows (新製 strings, TC items)",
              shopRow=SHOP_ROW, handler=SHOP_ROW, currency=CURRENCY, tabs=tabs,
              pages=[dict(sheet=s, source=LANG_PAGES[s], sourceSha256=sha(p.raw), outSha256=sha(built[s]),
                          fingerprintHex=p.fingerprint().hex(), changedRows=sorted(p.changed), size=len(built[s]))
                     for s, p in pages.items()],
              catalogueSha256=sha(Path(cat_path).read_bytes()),
              entries=entries)
    pm["mapSha256"] = sha(json.dumps([pm["pages"], entries], ensure_ascii=False, sort_keys=True).encode("utf-8"))
    return pm


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalogue", required=True)
    ap.add_argument("--map", required=True)
    ap.add_argument("--out", default=str(HERE.parents[1] / "work" / "original-client-run" / "store-pages"))
    ap.add_argument("--include-held", action="store_true")
    ap.add_argument("--main-command", action="store_true")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    cat, pages, built, entries, tabs = build(a.catalogue, a.include_held, a.main_command)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for s, b in built.items():
        (out / LANG_PAGES[s]).write_bytes(b)
    pm = page_map(a.catalogue, pages, built, entries, tabs)
    Path(a.map).write_text(json.dumps(pm, ensure_ascii=False, indent=1), encoding="utf-8")
    print("tabs", [(t["category"], t["name"], len(t["specialShops"])) for t in tabs], "entries", len(entries), "map", pm["mapSha256"][:16])


if __name__ == "__main__":
    main()
