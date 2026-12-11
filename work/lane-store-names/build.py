"""Re-runnable offline build for the 278 store-listed rows whose TC Item row is blank (lane-store-names).
Read-only on the install, on work/lane-store*, on work/world-evidence-pack and on D:/Download/nj4h96 (sqlite ro URI, one short query).
Run: py -B build.py      (writes names.json and summary.md next to this file)
"""
import sys, json, pickle, collections, gzip, sqlite3, struct
sys.path.insert(0, "D:/Download/remake/work/item-data"); sys.path.insert(0, "D:/Download/remake/tools/story")
from _lib import *   # ROOT, EXD, by_src, sub_rows, read_sheet
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
VER = ROOT / "work/lane-store-verify/store-catalogue-verified.json"
LS = ROOT / "work/lane-store"
EV = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables"
ASSETS = "file:D:/Download/nj4h96/index/assets.sqlite?mode=ro"

ver = json.load(open(VER, encoding="utf-8"))["items"]
cat = {r["item"]: r for r in json.load(open(LS / "store-catalogue.json", encoding="utf-8"))["items"]}
ids = sorted(o["item"] for o in ver if o["verdict"] == "unknown" and not o["name"])
it = pickle.load(open(LS / "item.pkl", "rb"))[0]            # {id:{col:val}} cache of TC Item (col 9 name, 17 EquipSlotCategory, 10 icon, 47 main model)
N = lambda i: it.get(i, {}).get(9) or ""

# ---- 1. is the TC Item row really blank? (raw EXD read, all 91 columns)
raw = read_sheet(EXD, "Item", None, row_ids=set(ids))
def nonzero(row):
    return {k: v for k, v in row.items() if not k.endswith("RawHex") and v not in (0, "", False, None)}
blank = {i: not nonzero(raw.rows.get(i, {})) for i in ids}
exists = {i: i in raw.rows for i in ids}

# ---- 2. fitting-shop structure
sets, _ = by_src("FittingShopItemSet", schema=False)          # cols 0-5 items, col 6 set name
catnames, _ = by_src("FittingShopCategory", schema=False)      # col 1 name
cat_items = sub_rows("FittingShopCategoryItem")                # {category: [{0:set,1:?,2:?}]}
set_cats = collections.defaultdict(list)
for cid, subs in cat_items.items():
    for s in subs: set_cats[s[0]].append(cid)
item_sets = collections.defaultdict(list)                      # item -> [(setId, position)]
for sid, v in sets.items():
    for pos in range(6):
        x = v.get(pos)
        if x: item_sets[x].append((sid, pos))
# MirageStoreSetItem / Lookup membership
mirage = {}
for sh in ("MirageStoreSetItem", "MirageStoreSetItemLookup"):
    try:
        s = read_sheet(EXD, sh, None)
        mirage[sh] = {i: [r for r, v in s.rows.items() if i in [x for k, x in v.items() if isinstance(x, int) and not isinstance(x, bool)]] for i in ids}
    except Exception as e:
        mirage[sh] = {"error": str(e)[:80]}

# ---- 3. slot order of a fitting set (dominant sequence in TC-named sets, verified here)
SLOT_BY_CAT = {3: "head", 4: "body", 5: "hands", 7: "legs", 8: "feet"}
ABBR = {"head": "met", "body": "top", "hands": "glv", "legs": "dwn", "feet": "sho"}
seq = collections.Counter()
for sid, v in sets.items():
    its = [v.get(c) for c in range(6) if v.get(c)]
    if len(its) == 5 and all(N(x) for x in its): seq[tuple(it[x].get(17) for x in its)] += 1
dom, domn = seq.most_common(1)[0]
assert dom == (3, 4, 5, 7, 8), dom
SET_SLOTS = [SLOT_BY_CAT[c] for c in dom]
MOD = ("大師", "時尚", "改良型", "賜福", "專家", "複製")        # name parts that mark variants of a base piece

