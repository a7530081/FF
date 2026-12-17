"""Build the 水晶商城 (adapted store) catalogue for the original-client route.

Read-only inputs (never written):
  work/lane-store-verify/store-catalogue-verified.json   (695 sell / 775 keep-original-source / 287 unknown; verify.py)
  work/lane-store/{item,ia,aux,ss}.pkl                    (TC Item / ItemAction / FittingShop / SpecialShop caches of lane-store/build.py)
  data/original-client/items/items.json, data/original-client/travel/mounts.json
  TC sheets through work/item-data/_lib.py (Companion, Orchestrion, Glasses, GlassesStyle, Emote, LogMessage, GCScripShopItem)
Output: work/lane-store-impl/drop/data/original-client/store/catalogue.json (+ catalogue-by-category.md for the owner's chat purchases)

Run: C:/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe -B work/lane-store-impl/tools/build_catalogue.py
Labels: SHEET = TC sheet value; MS = exe static (work/lane-store-impl/re/*.py); REF = Kawari source (world-evidence-pack); INF = inferred;
implementation_choice (IC) = no source. Names are TC sheet text verbatim.
"""
import argparse
import collections
import hashlib
import json
import os
import pickle
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, ROOT + "/work/item-data")
from _lib import by_src, sub_rows  # noqa: E402

W = ROOT + "/work/lane-store/"
OUT_DIR = ROOT + "/work/e21/pricing"   # default; --out sets the catalogue.json path (sibling files go to its directory)
PRICES_JSON = ROOT + "/work/lane-store-prices/prices.json"
VERIFIED = ROOT + "/work/lane-store-verify/store-catalogue-verified.json"

# ------------------------------------------------------------------ prices (IC, docs/original-client-store.md 改編設計 4; owner 2026-12-07:
# gift/promo items take the average price of their category = the category price while each category has one price)
PRICES = {"outfit-piece": 80, "mount": 1000, "minion": 200, "emote": 400, "hairstyle": 200, "facewear": 100, "orchestrion": 120}
# E21 real-world-derived prices (work/lane-store-prices/prices.json). Rule 1 (owner/coordinator): crystals = round(USD*41.67/10)*10, min 10; $24 mount = 1000.
RATE = 41.67
PRICE_RULE = "implementation_choice: USD x 41.67 (anchor $24 mount = 1000), rounded to 10, min 10"
NORMAL_PLAY = {"ingame-reward": "obtainable by normal play (in-game reward)", "pvp-reward": "obtainable by normal play (PvP reward)"}   # rule 3: not sold in the store
NO_REAL_DATA = ("hairstyle", "orchestrion")   # prices.json has no entries for these: keep the old IC category price


def crystals(usd):
    return max(10, int(usd * RATE / 10 + 0.5) * 10)


CURRENCY = 36656   # 戰利水晶 (SHEET Item 36656, ui 100 currency, stack 20000)

# owner decision 2026-12-07: gift / promotion / event-only items are sold (verdict sell-gift)
GIFT_FROM_UNKNOWN = {6166, 8206, 24641, 36859, 40384, 41483}
GIFT_FROM_KEEP = {8701: "永結同心典禮贈品 (CompanionTransient text; owner 2026-12-07 names it explicitly)",
                  23999: "永結同心典禮贈品 (CompanionTransient text; owner 2026-12-07 names it explicitly)"}
FADED_ROLLS = {14272, 15839, 23337}     # 陳舊的樂譜: no ItemAction -> nothing to unlock
# owner 2026-12-07: every SOLD item must function after purchase. Categories whose after-unlock use has no path on this route are listed
# but held (not purchasable) until the path exists; flip them here when it does.
HELD = {"hairstyle": "held: no aesthetician event on this route (hair cannot be changed); the unlock itself works (ACS 41 + LogMessage 4659)",
        "orchestrion": "held: no orchestrion player object on this route (the roll would be listed but cannot be played)"}

