"""E21 mounts research: work/e21/mounts/mount-actions.json (deterministic; read-only sources).

Reads the TC sheet export D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd (read-only) with its own minimal EXH/EXD reader.
Column NAMES are references (EXDSchema; see FIELDS below and NOTES.md); every name is pinned to the EXH column index, type and data
offset of the local TC header and asserted at run time, so a layout change fails loudly instead of mislabelling.
Index convention used everywhere in the output: `exh` = column index in the EXH definition order (SaintCoinach / _msq_schema `src`);
`phys` = position after sorting by (offset, type) (what tools/job_audit/local_excel.py calls Column<N> when no schema is given).

Other read-only inputs: data/original-client/store/catalogue.json, data/original-client/store/unlock-items.json,
data/original-client/quests/unlocks.json, data/original-client/travel/mounts.json (only to report its canFly discrepancy).

Run: C:/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe -I -B work/e21/mounts/gen_mount_actions.py
"""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path("D:/Download/remake")
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
OUT = ROOT / "work/e21/mounts/mount-actions.json"
FMT = {2: ">b", 3: ">B", 4: ">h", 5: ">H", 6: ">i", 7: ">I", 9: ">f"}
TYPE_NAME = {0: "str", 2: "i8", 3: "u8", 4: "i16", 5: "u16", 6: "i32", 7: "u32", 9: "f32"}
for _b in range(8):
    TYPE_NAME[25 + _b] = "bit%d" % _b

EXDSCHEMA_PINNED = ("work/world-evidence-pack/v2/research_completion/combat_stats/repositories/xivdev__EXDSchema/source/<Sheet>.yml "
                    "(xivdev/EXDSchema commit 6a5085f56918e526c457fd3e9dfd27d3572c72a7)")
EXDSCHEMA_LATEST = "https://raw.githubusercontent.com/xivdev/EXDSchema/latest/<Sheet>.yml (fetched 2026-12-08)"

