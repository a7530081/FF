"""lane-duty-data extractor. Reads the (untrusted, read-only) world evidence pack once and writes filtered rows to work/lane-duty-data-2/build/.
Run: C:/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe -I -B work/lane-duty-data-2/tools/extract.py
Reads only: data/original-client/catalogue/duties.json, pack tables (gz jsonl), Aku catalogue (gz jsonl), v5-runtime live_logs/normalized/zone_sessions."""
import gzip, json, sys, collections
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path("D:/Download/remake")
PACK = ROOT / "work/world-evidence-pack"
T = PACK / "FFXIV_TW_7_3_World_Evidence/tables"
AKU = PACK / "v5-objects/aku_track_observations/catalogue/all_game_object_observations.jsonl.gz"
OUT = ROOT / "work/lane-duty-data-2/build"
OUT.mkdir(parents=True, exist_ok=True)
SB = [238, 243, 240, 241, 263, 242, 247, 239, 279, 537, 585, 611]
SHB = [676, 649, 657, 651, 656, 659, 666, 652, 687, 692, 714, 737, 738, 746, 777]
EW = [783, 785, 802, 789, 787, 786, 790, 792, 796, 844, 869, 870, 896, 886, 822, 949, 823, 964]
DT = [826, 824, 832, 829, 831, 825, 995, 827, 984, 1008, 1027, 1030, 1028, 1061]
NEW = SB + SHB + EW + DT
WANT = NEW
cat = {d["id"]: d for d in json.load(open(ROOT / "data/original-client/catalogue/duties.json", encoding="utf8"))["duties"]}
TERR = {cat[c]["territoryType"]: c for c in WANT}


def rows(name):
    with gzip.open(T / (name + ".jsonl.gz"), "rt", encoding="utf8") as f:
        for l in f:
            yield l


def js(l):
    return json.loads(l)


res = {}
# 1 BossMod
mods, ns = [], set()
for l in rows("bossmod_all_modules"):
    r = js(l)
    if r["group_type"] == "CFC" and r["group_id"] in set(WANT) and r["source_key"] == "bossmod_original":
        mods.append(r); ns.add(r["namespace"])
res["bossmod_modules"] = mods
for fn in ("bossmod_all_actor_action_links", "bossmod_all_mechanic_evidence", "bossmod_all_state_evidence", "bossmod_all_enum_ids"):
    out = []
    for l in rows(fn):
        r = js(l)
        if r.get("source_key") == "bossmod_original" and r.get("namespace") in ns:
            out.append(r)
    res[fn] = out
    print(fn, len(out))
# 2 cactbot
ts = []
for l in rows("cactbot_trigger_sets"):
    r = js(l)
    if set(r["territory_type_ids"]) & set(TERR):
        ts.append(r)
res["cactbot_trigger_sets"] = ts
tsids = {r["trigger_set_id"] for r in ts}
res["cactbot_timeline_entries"] = [r for r in map(js, rows("cactbot_timeline_entries")) if set(r["trigger_set_ids"]) & tsids]
res["cactbot_triggers"] = [r for r in map(js, rows("cactbot_triggers")) if r["trigger_set_id"] in tsids]
res["cactbot_zone_coverage"] = [r for r in map(js, rows("cactbot_zone_coverage")) if r["territory_type_id"] in TERR]
# 3 HP
sT = {str(t) for t in TERR}
res["hp_groups"] = [r for r in map(js, rows("stats_monster_hp_context_groups_community")) if r["territory_id"] in sT]
res["hp_observations"] = [r for r in map(js, rows("stats_monster_hp_observations_community")) if r["territory_id"] in sT]
# 4 lodestone
sC = {str(c) for c in WANT}


def cfc_list(s):
    try:
        return set(map(str, json.loads(s)))
    except Exception:
        return set()


res["lodestone_boss_refs"] = [r for r in map(js, rows("stats_lodestone_duty_boss_references_global")) if cfc_list(r["content_finder_condition_ids"]) & sC]
res["lodestone_identity"] = [r for r in map(js, rows("stats_lodestone_duty_identity_candidates")) if cfc_list(r["content_finder_condition_ids"]) & sC]
res["chest_boss_rewards"] = [r for r in map(js, rows("stats_duty_chest_boss_reward_details_community")) if cfc_list(r["content_finder_condition_ids"]) & sC and r.get("reward_context") != "map_chest"]
res["chest_counts"] = collections.Counter()
for r in map(js, rows("stats_duty_chest_boss_reward_details_community")):
    for c in cfc_list(r["content_finder_condition_ids"]) & sC:
        res["chest_counts"][c + ":" + str(r.get("reward_context"))] += 1
# 5 other territory-keyed
res["boss_aggro"] = [r for r in map(js, rows("boss_aggro_distances")) if r["territory_id"] in TERR]
res["sapphire"] = []
for l in rows("sapphire_legacy_layouts"):
    r = js(l)
    if (r.get("territory_id") in TERR) or (set(r.get("tw_territory_candidate_ids") or []) & set(TERR)):
        res["sapphire"].append({k: r.get(k) for k in ("spawn_reference_id", "source_zone_code", "tw_territory_candidate_ids", "territory_id", "group_name", "bnpc_base_id", "bnpc_name_id", "name_tw", "level_raw", "world_x", "world_y", "world_z", "layer_set_id")})
res["tw_duty_catalog"] = [r for r in map(js, rows("tw_duty_catalog")) if r["duty_id"] in set(WANT)]
# live logs zone sessions
zs = []
with gzip.open(PACK / "v5-runtime/live_logs/normalized/zone_sessions.jsonl.gz", "rt", encoding="utf8") as f:
    for l in f:
        r = js(l)
        if r.get("territory_id") in TERR:
            zs.append(r)
res["live_zone_sessions"] = zs
# 6 Aku (one pass)
bn = collections.defaultdict(lambda: {"rows": 0, "pts": [], "en": None, "ja": None})
ex = []
treas = collections.Counter()
nid_en = {}
for l in gzip.open(AKU, "rt", encoding="utf8"):
    r = js(l)
    e = r.get("extra") or {}
    if r.get("objecttype") == "BattleNpc" and r.get("nid") and e.get("Singular_en"):
        nid_en.setdefault(r["nid"], e["Singular_en"])
    z = r.get("zone_id")
    if z not in TERR:
        continue
    if r["objecttype"] == "BattleNpc":
        g = bn[(z, r["nid"], int(r["base_id"]))]
        g["rows"] += 1; g["pts"].append([r["x"], r["y"], r["z"]]); g["en"] = e.get("Singular_en"); g["hit_radius"] = r.get("hit_radius")
    elif r["objecttype"] == "EventObj" and int(r["base_id"]) == 2000139:
        ex.append({"zone": z, "x": r["x"], "y": r["y"], "z": r["z"], "base_id": 2000139, "id": r["id"]})
    elif r["objecttype"] == "Treasure":
        treas[z] += 1
res["aku_battle"] = [{"zone": k[0], "nid": k[1], "base": k[2], "rows": v["rows"], "en": v["en"], "hit_radius": v.get("hit_radius"),
                      "centroid": [round(sum(p[i] for p in v["pts"]) / len(v["pts"]), 2) for i in range(3)]} for k, v in bn.items()]
res["aku_exit"] = ex
res["aku_treasure_rows"] = dict(treas)
res["aku_nid_en"] = nid_en
for k, v in res.items():
    print(k, len(v))
json.dump(res, open(OUT / "extract.json", "w", encoding="utf8"), ensure_ascii=False)