# ------------------------------------------------------------------ unlock paths (one per ItemAction type the catalogue needs)
# acs = ActorControlSelf category the server sends after use (MS = case body in dispatcher 0xa73d80, table 0xa811a4; re/acs_cases.py, acs_ps.py)
UNLOCK = {
    1322: dict(kind="mount", acs=903, acsArgs="{Mount.Order, 1, Mount row}", ms="case 0xa7d6f9 -> 0x9e30d0 PlayerState+0x2ed bit Order; LogMessage 610 when new",
               login="PlayerSetup 0x2cc (41 B, bit = Mount.Order) MEASURED-STATIC copy 0x9df566", supported="partly: rules UnlockMount + ACS 903 exist (TESTAID travel path); item use not wired"),
    853: dict(kind="minion", acs=271, acsArgs="{Companion row, 1}", ms="case 0xa74636: UIState+0x19ecb bit row; LogMessage 609 when the bit was clear",
              login="PlayerSetup 0x60b (71 B, bit = Companion row) MEASURED-STATIC copy 0x9deecb", supported="no"),
    2633: dict(kind="unlock-link", acs=41, acsArgs="{UnlockLink, 1}", ms="case 0xa7c0a7 -> 0xa4c290 UIState+0x19e2c bit; no log line in the case",
               login="PlayerSetup 0x363 (92 B, bit = UnlockLink) MEASURED (E15)", supported="partly: ACS 41 builder exists (bridge _world_gates); item use not wired"),
    25183: dict(kind="orchestrion", acs=919, acsArgs="{Orchestrion row, 1, Item id}", ms="case 0xa7eb9c -> 0x9e4be0 PlayerState+0x5f0 bit row (1..788); LogMessage 3430",
                login="PlayerSetup 0x9dd (100 B, bit = Orchestrion row) MEASURED-STATIC copy 0x9e0db3", supported="no"),
    37312: dict(kind="facewear", acs=945, acsArgs="{GlassesStyle row, 1}", ms="case 0xa7fff0 -> 0x9e6bd0 PlayerState+0x31e bit style (<= 0x27); LogMessage 10549; reader 0x9e6b70 tests Glasses(+0x22) style",
                login="PlayerSetup 0x2fd (5 B, bit = GlassesStyle) MEASURED-STATIC copy 0x9df7e6", supported="no"),
}
USE_PATH = {
    "outfit-piece": dict(path="equip from bag/armoury (client InventoryModify -> rules EquipInto)", support="yes (ClientInventory.EquipInto: slot, ClassJobCategory, level); EquipRestriction (race/sex) is NOT checked by the rules, the client refuses itself (INF)"),
    "mount": dict(path="client 473 type 13 {Mount row} -> rules Mount -> 814 Mount", support="yes once the row is in ClientTravelState.Mounts (E19 MEASURED mount accepted)"),
    "minion": dict(path="client ClientTrigger 102 {Companion row} -> server ActorControl 270 {row} from the player; CT 103 -> AC 270 {0}",
                   support="no -> new store_flow.minion_steps (REF Kawari ClientTrigger SummonMinion/DespawnMinion + AC MinionSpawnControl; MS case 0xa745be on the source character +0x6c8; CT 102 sender 0x89adb8)"),
    "emote": dict(path="client CT 500 {emote} -> server ActorControlTarget 290 echo", support="yes (bridge CT_EMOTE echo, E19); the client gates the emote by its UnlockLink bit"),
    "hairstyle": dict(path="aesthetician (CustomTalk CmnDefBeautySalon 148 / inn crystal bell) scenes 0->1->2(yield 27 customize)->3",
                      support="no -> new store_flow.BeautySalonFlow (REF Kawari CmnDefBeautySalon_00148.lua) + rules StoreSetCustomize; the bell/aesthetician placement is not in any npcs/<T>.json (no inn room yet)"),
    "facewear": dict(path="client CT 455 {slot, Glasses row} -> server ActorControl 944 {slot, Glasses row} from the player",
                     support="no -> new store_flow.glasses_steps (REF Kawari EquipGlasses/SetGlasses; MS case 0xa7ff25 writes character +0x6e8; CT 455 sender 0x86ea23)"),
    "orchestrion": dict(path="orchestrion player (inn room / housing furnishing): unlock list shows the roll",
                        support="unlock only; playback needs an orchestrion object (no inn room, no housing on this route) and its BGM request is untraced: GAP"),
}


