"""Read-only survey for lane blk-duty-bosses. Prints, per CFC, the local evidence for boss order and final boss.

Reads: world-evidence-pack tables (bossmod modules, Lodestone boss lists, Garland fight drops, aggro distances),
the tracked duties/cfc-N.json files and the TC BNpcName sheet. Writes nothing except stdout / --json path.
"""
from __future__ import annotations
import gzip, json, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
EV = REPO / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables"
CFCS = [58, 15, 16, 830, 27, 32, 72, 77, 79, 59, 60, 61, 84]


def load(t):
    return [json.loads(l) for l in gzip.open(EV / f"{t}.jsonl.gz", "rt", encoding="utf-8")]


def main():
    mods = load("bossmod_all_modules")
    lode = load("stats_lodestone_duty_boss_references_global")
    gar = load("stats_duty_chest_boss_reward_details_community")
    aggro = load("boss_aggro_distances")
    out = {}
    for cfc in CFCS:
        d = json.loads((REPO / f"data/original-client/duties/cfc-{cfc}.json").read_text("utf-8"))
        terr = d["duty"]["territoryType"]
        m = sorted({(x["module_class"], x.get("name_id"), x.get("primary_actor_oid_candidate"), x["source_key"])
                    for x in mods if x.get("group_id") == cfc and x.get("group_type_normalized") == "CFC"}, key=str)
        lo = [(x["boss_section_index"], x["boss_name_en"]) for x in lode if f"[{cfc}]" == x.get("content_finder_condition_ids")]
        fights = sorted({(x["fight_index"], x["boss_names_en"]) for x in gar
                         if x.get("content_finder_condition_ids") == f"[{cfc}]" and x.get("fight_index") is not None})
        ag = sorted({(x["bnpc_name_id"], x["name_tw"]) for x in aggro if str(x["territory_id"]) == str(terr)}) if terr else []
        out[cfc] = {"territory": terr, "bossmod": m, "lodestone": sorted(set(lo)), "garlandFights": fights, "aggro": ag}
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(out, ensure_ascii=False, indent=1, default=list), "utf-8")
    for k, v in out.items():
        print("== CFC", k, "terr", v["territory"])
        for key in ("bossmod", "lodestone", "garlandFights", "aggro"):
            print("  ", key, v[key])


if __name__ == "__main__":
    main()