# name -> (exh index, type, offset); asserted against the local EXH. Mount names: EXDSchema latest (= tools/engine_route/travel_schemas/Mount.yml);
# `alt` = the pinned-commit name where it differs.
FIELDS = {
    "Mount": {
        "Singular": (0, 0, 0), "Plural": (2, 0, 4), "Adjective": (1, 2, 8), "PossessivePronoun": (3, 2, 9), "StartsWithVowel": (4, 2, 10),
        "Countability": (5, 2, 11), "Pronoun": (6, 2, 12), "Article": (7, 2, 13),
        "WhistlePath": (18, 0, 16), "Unknown2": (19, 0, 20), "DismountSCDPath": (20, 0, 24),
        "ModelChara": (8, 6, 28), "EquipHead": (25, 6, 32), "EquipBody": (26, 6, 36), "EquipLeg": (27, 6, 40), "EquipFoot": (28, 6, 44),
        "MoveControl": (9, 5, 48), "RideBGM": (17, 5, 50), "Icon": (30, 5, 52), "UIPriority": (31, 5, 54), "MountAction": (38, 5, 56),
        "GroundTiltParam": (48, 5, 58), "FlightSwimTiltParam": (49, 5, 60), "RiderGroundTiltParam": (50, 5, 62), "RiderFlightSwimTiltParam": (52, 5, 64),
        "Order": (29, 4, 66), "FlyingCondition": (10, 3, 68), "FlyUpDownAngle": (11, 3, 69), "Unknown6": (12, 3, 70), "Unknown7": (13, 3, 71),
        "FlyingMoveVfx": (14, 3, 72), "GlideVFX": (15, 3, 73), "MountCustomize": (16, 3, 74), "ExitMoveDist": (21, 3, 75), "ExitMoveSpeed": (22, 3, 76),
        "RadiusRate": (32, 3, 77), "BaseMotionSpeed_Run": (34, 3, 78), "BaseMotionSpeed_Walk": (35, 3, 79), "BaseMotionSpeed_Swim": (36, 3, 80),
        "ExtraSeats": (37, 3, 81), "Unknown10": (44, 3, 82), "Unknown11": (45, 3, 83),
        "Unknown12": (23, 25, 84), "IsEmote": (24, 26, 84), "Unknown20": (33, 27, 84), "IsAirborne": (39, 28, 84), "ExHotbarEnableConfig": (40, 29, 84),
        "UseEP": (41, 30, 84), "Unknown13": (42, 31, 84), "IsImmobile": (43, 32, 84), "Unknown14": (46, 25, 85), "HideHeadgear": (47, 26, 85),
        "OwnerGroundTiltEnable": (51, 27, 85), "OwnerGroundFlySwimEnable": (53, 28, 85),
    },
    "MountAction": {"Action%d" % i: (i, 5, 2 * i) for i in range(6)},
    "MountTransient": {"Description": (0, 0, 0), "DescriptionEnhanced": (1, 0, 4), "Tooltip": (2, 0, 8)},
    "MountFlyingCondition": {},
    "BGM": {"File": (0, 0, 0)},
    "ActionCategory": {"Name": (0, 0, 0)},
    # Action names: tools/job_audit/schemas/Action.yml with the project's validated Unknown28 adaptation (tools/job_audit/local_excel.py)
    "Action": {
        "Name": (0, 0, 0), "Icon": (2, 5, 8), "VFX": (6, 5, 10), "ActionTimelineHit": (8, 5, 12), "Cast100ms": (37, 5, 20), "Recast100ms": (39, 5, 22),
        "Omen": (53, 5, 28), "AnimationEnd": (7, 4, 32), "ActionCategory": (3, 3, 34), "AnimationStart": (5, 3, 36), "CastType": (27, 3, 40),
        "EffectRange": (28, 3, 41), "CooldownGroup": (40, 3, 46), "AdditionalCooldownGroup": (41, 3, 47), "MaxCharges": (42, 3, 48),
        "ClassJob": (10, 2, 55), "Range": (14, 2, 56),
        "CanTargetSelf": (15, 27, 59), "CanTargetParty": (16, 28, 59), "CanTargetAlliance": (17, 29, 59), "CanTargetHostile": (18, 30, 59),
        "CanTargetAlly": (19, 31, 59), "TargetArea": (21, 25, 60), "IsPvP": (55, 26, 61), "CanUseWhileMounted": (65, 27, 62), "IsPlayerAction": (67, 29, 62),
    },
    "ActionTimeline": {"Key": (6, 0, 0)},
    "ActionCastTimeline": {"Name": (0, 5, 0), "VFX": (1, 5, 2)},
    # Emote bit names: EXDSchema latest (UsableWhenMounted ...); the pinned commit calls them Unknown1..4/HasCancelEmote/Unknown6
    "Emote": {
        "Name": (0, 0, 0), "TextCommand": (19, 6, 8), "ActionTimeline0": (1, 5, 12), "ActionTimeline4": (5, 5, 20), "Order": (18, 5, 26),
        "EmoteCategory": (11, 3, 36), "EmoteMode": (12, 3, 37),
        "UsableWhenMounted": (8, 25, 38), "UsableWhenSwimming": (9, 26, 38), "UsableWhenDiving": (10, 27, 38), "DontSetEmoteMode": (13, 28, 38),
        "Unknown5": (14, 29, 38), "UsableWhenFishing": (15, 30, 38), "DrawsWeapon": (16, 31, 38), "SheathesWeapon": (17, 32, 38),
    },
    "EmoteCategory": {"Name": (0, 0, 0)},
    "Item": {"Singular": (0, 0, 0), "Name": (9, 0, 12), "ItemAction": (30, 5, 142)},
    "ItemAction": {"Type": (4, 5, 0), "Data0": (5, 5, 2)},
    # Quest reward columns: the same exh indices tools/story/build_msq.py checks (GilReward 1442, Reward 1452..1458, OptionalItemReward 1480..1484)
    "Quest": dict({"Name": (0, 0, 0), "Id": (1, 0, 2420), "ItemRewardType": (1451, 3, 2374), "OtherReward": (1505, 3, 2401)},
                  **{"Reward%d" % i: (1452 + i, 7, 2304 + 4 * i) for i in range(7)},
                  **{"OptionalItemReward%d" % i: (1480 + i, 7, 2332 + 4 * i) for i in range(5)}),
    "QuestRewardOther": {"Icon": (0, 7, 4), "Name": (1, 0, 0)},
}
PINNED_ALT = {"Mount": {"Countability": "Unknown0", "WhistlePath": "Unknown1", "Unknown2": "Unknown2", "DismountSCDPath": "Unknown3",
                        "GroundTiltParam": "Unknown_70_1", "FlightSwimTiltParam": "Unknown_70_2", "RiderGroundTiltParam": "Unknown16",
                        "RiderFlightSwimTiltParam": "Unknown17", "FlyUpDownAngle": "Unknown5", "FlyingMoveVfx": "IsFlying", "GlideVFX": "Unknown8",
                        "BaseMotionSpeed_Swim": "Unknown9", "HideHeadgear": "Unknown15", "OwnerGroundTiltEnable": "Unknown18",
                        "OwnerGroundFlySwimEnable": "Unknown19"},
              "Emote": {"UsableWhenMounted": "Unknown1", "UsableWhenSwimming": "Unknown2", "UsableWhenDiving": "Unknown3", "DontSetEmoteMode": "Unknown4",
                        "UsableWhenFishing": "HasCancelEmote", "DrawsWeapon": "DrawsWeapon", "SheathesWeapon": "Unknown6"}}