def r_verdict_keep(v):
    return v


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main(out_path):
    global OUT_DIR
    OUT_DIR = os.path.dirname(os.path.abspath(out_path)).replace("\\", "/")
    v = json.load(open(VERIFIED, encoding="utf-8"))
    it, _ = pickle.load(open(W + "item.pkl", "rb"))
    ia = pickle.load(open(W + "ia.pkl", "rb"))
    aux = pickle.load(open(W + "aux.pkl", "rb"))
    items = {r["id"]: r for r in json.load(open(ROOT + "/data/original-client/items/items.json", encoding="utf-8"))["rows"]}
    mounts = {m["mountId"]: m for m in json.load(open(ROOT + "/data/original-client/travel/mounts.json", encoding="utf-8"))["mounts"]}
    comp, _ = by_src("Companion", schema=False)
    orch, _ = by_src("Orchestrion", schema=False)
    glasses, _ = by_src("Glasses", schema=False)
    gstyle, _ = by_src("GlassesStyle", schema=False)
    emote, _ = by_src("Emote", schema=False)
    link_logs = {(ia.get((it.get(i, {}).get(30) or 0), {}).get(5 + 1) or 0) for i in it if ia.get((it.get(i, {}).get(30) or 0), {}).get(4) == 2633}
    logm, _ = by_src("LogMessage", schema=False, ids={609, 610, 3430, 4659, 5211, 10549, 1946, 5282, 1268, 1269} | (link_logs - {0}))

    def item_name(i, fallback):
        """E21 rule 8: TC Item col 9 Name; when it is empty or SeString markup residue (\\x02 control, or a spilled description tail beginning with a
        closing bracket/period - the pickle has the control bytes stripped) use col 0 Singular. Item 12066: col 9 = 「」。<NewLine>人工製作的卡邦庫爾…」."""
        r = it.get(i, {})
        n = r.get(9)
        if not n or "\x02" in n or n[0] in "」』）)。，":
            return r.get(0) or fallback
        return n

    def text(row):
        return next((x for x in row.values() if isinstance(x, str) and x), "")

    def ia_of(i):
        a = it.get(i, {}).get(30) or 0
        r = ia.get(a, {}) if a else {}
        return a, r.get(4) or 0, [r.get(5) or 0, r.get(6) or 0, r.get(7) or 0]

    def unlock_for(i, a_type, data, addl):
        u = UNLOCK[a_type]
        unl = dict(kind=u["kind"], acs=u["acs"], acsArgs=u["acsArgs"], exe=u["ms"], login=u["login"])
        if a_type == 1322:
            m = mounts.get(data[0]) or {}
            unl.update(sheet="Mount", row=data[0], name=m.get("name"), order=m.get("order"), eligible=bool(m.get("eligible")),
                       args=[m.get("order"), 1, data[0]])
            okrow = bool(m.get("eligible")) and m.get("order") is not None and 0 <= m["order"] <= 0x147   # order 0 is valid (專屬陸行鳥)
        elif a_type == 853:
            unl.update(sheet="Companion", row=data[0], name=text(comp.get(data[0], {})), args=[data[0], 1], bitIndex=data[0])
            okrow = 0 < data[0] < 71 * 8
        elif a_type == 2633:
            lt = text(logm.get(data[1], {})) if data[1] in logm else ""
            holes = lt.count("「」")
            by_link = [k for k, r in sorted(emote.items()) if r.get(23) == data[0]]
            lp = ([data[2]] if data[2] else by_link)[:holes] if holes else []
            unl.update(sheet="UnlockLink", row=data[0], logMessage=data[1], logText=lt or None, logParams=lp,
                       logParamsNote="SHEET: one Emote row per 「」 in the LogMessage text; Data2, else the Emote rows whose col 23 (UnlockLink) = link",
                       emoteRow=data[2] or None, emoteName=text(emote.get(data[2], {})) if data[2] else None,
                       emotesOfLink=[dict(row=k, name=text(emote[k])) for k in by_link], args=[data[0], 1], bitIndex=data[0])
            okrow = 0 < data[0] < 92 * 8
        elif a_type == 25183:
            unl.update(sheet="Orchestrion", row=addl, name=text(orch.get(addl, {})), args=[addl, 1, i], bitIndex=addl)
            okrow = 1 <= addl <= 0x314
        else:   # 37312
            g = glasses.get(addl, {})
            style = g.get(1) or 0
            unl.update(sheet="Glasses", row=addl, name=text(g), glassesStyle=style, styleName=text(gstyle.get(style, {})), args=[style, 1], bitIndex=style,
                       styleNote="INF: Glasses col 1 = style (data pattern: 12 colour rows share one value; exe reader 0x9e6b70 reads Glasses +0x22)")
            okrow = addl in glasses and 0 <= style <= 0x27   # style 0 = GlassesStyle row 0 橢圓眼鏡 (SHEET)
        return unl, okrow

    P = json.load(open(PRICES_JSON, encoding="utf-8"))
    pitems, cat_mean = P["items"], P["meta"]["category_mean_usd"]
    out, out_ids, excluded = [], set(), []
    name_fixed = []
    gcscrip = {}
    for rid, subs in sub_rows("GCScripShopItem").items():
        for sr in subs:
            gcscrip.setdefault(sr.get(0), []).append((rid, sr["SubRow"], sr.get(2), sr.get(3)))

    for r in v["items"]:
        i = r["item"]
        verdict = r["verdict"]
        why = None
        if verdict == "unknown" and i in GIFT_FROM_UNKNOWN:
            verdict = "sell-gift"; why = "owner 2026-12-07: gift/promotion/event-only (unknown row whose description names a gift)"
        elif verdict == "keep-original-source" and i in GIFT_FROM_KEEP:
            verdict = "sell-gift"; why = GIFT_FROM_KEEP[i]
        if verdict not in ("sell", "sell-gift"):
            reason = r.get("sourceStrength") or verdict
            if verdict == "unknown" and i in FADED_ROLLS:
                reason = "resolved-out: no ItemAction (nothing to unlock); description '在雲海找到的陳舊樂譜' = exploration loot, not an unlock item"
            elif verdict == "unknown" and not (items.get(i) or {}).get("name"):
                reason = "blank TC Item row (owner 2026-12-07: the 278 blank rows are not sold)"
            excluded.append(dict(item=i, name=r.get("name") or "", kind=r.get("kind"), verdict=verdict, reason=reason))
            continue
        row = items.get(i)
        if row is None:
            excluded.append(dict(item=i, name=r.get("name"), kind=r.get("kind"), verdict="error", reason="not in items.json")); continue
        kind = {"face-paint": "facewear"}.get(r["kind"], r["kind"])
        nm = item_name(i, row["name"])
        if nm != row["name"]:
            name_fixed.append(dict(item=i, itemsJson=row["name"], name=nm))
        pr = pitems.get(str(i))
        if pr is not None and pr.get("promo_kind") in NORMAL_PLAY:     # rule 3
            excluded.append(dict(item=i, name=nm, kind=kind, verdict="normal-play", reason=NORMAL_PLAY[pr["promo_kind"]] + " [promo_kind=%s; %s]" % (pr["promo_kind"], pr.get("promo_sources"))))
            continue
        if pr is not None and pr.get("real_price") is not None:     # rules 1, 2, 6: real store price (per piece for sets)
            usd = pr["real_price"] / pr["pieces"] if pr.get("is_set") and pr.get("pieces") else pr["real_price"]
            price, basis = crystals(usd), "real store price" + (" / set size %d" % pr["pieces"] if pr.get("is_set") and pr.get("pieces") else "")
            verdict = "sell"
            if pr["status"] != "store":
                basis += " (status %s)" % pr["status"]
        elif pr is not None:       # rule 4/5: promo / CE / merch / pre-order / unresolved stay on sale at category mean
            usd = cat_mean[kind]
            price = crystals(usd)
            unresolved = pr.get("promo_kind") == "unknown/no-record"
            basis = "category mean (promo/CE)" + ("; unresolved: no price record" if unresolved else "")
            verdict = "sell-gift"
        else:                      # hairstyle / orchestrion: no real-world data
            usd, price, basis, verdict = None, PRICES[kind], "IC category price (no real-world price data)", r_verdict_keep(verdict)
        a_row, a_type, data = ia_of(i)
        addl = it.get(i, {}).get(14) or 0          # Item col 14 = AdditionalData (SHEET; 23333 -> Orchestrion 242, 44261 -> Glasses 25)
        e = dict(item=i, name=nm, category=kind, price=price, currency=CURRENCY,
                 priceRule=PRICE_RULE if pr is not None else "IC category price (docs/original-client-store.md 改編設計 4); no real-world data for this category",
                 priceBasis=basis, usd=None if usd is None else round(usd, 4),
                 verdict=verdict, label="改編 (adapted store; not the official online store)")
        ev = dict(verifiedBy="work/lane-store-verify/verify.py", verifiedVerdict=r["verdict"], tablesChecked=len(v["tablesChecked"]))
        pe = r.get("positiveEvidence")
        if isinstance(pe, dict):
            ev["positive"] = pe.get("type"); ev["fittingShop"] = pe.get("evidence")
        elif pe:
            ev["positive"] = pe
        if why:
            ev["giftReason"] = why
        if pr is not None:
            e["real_price"] = pr.get("real_price")
            e["source_url"] = pr.get("source_url")
            e["tier"] = pr.get("tier")
            e["confidence"] = pr.get("confidence")
            e["promo_kind"] = pr.get("promo_kind")
            e["priceStatus"] = pr.get("status")
            if pr.get("is_set"):
                e["setName"], e["setPieces"] = pr.get("set_name"), pr.get("pieces")
            if basis.startswith("category mean") and "unresolved" in basis:
                e["priceUnresolved"] = True
        e["evidence"] = ev
        e["use"] = dict(itemAction=a_row, itemActionType=a_type, data=data, additionalData=addl)
        if kind == "outfit-piece":
            e["equip"] = dict(slots=row.get("slots", []), cjc=row.get("cjc"), lvEquip=row.get("lvEquip"), restrict=row.get("restrict"),
                              unique=bool(row.get("unique")), mainModel=row.get("mainModel"))
            e["unlock"] = None
            ok = bool(row.get("slots")) and int(row.get("mainModel") or 0) != 0
            e["serverPath"] = "deliver item -> player equips it (no unlock)"
            e["supportedNow"] = dict(purchase=False, use=True, note=USE_PATH[kind]["support"])
            e["functional"] = "expected" if ok else "check: no slot/model"
        else:
            u = UNLOCK.get(a_type)
            if u is None:
                excluded.append(dict(item=i, name=row["name"], kind=kind, verdict="error", reason="ItemAction type %s has no unlock path" % a_type)); continue
            unl, okrow = unlock_for(i, a_type, data, addl)
            e["unlock"] = unl
            e["serverPath"] = ("item-use (473 type 2) -> rules StoreUseItem consumes 1 and records the unlock -> front sends Effect + ACS %d %s; "
                               "login: %s" % (u["acs"], u["acsArgs"], u["login"]))
            e["supportedNow"] = dict(purchase=False, use=False, note="current Program.ItemUse refuses: item-actions.json has only ItemAction types 847/848/844 ('no-item-action'); " + u["supported"])
            up = USE_PATH["emote" if (kind == "emote") else kind]
            e["afterUnlock"] = dict(path=up["path"], support=up["support"])
            e["functional"] = ("expected" if okrow else "check: unlock argument out of the client range") + (
                "" if kind in ("mount", "emote") else "; usage path new in this lane (see afterUnlock)")
            if kind == "hairstyle":
                e["functional"] = "unlock expected; NOT usable until an aesthetician event exists (BeautySalonFlow is REF-only, default off)"
            if kind == "orchestrion":
                e["functional"] = "unlock expected (shows in the orchestrion list); playback GAP (no orchestrion object on this route)"
        e["onSale"] = kind not in HELD
        if kind in HELD:
            e["held"] = HELD[kind]
        out.append(e); out_ids.add(i)

    # ---------------------------------------------------------------- try-on sets (FittingShopItemSet >= 1,000,000)
    sold = {e["item"]: e for e in out}
    sets = []
    for sid, s in sorted(aux["fit_sets"].items()):
        pieces = [dict(item=p, sold=p in sold) for p in s["items"]]
        sp = [p["item"] for p in pieces if p["sold"]]
        if not sp:
            continue
        sets.append(dict(set=sid, name=s["name"] or "", pieces=pieces, price=sum(sold[p]["price"] for p in sp),
                         rule="IC: whole-set press buys every sold piece not owned yet; price = sum of those pieces; keep-out pieces are skipped"))

    # ---------------------------------------------------------------- EquipRaceCategory rows used by sold outfits (SHEET: cols 0..7 = race 1..8, col 8 male, col 9 female)
    erc_rows = sorted({int(e["equip"]["restrict"] or 1) for e in out if e.get("equip")})
    erc, _ = by_src("EquipRaceCategory", schema=False, ids=set(erc_rows))
    equip_race = {str(k): [bool(erc[k].get(c)) for c in range(10)] for k in erc_rows if k in erc}

    # ---------------------------------------------------------------- summary and checks
    cnt = collections.Counter((e["category"], e["verdict"]) for e in out)
    by_cat = collections.Counter(e["category"] for e in out)
    exc_cnt = collections.Counter(x["reason"] if x["verdict"] in ("unknown", "error") else x["verdict"] for x in excluded)
    total_price = sum(e["price"] for e in out)
    problems = [dict(item=e["item"], name=e["name"], functional=e["functional"]) for e in out if e["functional"].startswith("check")]
    doc = dict(
        schema=1, generated="2026-12-08", label="改編 水晶商城 catalogue; engineering data, nothing verified in the client",
        currency=dict(item=CURRENCY, name=items[CURRENCY]["name"], note="SHEET: ui 100 (currency), stack 20000"),
        sources={p: sha(p) for p in (PRICES_JSON, VERIFIED, ROOT + "/data/original-client/items/items.json", ROOT + "/data/original-client/travel/mounts.json")},
        prices=dict(PRICES, note="legacy IC per-category prices; item prices are per entry (priceBasis). Used only for hairstyle/orchestrion (no real-world data)"), priceRule=PRICE_RULE, categoryMeanUsd=cat_mean, nameFallbacks=name_fixed, counts=dict(sold=len(out), byCategory=dict(by_cat), byCategoryVerdict={"%s/%s" % k: n for k, n in cnt.items()},
                                   excluded=len(excluded), excludedReasons=dict(exc_cnt), sets=len(sets), wholeCataloguePrice=total_price),
        unlockPaths={str(k): v for k, v in UNLOCK.items()}, usePaths=USE_PATH, problems=problems,
        held=HELD, onSale=sum(1 for e in out if e["onSale"]),
        equipRaceCategory=equip_race, equipRaceCategoryNote="SHEET EquipRaceCategory: [race1..race8, male, female]; Item EquipRestriction = row; gender 0 male / 1 female (StarterGear)",
        items=sorted(out, key=lambda e: (e["category"], e["item"])), sets=sets,
        excluded=sorted(excluded, key=lambda x: x["item"]))
    os.makedirs(OUT_DIR, exist_ok=True)
    json.dump(doc, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # every TC item with one of the five unlock ItemAction types (sold or not): a dropped or quest-reward unlock item must work as well
    unl_all, unl_bad = {}, []
    for i, row in sorted(it.items()):
        a_row, a_type, data = ia_of(i)
        if a_type not in UNLOCK:
            continue
        addl = row.get(14) or 0
        unl, okrow = unlock_for(i, a_type, data, addl)
        unl["item"] = i; unl["itemName"] = (items.get(i) or {}).get("name") or ""
        if not okrow:
            unl_bad.append(dict(item=i, name=unl["itemName"], kind=unl["kind"], row=unl.get("row"), args=unl.get("args")))
            continue
        unl_all[str(i)] = unl
    ucnt = collections.Counter(u["kind"] for u in unl_all.values())
    json.dump(dict(schema=1, generated="2026-12-08", label="unlock item table for item use (SHEET Item col 30 ItemAction -> ItemAction type/data; Item col 14 AdditionalData)",
                   counts=dict(ucnt), outOfRange=unl_bad, items=unl_all,
                   glassesRowStyle={str(r): (g.get(1) or 0) for r, g in sorted(glasses.items()) if r > 0},
                   glassesRowStyleNote="SHEET Glasses col 1 for every row (CT 455 names a Glasses row; the unlock bit is its style)"),
              open(OUT_DIR + "/unlock-items.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("unlock-items", len(unl_all), dict(ucnt), "out of range", len(unl_bad), unl_bad[:8])
    # owner-facing list for the chat purchase path (non-gear items are not in the try-on window)
    md = ["# 水晶商城 商品一覽（改編）", "", "由 work/lane-store-impl/tools/build_catalogue.py 產生。名稱為 TC 表原文。價格單位：戰利水晶（Item 36656）。",
          "時裝單件在旅館床「幻想試穿」內按鈕購買；其他類別在聊天輸入 `store buy <編號或名稱>` 購買（改編）。", ""]
    for cat in ("mount", "minion", "emote", "hairstyle", "facewear", "orchestrion", "outfit-piece"):
        rows = [e for e in doc["items"] if e["category"] == cat]
        md += ["## %s（%d，%s）" % (cat, len(rows), "價格見各項"), ""]
        if cat in HELD:
            md += ["（暫停販售：%s）" % HELD[cat], ""]
        md += ["- %d %s %d%s" % (e["item"], e["name"], e["price"], "（贈品類）" if e["verdict"] == "sell-gift" else "") for e in rows] + [""]
    open(OUT_DIR + "/catalogue-by-category.md", "w", encoding="utf-8").write("\n".join(md))
    print("onSale", doc["onSale"], "equipRace", equip_race)
    print("sold", len(out), dict(by_cat), "excluded", len(excluded), dict(exc_cnt), "sets", len(sets), "total", total_price)
    print("problems", len(problems), problems[:10])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=ROOT + "/work/e21/pricing/catalogue.json")
    main(ap.parse_args().out)