# ---- 4. TC replica naming convention (named items ending （複製品）)
repl_named = [i for i in it if N(i).endswith("（複製品）")]
repl_cats = collections.Counter(it[i].get(15) for i in repl_named)
named_replica_sets = [(sid, v.get(6)) for sid, v in sets.items() if "複製" in (v.get(6) or "") and any(N(v.get(c)) for c in range(6) if v.get(c))]

# ---- 5. other-language names in the evidence pack
tw = {}
with gzip.open(EV / "client_items_tw.jsonl.gz", "rt", encoding="utf-8") as f:
    for l in f:
        r = json.loads(l); 
        if r["item_id"] in set(ids): tw[r["item_id"]] = r
pack_note = {"client_items_tw rows for these ids": len(tw), "rows with non-empty name_tw": sum(1 for r in tw.values() if r["name_tw"]),
             "other tables": "evidence pack has no item-name table in any other language (tables/ listing checked; only client_items_tw is an Item table, TW only; raw/ holds BNpc/Quest/Territory CSVs; world_evidence.sqlite has one table 'enemy_names'); a substring scan of every tables/*.jsonl.gz for 'Replica' and \"Carpenter's\" hit only boss-module/enemy text (Wicked Thunder replicas, Goblin Replica), no item names"}

# ---- 6. derive original piece per replica item
rows = []
orig_needed = {}
for i in ids:
    r = cat[i]
    memb = item_sets[i]
    named_sets = [(sid, pos) for sid, pos in memb if (sets[sid].get(6) or "").endswith("套裝複製品")]
    o = {"item": i, "category": r["group"], "fittingShopCategories": sorted({c for sid, _ in memb for c in set_cats[sid]}),
         "fittingShopCategoryNames": sorted({catnames.get(c, {}).get(1) or "" for sid, _ in memb for c in set_cats[sid]} - {""}),
         "fittingSets": [{"set": sid, "setName": sets[sid].get(6) or "", "position": pos} for sid, pos in memb],
         "itemRow": {"rowExistsInExd": exists[i], "allColumnsBlank": blank[i], "nonzeroColumns": nonzero(raw.rows.get(i, {}))},
         "mirageStoreSetItem": {k: v.get(i) for k, v in mirage.items() if isinstance(v, dict) and "error" not in v}}
    o["usableAsIs"] = (not blank[i])
    o["usableAsIsReason"] = "TC Item row exists but every column is zero/empty: no name, icon, EquipSlotCategory, model ids, ItemUICategory or ItemAction -> client cannot show or equip it" if blank[i] else "row has data"
    o["source"] = None; o["proposedTcName"] = None; o["label"] = None; o["confidence"] = None; o["gap"] = None
    if named_sets:
        sid, pos = named_sets[0]
        setname = sets[sid]["6"] if False else sets[sid].get(6)
        prefix = setname[:-len("套裝複製品")]
        o["setPrefix"] = prefix; o["setPosition"] = pos
        if len(memb) and len([c for c in range(6) if sets[sid].get(c)]) == 5:
            slot = SET_SLOTS[pos]; o["slot"] = slot
            cands = [j for j in it if N(j).startswith(prefix) and SLOT_BY_CAT.get(it[j].get(17)) == slot and not any(m in N(j) for m in MOD)]
            o["candidates"] = [{"item": j, "name": N(j)} for j in cands]
            if cands:
                j = cands[0] if len(cands) == 1 else sorted(cands)[0]
                o["source"] = {"originalItem": j, "name": N(j), "language": "zh-TW (TC client)", "origin": f"TC Item sheet row {j} (EXD Item_{j//500*500}_tc.exd); set name from FittingShopItemSet[{sid}] col6 = {setname}"}
                o["proposedTcName"] = N(j) + "（複製品）"; o["label"] = "新製作"
                o["derivation"] = (f"Replica set '{setname}' (TC) -> original series prefix '{prefix}'; set column {pos} = {slot} (dominant 5-piece order head/body/hands/legs/feet in {domn} TC-named sets); "
                                   f"original piece = the unmodified {prefix}* item in that slot; TC convention for replicas: '<original name>（複製品）' ({len(repl_named)} named items, e.g. 12117 無鋒劍柯塔納（複製品）)")
                o["confidence"] = "high" if len(cands) == 1 else "medium"
                if len(cands) > 1: o["derivation"] += f"; {len(cands)} candidates, lowest id taken"
                orig_needed[i] = j
            else:
                o["gap"] = f"no unmodified TC item with prefix '{prefix}' in slot {slot}"
        else:
            o["gap"] = "set is not a 5-piece set"
    else:
        o["gap"] = ("blank Item, only in unnamed 3-piece fitting sets " + str([(sid, sets[sid].get(6) or '') for sid, _ in memb]) + " in category 2051 (Carbuncle gem set category); "
                    "sibling sets 1000271/1000272/1000286 are 卡邦庫爾-綠/黃/紅寶石 (髮箍/外套/長靴/耳墜) but nothing in the checked tables names these six ids")
    rows.append(o)