ITEMACTION_MOUNT = 1322     # Sapphire Common.h ItemActionType::ItemActionMount = 1322 (REFERENCE); used by data/original-client/store too
SOURCES = []


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text(raw):
    return re.sub(rb"\x02[^\x03]*\x03", b"", raw).decode("utf-8", "replace")


class Sheet:
    def __init__(self, name):
        self.name = name
        h = EXD / (name + ".exh")
        b = h.read_bytes()
        assert b[:4] == b"EXHF", name
        self.fixed, ncol, npage, nlang = struct.unpack_from(">HHHH", b, 6)
        self.cols = [struct.unpack_from(">HH", b, 0x20 + 4 * i) for i in range(ncol)]
        base = 0x20 + 4 * ncol
        self.pages = [struct.unpack_from(">I", b, base + 8 * i)[0] for i in range(npage)]
        self.langs = [struct.unpack_from("<H", b, base + 8 * npage + 2 * i)[0] for i in range(nlang)]
        self.phys = {src: k for k, (src, _) in enumerate(sorted(enumerate(self.cols), key=lambda it: (it[1][1], it[1][0])))}
        self.fields = FIELDS[name]
        for fname, (src, typ, off) in self.fields.items():
            got = self.cols[src]
            if got != (typ, off):
                raise SystemExit("%s.%s: expected exh %d type %d offset %d, EXH has %s" % (name, fname, src, typ, off, got))
        SOURCES.append({"file": str(h), "sha256": sha(h)})
        self._rows = None

    def rows(self):
        if self._rows is None:
            self._rows = {}
            for page in self.pages:
                p = EXD / ("%s_%d_tc.exd" % (self.name, page))
                if not (8 in self.langs and p.exists()):
                    p = EXD / ("%s_%d.exd" % (self.name, page))
                d = p.read_bytes()
                SOURCES.append({"file": str(p), "sha256": hashlib.sha256(d).hexdigest()})
                isz = struct.unpack_from(">I", d, 8)[0]
                for rid, off in struct.iter_unpack(">II", d[32:32 + isz]):
                    size, sub = struct.unpack_from(">IH", d, off)
                    assert sub == 1, (self.name, rid)
                    body = d[off + 6: off + 6 + size]
                    v = {}
                    for fname, (src, typ, o) in self.fields.items():
                        if typ == 0:
                            raw = body[self.fixed + struct.unpack_from(">I", body, o)[0]:].split(b"\0", 1)[0]
                            v[fname] = text(raw)
                            if b"\x02" in raw:
                                v[fname + "RawHex"] = raw.hex()
                        elif typ >= 25:
                            v[fname] = bool(body[o] >> (typ - 25) & 1)
                        else:
                            v[fname] = struct.unpack_from(FMT[typ], body, o)[0]
                    self._rows[rid] = v
        return self._rows

    def evidence(self):
        alt = PINNED_ALT.get(self.name, {})
        return {f: dict({"exh": s, "phys": self.phys[s], "type": TYPE_NAME[t], "offset": o}, **({"pinnedName": alt[f]} if f in alt and alt[f] != f else {}))
                for f, (s, t, o) in sorted(self.fields.items(), key=lambda kv: (kv[1][2], kv[1][1]))}