# ---- 7. asset presence for the *original* pieces (icon + main model) via assets.sqlite (one query)
want = {}
for i, j in orig_needed.items():
    v = it[j]; icon = v.get(10); mm = v.get(47)
    paths = []
    if icon: paths.append(f"ui/icon/{icon//1000*1000:06d}/{icon:06d}.tex")
    slot = SLOT_BY_CAT[v.get(17)]
    if mm:
        setid = mm & 0xFFFF
        paths.append(f"chara/equipment/e{setid:04d}/model/c0101e{setid:04d}_{ABBR[slot]}.mdl")
    want[i] = paths
allp = sorted({p for ps in want.values() for p in ps})
found = set()
try:
    c = sqlite3.connect(ASSETS, uri=True, timeout=5)
    for k in range(0, len(allp), 500):
        part = allp[k:k + 500]
        for (g,) in c.execute(f"select game_path from assets where game_path in ({','.join('?'*len(part))})", part): found.add(g)
    c.close(); idx_ok = True
except Exception as e:
    idx_ok = str(e)[:100]
for o in rows:
    i = o["item"]
    if i in want:
        ps = want[i]
        o["originalAssets"] = {"paths": ps, "present": {p: (p in found) for p in ps}, "iconPresent": any(p.endswith(".tex") and p in found for p in ps), "modelPresent": any(p.endswith(".mdl") and p in found for p in ps), "indexQuery": "ok" if idx_ok is True else idx_ok}
        o["usableViaOriginalClone"] = o["originalAssets"]["iconPresent"] and o["originalAssets"]["modelPresent"]
        o["usableViaOriginalCloneNote"] = "Item row is blank, so the client has no data for this id; the replica's appearance is only usable if the server/memory patch fills the row from the original piece (same icon, EquipSlotCategory and model ids). Unverified in the client."
    else:
        o["usableViaOriginalClone"] = False