def load(path):
    p = ROOT / path
    SOURCES.append({"file": str(p), "sha256": sha(p)})
    return json.loads(p.read_text("utf-8"))


def main():
    S = {n: Sheet(n) for n in ("Mount", "MountAction", "MountTransient", "BGM", "ActionCategory", "Action", "ActionTimeline", "ActionCastTimeline",
                               "Emote", "EmoteCategory", "Item", "ItemAction", "Quest", "QuestRewardOther")}
    mount, mact, mtrans, bgm = (S[n].rows() for n in ("Mount", "MountAction", "MountTransient", "BGM"))
    acat, atl, act_cast = S["ActionCategory"].rows(), S["ActionTimeline"].rows(), S["ActionCastTimeline"].rows()
    action_ids = sorted({r["Action%d" % i] for r in mact.values() for i in range(6)} - {0})
    action = S["Action"].rows()
    item, itemaction, quest, qro = S["Item"].rows(), S["ItemAction"].rows(), S["Quest"].rows(), S["QuestRewardOther"].rows()

    def tl(i):
        return {"id": i, "key": atl.get(i, {}).get("Key")} if i else None

    def action_entry(aid):
        a = action[aid]
        ct = act_cast.get(a["AnimationStart"]) if a["AnimationStart"] else None
        return {
            "id": aid, "name": a["Name"], "actionCategory": a["ActionCategory"], "actionCategoryName": acat.get(a["ActionCategory"], {}).get("Name"),
            "cast100ms": a["Cast100ms"], "recast100ms": a["Recast100ms"], "cooldownGroup": a["CooldownGroup"],
            "additionalCooldownGroup": a["AdditionalCooldownGroup"], "maxCharges": a["MaxCharges"],
            "animationEnd": tl(a["AnimationEnd"]) if a["AnimationEnd"] > 0 else a["AnimationEnd"],
            "animationStart": {"actionCastTimeline": a["AnimationStart"], "actionTimeline": tl(ct["Name"]) if ct else None, "vfx": ct["VFX"] if ct else None}
            if a["AnimationStart"] else None,
            "actionTimelineHit": tl(a["ActionTimelineHit"]), "vfx": a["VFX"], "omen": a["Omen"], "icon": a["Icon"],
            "castType": a["CastType"], "effectRange": a["EffectRange"], "range": a["Range"], "targetArea": a["TargetArea"],
            "canTarget": {k: a["CanTarget" + k] for k in ("Self", "Party", "Alliance", "Hostile", "Ally")},
            "canUseWhileMounted": a["CanUseWhileMounted"], "isPlayerAction": a["IsPlayerAction"], "isPvP": a["IsPvP"], "classJob": a["ClassJob"],
        }

    actions = {aid: action_entry(aid) for aid in action_ids}

    # unlock items: Item.ItemAction -> ItemAction Type 1322, Data0 = Mount row
    unlock_items = {}
    for iid in sorted(item):
        ia = item[iid]["ItemAction"]
        if ia and ia in itemaction and itemaction[ia]["Type"] == ITEMACTION_MOUNT:
            unlock_items.setdefault(itemaction[ia]["Data0"], []).append(iid)
    item_to_mount = {i: m for m, its in unlock_items.items() for i in its}

    # quest rewards that are mount unlock items
    quest_item = {}
    other17 = []
    for qid in sorted(quest):
        q = quest[qid]
        cols = (["Reward%d" % i for i in range(7)] if q["ItemRewardType"] in (1, 3, 5) else []) + ["OptionalItemReward%d" % i for i in range(5)]
        for c in cols:
            if q[c] in item_to_mount:
                quest_item.setdefault(item_to_mount[q[c]], []).append({"questId": qid, "questName": q["Name"], "column": c, "item": q[c],
                                                                     "itemName": item[q[c]]["Name"]})
        if q["OtherReward"] == 17:
            other17.append({"questId": qid, "questName": q["Name"]})

    cat = load("data/original-client/store/catalogue.json")
    store = {}
    for e in cat["items"]:
        if e.get("category") == "mount":
            store[e["item"]] = {"verdict": e["verdict"], "price": e.get("price"), "currency": e.get("currency")}
    for e in cat["excluded"]:
        if e.get("kind") == "mount":
            store[e["item"]] = {"verdict": "excluded:" + e["verdict"], "reason": e.get("reason")}
    ui = load("data/original-client/store/unlock-items.json")["items"]
    unl = load("data/original-client/quests/unlocks.json")["sets"]["mounts"]
    travel = load("data/original-client/travel/mounts.json")
    travel_canfly = {m["mountId"]: m["canFly"] for m in travel["mounts"]}

    mounts = []
    for rid in sorted(mount):
        m = mount[rid]
        if not m["Singular"]:
            continue
        mrow = m["MountAction"]
        alist = [mact[mrow]["Action%d" % i] for i in range(6)] if mrow in mact else []
        srcs = []
        items_out = []
        for iid in unlock_items.get(rid, []):
            st = store.get(iid)
            u = ui.get(str(iid))
            items_out.append({"item": iid, "name": item[iid]["Name"], "store": st, "unlockItemsJsonRow": u["row"] if u else None})
            if st and st["verdict"] in ("sell", "sell-gift"):
                srcs.append({"source": "store", "evidence": "data/original-client/store/catalogue.json items[] item %d verdict %s price %s" % (iid, st["verdict"], st["price"])})
            elif st:
                srcs.append({"source": "other", "evidence": "catalogue.json excluded item %d: %s (%s); original acquisition route not resolved here" % (iid, st["verdict"], st.get("reason"))})
        for q in quest_item.get(rid, []):
            srcs.append({"source": "quest", "evidence": "TC Quest %d %s %s = item %d (%s) -> ItemAction 1322 -> Mount %d" % (q["questId"], q["questName"], q["column"], q["item"], q["itemName"], rid)})
        if rid == 1:
            srcs.append({"source": "quest", "confidence": "context",
                         "evidence": "data/original-client/quests/unlocks.json sets.mounts lists %s (QuestRewardOther 17 / HOW_TO_CHOCOBO); Quest exh 1505 == 17 on %d TC rows "
                                     "(QuestRewardOther 17 text '%s'). The item-column join above is the sheet-backed evidence." % (
                                         [q["questId"] for q in unl["quests"]] if isinstance(unl, dict) and "quests" in unl else [q.get("questId") for q in unl],
                                         len(other17), qro.get(17, {}).get("Name"))})
        if not srcs:
            if unlock_items.get(rid):
                srcs.append({"source": "unknown", "evidence": "unlock item(s) %s exist (ItemAction 1322) but are neither a TC Quest item reward nor in the store catalogue "
                                                              "(sold or excluded): retail route (duty, achievement, vendor, event ...) not resolved here" % unlock_items[rid]})
            else:
                srcs.append({"source": "unknown", "evidence": "no Item with ItemAction 1322 -> this row (no unlock item in the TC sheets)"})
        flags = {f: m[f] for f in ("IsEmote", "IsAirborne", "ExHotbarEnableConfig", "UseEP", "IsImmobile", "HideHeadgear", "Unknown12", "Unknown20",
                                    "Unknown13", "Unknown14", "OwnerGroundTiltEnable", "OwnerGroundFlySwimEnable")}
        mounts.append({
            "id": rid, "name": m["Singular"], "nameRawHex": m.get("SingularRawHex"), "order": m["Order"], "uiPriority": m["UIPriority"], "icon": m["Icon"],
            "eligible": m["Order"] != -1 and m["ModelChara"] != 0, "modelChara": m["ModelChara"],
            "rideBgm": m["RideBGM"], "rideBgmFile": bgm.get(m["RideBGM"], {}).get("File") if m["RideBGM"] else None,
            "extraSeats": m["ExtraSeats"], "seats": 1 + m["ExtraSeats"], "moveControl": m["MoveControl"],
            "flyingCondition": m["FlyingCondition"], "flyingMoveVfx": m["FlyingMoveVfx"], "glideVfx": m["GlideVFX"], "flags": flags,
            "mountCustomize": m["MountCustomize"], "sounds": {"whistle": m["WhistlePath"], "whistleOnly": m["Unknown2"], "dismiss": m["DismountSCDPath"]},
            "transient": {"description": mtrans.get(rid, {}).get("Description"), "descriptionEnhanced": mtrans.get(rid, {}).get("DescriptionEnhanced"),
                          "tooltip": mtrans.get(rid, {}).get("Tooltip")},
            "mountActionRow": mrow, "actions": [actions[a] for a in alist if a],
            "unlockItems": items_out, "sources": srcs,
            "travelJsonCanFly": travel_canfly.get(rid),
        })

    named = mounts
    with_act = [m for m in named if m["mountActionRow"]]
    mism = [{"id": m["id"], "name": m["name"], "mountActionRow": m["mountActionRow"], "exHotbarEnableConfig": m["flags"]["ExHotbarEnableConfig"], "eligible": m["eligible"]}
            for m in named if bool(m["mountActionRow"]) != m["flags"]["ExHotbarEnableConfig"]]
    store_sell = [m for m in named if any(s["source"] == "store" for s in m["sources"])]
    emote_rows = S["Emote"].rows()
    ecat = S["EmoteCategory"].rows()
    mounted_emotes = [{"id": e, "name": r["Name"], "category": r["EmoteCategory"], "categoryName": ecat.get(r["EmoteCategory"], {}).get("Name"),
                       "actionTimeline4": tl(r["ActionTimeline4"])} for e, r in sorted(emote_rows.items()) if r["Name"] and r["UsableWhenMounted"]]
    expression = [e for e, r in sorted(emote_rows.items()) if r["Name"] and r["EmoteCategory"] == 3]

    summary = {
        "mountRows": len(mount), "named": len(named), "namedEligible": sum(m["eligible"] for m in named),
        "namedWithUnlockItem": sum(1 for m in named if m["unlockItems"]), "namedInStoreSell": len(store_sell),
        "namedWithActions": len(with_act), "namedEligibleWithActions": sum(1 for m in with_act if m["eligible"]),
        "storeSellWithActions": [{"id": m["id"], "name": m["name"], "actions": [a["id"] for a in m["actions"]]} for m in store_sell if m["actions"]],
        "mountsWithActions": [{"id": m["id"], "name": m["name"], "eligible": m["eligible"], "mountActionRow": m["mountActionRow"],
                               "actions": ["%d %s" % (a["id"], a["name"]) for a in m["actions"]], "sources": sorted({s["source"] for s in m["sources"]})} for m in with_act],
        "distinctMountActionIds": len(action_ids),
        "mountActionRowVsExHotbarEnableConfig": {"agree": len(named) - len(mism), "disagree": mism},
        "starterChocobo": {"id": 1, "name": mount[1]["Singular"], "unlockItems": unlock_items.get(1, []), "note": "company chocobo: TC Quest 66236/66237/66238 Reward0 = item 6001 (sheet-backed join, see mounts[id=1].sources)"},
        "eligibleWithActionsBySource": {src: sorted(m["id"] for m in with_act if m["eligible"] and src in {s["source"] for s in m["sources"]})
                                        for src in ("quest", "store", "other", "unknown")},
        "multiSeatExample": next({"id": m["id"], "name": m["name"], "seats": m["seats"]} for m in named if m["eligible"] and m["extraSeats"] >= 7),
        "storeMountWithActionsExample": next(({"id": m["id"], "name": m["name"], "actions": [a["name"] for a in m["actions"]]} for m in store_sell if m["actions"]), None),
        "canFlyDiscrepancy": {"travelMountsJsonCanFlyTrue": sum(1 for m in named if m["travelJsonCanFly"]),
                              "isAirborneTrue": sum(1 for m in named if m["flags"]["IsAirborne"]),
                              "flyingConditionNonZero": sum(1 for m in named if m["flyingCondition"]),
                              "note": "data/original-client/travel/mounts.json sets canFly = IsAirborne (exh 39). 92 named rows; FlyingCondition is non-zero on almost all. "
                                      "Mount 1 (company chocobo, flies in retail after the ARR flight unlock) has IsAirborne false, FlyingCondition 2. "
                                      "IsAirborne more likely = hovers when idle (fat moogle, whales). UNVERIFIED; flight capability is not settled by these columns."},
        "emotesWhileMounted": {"usableWhenMounted": mounted_emotes, "expressionCategory3": len(expression),
                               "evidence": "Emote exh 8 bit0 @38 named UsableWhenMounted by EXDSchema latest (pinned commit: Unknown1); EXDSchema latest comment: "
                                           "EmoteCategory 3 (expressions) usable everywhere, overriding the other columns. REFERENCE, not measured in the client."},
    }
    out = {
        "schema": 1, "kind": "mount-actions", "generator": "work/e21/mounts/gen_mount_actions.py",
        "status": "DATA ONLY (engineering research); nothing here was checked in the client",
        "summary": summary,
        "evidence": {
            "sheets": {n: s.evidence() for n, s in sorted(S.items())},
            "indexConvention": "exh = EXH column-definition index (SaintCoinach / tools/story/_msq_schema src); phys = (offset,type) sort position "
                                "(tools/job_audit/local_excel Column<N> without schema). Names: " + EXDSCHEMA_LATEST + "; pinnedName = " + EXDSCHEMA_PINNED,
            "measuredOffsets": "docs/original-client-travel-packets.md: client Mount row +0x1c ModelChara, +0x38 MountAction, +0x42 Order (MEASURED exe reads); "
                               "eligible rule Order != -1 and ModelChara != 0 (client 0x89b200 / IsMountUnlocked 0x9e3060, MEASURED)",
            "unlockJoin": "Item exh 30 ItemAction -> ItemAction exh 4 Type == 1322 and exh 5 Data0 = Mount row (1322 = Sapphire ItemActionMount, REFERENCE)",
            "questJoin": "Quest exh 1452..1458 Reward (items when ItemRewardType exh 1451 in 1,3,5) and exh 1480..1484 OptionalItemReward; OtherReward exh 1505",
            "inputs": sorted({(s["file"], s["sha256"]) for s in SOURCES}),
        },
        "mounts": mounts,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True) + "\n", "utf-8")
    print("wrote", OUT, "named", len(named), "with actions", len(with_act), "sha256", sha(OUT))


if __name__ == "__main__":
    sys.exit(main())