json.dump({"generated": "2026-12-07", "label": "新製作 = newly created name, not original TC text; replace if a verified TC name appears",
           "conventionEvidence": {"blank rows": sum(blank.values()), "total rows": len(ids), "slotOrderSample": {"sequence(EquipSlotCategory)": list(dom), "tcNamedSets": domn},
                                  "namedReplicaItems": len(repl_named), "namedReplicaUICategories": dict(repl_cats), "namedSetsWithReplicaInName": named_replica_sets[:10]},
           "evidencePack": pack_note, "assetIndex": "nj4h96/index/assets.sqlite (read-only URI)" if idx_ok is True else str(idx_ok), "count": len(rows), "items": rows},
          open(HERE / "names.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---- summary
cnt = collections.Counter
named = [o for o in rows if o["proposedTcName"]]
conf = cnt(o["confidence"] for o in named)
tier = cnt(o["category"] + " / " + "+".join(o["fittingShopCategoryNames"] or ["-"]) for o in rows)
L = ["# lane-store-names：278 列無名稱商城項目\n", "由 `build.py` 產生（唯讀；可重跑）。名稱一律為「新製作」，非原版文字。\n", "## 結論\n",
     f"- 列數：{len(rows)}；TC Item 列存在但**全部欄位為 0／空白**：{sum(blank.values())} 列（無名稱、圖示、EquipSlotCategory、模型、UICategory、ItemAction）。→ 以現狀 **可直接使用：0**；不可直接使用：{len(rows)}。",
     f"- 全部 {len(rows)} 列仍被 FittingShopItemSet／FittingShopCategoryItem 引用（類別 1101–1105 生活 50–90 級時裝＋2251；其中 6 列在類別 2051）。MirageStoreSetItem／Lookup 命中：" + str({k: sum(1 for v in d.values() if v) for k, d in mirage.items() if 'error' not in d}) + "。",
     f"- 套裝名稱（TC 表）均為「○○套裝複製品」：{len([o for o in rows if o.get('setPrefix')])} 列可由套裝名稱推得原版系列。",
     f"- 可命名：{len(named)}（high {conf.get('high',0)}、medium {conf.get('medium',0)}）；缺口：{len(rows)-len(named)}。",
     f"- 其中原版對應件的圖示＋模型都在本機索引：{sum(1 for o in named if o['usableViaOriginalClone'])} / {len(named)}（`usableViaOriginalClone`；代表若伺服器／記憶體補表把空白列填成原版件的圖示、部位與模型即可顯示，**尚未在用戶端驗證**）。",
     "", "## 推導規則\n", f"1. 套裝名「{{系列}}套裝複製品」（FittingShopItemSet col6）→ 系列前綴；套裝欄位 0–4 依 TC 已命名的 5 件套主流順序（頭／身／手／腿／腳，{domn} 套驗證）對應部位。",
     "2. 在 TC Item 表找前綴相同、同部位、名稱不含 大師／時尚／改良型／賜福／專家／複製 的基礎件＝原版件。",
     f"3. 名稱＝原版件名＋「（複製品）」，沿用 TC 對複製品的命名（TC 已有 {len(repl_named)} 件，例：無鋒劍柯塔納（複製品））。標示 新製作。", 
     "4. 其他語言名稱：證據包沒有任何其他語言的物品名稱表（見 names.json evidencePack），故來源語言＝TC 原版系列名，未使用外部資料。", "",
     "## 類別\n"] + [f"- {k}：{v}" for k, v in sorted(tier.items())] + ["", "## 範例\n"]
for o in named[:3] + named[100:103] + named[-3:]:
    L.append(f"- {o['item']} → {o['proposedTcName']}（{o['derivation'].split(';')[0]}；原版件 {o['source']['originalItem']} {o['source']['name']}；{o['confidence']}）")
L += ["", "## 缺口\n"]
for o in rows:
    if o["gap"]: L.append(f"- {o['item']}：{o['gap']}")
L += ["", f"## 提醒\n", "- 名稱空白的是 Item 列本身；用戶端要顯示名稱／圖示／裝備需在記憶體補 Item 列（未驗證，亦未決定欄位來源是否直接複製原版件）。",
      "- 此 278 列同時存在 15000／15025／28021 三個空白列，因另有副本掉落來源已判定 keep-original-source，不在本批。",
      "- 套裝的選取（原版件 vs 時尚版）有歧義時用基礎件；若實機核對發現複製品其實對應「時尚」版外觀，僅需改 MOD 規則重跑。"]
open(HERE / "summary.md", "w", encoding="utf-8").write("\n".join(L))
print("blank", sum(blank.values()), "named", len(named), conf, "gaps", [o["item"] for o in rows if o["gap"]], "clone-usable", sum(1 for o in named if o["usableViaOriginalClone"]), idx_ok)
print(pack_note); print(mirage.keys(), {k: sum(1 for v in d.values() if v) for k, d in mirage.items() if 'error' not in d}); print(named_replica_sets[:5])
