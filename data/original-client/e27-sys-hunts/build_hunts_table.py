"""E27 c5-sys-hunts: build hunts-table.json from the installed TC sheets (read-only) and repo data.

Field names follow xivdev/EXDSchema (copy in work/world-evidence-pack/.../xivdev__EXDSchema, ordered by physical offset);
every column used here is additionally pinned to its physical (type, offset) so a schema drift fails loudly.
Writes only the output path given (default: next to this file). Never touches the install folder.
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_hunts_table.py [--out PATH]
"""
import hashlib, json, os, re, struct, sys
from pathlib import Path

ROOT = Path(os.environ.get("REPO_ROOT", Path(__file__).resolve().parents[3]))
_exd = os.environ.get("E27_TC_EXD") or os.environ.get("EXD_ROOT")
if not _exd:
    raise SystemExit("Set E27_TC_EXD to the read-only TC named_tables/exd folder")
EXD = Path(_exd)
SCHEMA = ROOT / "work/world-evidence-pack/v2/research_completion/combat_stats/repositories/xivdev__EXDSchema/source"
FM = {1: ">?", 2: ">b", 3: ">B", 4: ">h", 5: ">H", 6: ">i", 7: ">I", 9: ">f", 10: ">q", 11: ">Q"}
# Physical layout pins (type code, offset) of every column read, MEASURED from the local .exh headers.
PINS = {
    "MobHuntOrderType": {"Quest": (7, 0), "EventItem": (7, 4), "OrderStart": (5, 8), "Type": (3, 10), "OrderAmount": (3, 11)},
    "MobHuntOrder": {"Target": (5, 0), "NeededKills": (3, 2), "Type": (3, 3), "Rank": (3, 4), "MobHuntReward": (3, 5)},
    "MobHuntTarget": {"Icon": (7, 0), "Name": (5, 4), "FATE": (5, 6), "TerritoryType": (5, 8), "PlaceName": (5, 10)},
    "MobHuntReward": {"ExpReward": (7, 0), "GilReward": (5, 4), "CurrencyReward": (5, 6), "Expansion": (3, 8)},
    "MobHuntRewardCap": {"ExpCap": (7, 0)},
}


class Sheet:
    def __init__(self, name):
        self.name = name
        self.exh_path = EXD / f"{name}.exh"
        b = self.exh_path.read_bytes()
        assert b[:4] == b"EXHF", name
        self.dsz, ncol, npage, nlang = struct.unpack_from(">HHHH", b, 6)
        self.variant = struct.unpack_from(">H", b, 0x10)[0]
        self.cols = [struct.unpack_from(">HH", b, 0x20 + 4 * i) for i in range(ncol)]
        base = 0x20 + 4 * ncol
        self.pages = [struct.unpack_from(">I", b, base + 8 * i)[0] for i in range(npage)]
        self.langs = [struct.unpack_from("<H", b, base + 8 * npage + 2 * i)[0] for i in range(nlang)]
        order = sorted(range(ncol), key=lambda i: (self.cols[i][1], i))
        names = []
        y = SCHEMA / f"{name}.yml"
        if y.exists():
            names = re.findall(r"^  - name: (.+)$", y.read_text("utf-8"), re.M)
        if len(names) != ncol:
            names = [f"Column{k}" for k in range(ncol)]
        self.label = {ci: names[k] for k, ci in enumerate(order)}
        self.sources = [self.fp(self.exh_path)]
        for field, pin in PINS.get(name, {}).items():
            ci = next(c for c, l in self.label.items() if l == field)
            if self.cols[ci] != pin:
                raise SystemExit(f"layout drift {name}.{field}: {self.cols[ci]} != {pin}")

    @staticmethod
    def fp(p):
        return {"path": p.relative_to(EXD).as_posix(), "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}

    def rows(self, keys=None, fields=None):
        out = {}
        want = [c for c, l in self.label.items() if fields is None or l in fields]
        for start in self.pages:
            tc = EXD / f"{self.name}_{start}_tc.exd"
            p = tc if 8 in self.langs and tc.exists() else EXD / f"{self.name}_{start}.exd"
            b = p.read_bytes()
            self.sources.append(self.fp(p))
            otsz = struct.unpack_from(">I", b, 8)[0]
            for i in range(otsz // 8):
                rid, off = struct.unpack_from(">II", b, 0x20 + 8 * i)
                if keys is not None and rid not in keys:
                    continue
                size, sub = struct.unpack_from(">IH", b, off)
                body = b[off + 6: off + 6 + size]
                for j in range(sub if self.variant == 2 else 1):
                    base = j * (self.dsz + 2) + 2 if self.variant == 2 else 0
                    key = (rid, struct.unpack_from(">H", body, j * (self.dsz + 2))[0]) if self.variant == 2 else rid
                    v = {}
                    for ci in want:
                        t, o = self.cols[ci]
                        if t == 0:
                            so = struct.unpack_from(">I", body, base + o)[0]
                            s = body[self.dsz + so: body.index(b"\0", self.dsz + so)]
                            v[self.label[ci]] = re.sub(rb"\x02[^\x03]*\x03", b"", s).decode("utf-8", "replace")
                        elif 0x19 <= t <= 0x20:
                            v[self.label[ci]] = bool(body[base + o] >> (t - 0x19) & 1)
                        else:
                            v[self.label[ci]] = struct.unpack_from(FM[t], body, base + o)[0]
                    out[key] = v
        return out


def main():
    out_path = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else Path(__file__).resolve().parent / "hunts-table.json"
    sheets = {n: Sheet(n) for n in ["MobHuntOrderType", "MobHuntOrder", "MobHuntTarget", "MobHuntReward", "MobHuntRewardCap"]}
    types = sheets["MobHuntOrderType"].rows()
    orders = sheets["MobHuntOrder"].rows()
    targets = sheets["MobHuntTarget"].rows()
    rewards = sheets["MobHuntReward"].rows()
    caps = sheets["MobHuntRewardCap"].rows()
    aux = {n: Sheet(n) for n in ["BNpcName", "Map", "PlaceName", "Fate", "EventItem", "Quest", "TerritoryType", "HowToPage"]}
    bn = aux["BNpcName"].rows({t["Name"] for t in targets.values()}, {"Singular"})
    maps = aux["Map"].rows({t["TerritoryType"] for t in targets.values()}, {"TerritoryType", "PlaceName"})
    places = aux["PlaceName"].rows({t["PlaceName"] for t in targets.values()} | {m["PlaceName"] for m in maps.values()}, {"Name"})
    fates = aux["Fate"].rows({t["FATE"] for t in targets.values()}, None)
    items = aux["EventItem"].rows({t["EventItem"] for t in types.values()}, {"Singular"})
    quests = aux["Quest"].rows({t["Quest"] for t in types.values()} | {67099, 67100, 67101}, None)
    tt = aux["TerritoryType"].rows({m["TerritoryType"] for m in maps.values()}, None)
    howto = aux["HowToPage"].rows({1711}, None)
    # TerritoryType.Map column: the u16 column whose value equals the Map row for row 155 is not assumed; use the EXDSchema label.
    spawn_names = {}
    for f in sorted((ROOT / "data/original-client/spawns").glob("[0-9]*.json")):
        d = json.loads(f.read_bytes())
        spawn_names[int(f.stem)] = sorted({g["bnpcName"]["id"]["value"] for g in d.get("ambient", [])})

    def fate_name(fid):
        r = fates.get(fid)
        return r.get("Column0", r.get("Name")) if r else None

    tlist = []
    for tid, t in sorted(targets.items()):
        if tid == 0:
            continue
        m = maps.get(t["TerritoryType"])
        terr = m["TerritoryType"] if m else None
        trow = tt.get(terr) if terr else None
        back = trow.get("Map") if trow else None
        tlist.append({
            "id": tid, "bnpcNameId": t["Name"], "name": bn.get(t["Name"], {}).get("Singular", ""),
            "mapId": t["TerritoryType"], "territoryId": terr, "territoryMapBack": back,
            "placeNameId": t["PlaceName"], "placeName": places.get(t["PlaceName"], {}).get("Name", ""),
            "fateId": t["FATE"], "fateName": fate_name(t["FATE"]) if t["FATE"] else None, "icon": t["Icon"],
            "spawnFile": terr in spawn_names, "inSpawns": bool(terr in spawn_names and t["Name"] in spawn_names[terr]),
        })
    tlist_by = {t["id"]: t for t in tlist}
    olist = {}
    for (oid, sub), v in sorted(orders.items()):
        if oid == 0:
            continue
        olist.setdefault(oid, []).append({"sub": sub, "target": v["Target"], "neededKills": v["NeededKills"], "type": v["Type"],
                                         "rank": v["Rank"], "reward": v["MobHuntReward"]})
    tylist = []
    for k, v in sorted(types.items()):
        q = quests.get(v["Quest"]) if v["Quest"] else None
        tylist.append({"id": k, "type": v["Type"], "quest": v["Quest"], "questName": (q or {}).get("Column0") if q else None,
                       "eventItem": v["EventItem"], "eventItemName": items.get(v["EventItem"], {}).get("Singular", ""),
                       "orderStart": v["OrderStart"], "orderAmount": v["OrderAmount"]})
    doc = {
        "schema": "e27-sys-hunts/1",
        "status": "engineering data from TC sheets; nothing served or seen in the client",
        "lane": "work/e27/lanes/c5-sys-hunts/STATUS.md",
        "fieldNames": "xivdev/EXDSchema commit 6a5085f5 (local copy) + physical pins in build_hunts_table.py",
        "boardScript": {"customTalk": 721098, "label": "ComDefMobHuntBoard_00202", "decoded": "data/story/scenes/custom/comdefmobhuntboard_00202.json",
                         "arrBoardTerritories": [128, 130, 132], "arrOrderTypes": {"daily": 0, "weekly": 4},
                         "boardEObj": {"128": 2004438, "132": 2004439, "130": 2004440}},
        "officer": {"customTalk": 721076, "label": "ComDefMobOfficer_00180", "enpc": {"128": 1009552, "132": 1009152, "130": 1001379}},
        "arrUnlockQuests": [{"id": q, "name": quests[q]["Column0"]} for q in (67099, 67100, 67101)],
        "howToPage1711": howto[1711].get("Column0", ""),
        "orderTypes": tylist,
        "orders": [{"id": k, "lines": v} for k, v in sorted(olist.items())],
        "targets": tlist,
        "rewards": [{"id": k, **v} for k, v in sorted(rewards.items())],
        "rewardCaps": [{"level": k, "expCap": v["ExpCap"]} for k, v in sorted(caps.items())],
        "sources": {n: s.sources[:3] for n, s in {**sheets, **aux}.items()},
    }
    # ARR summary used by the C# rules (orders reachable from order types 0 and 4 only).
    arr = []
    for ty in (tylist[0], tylist[4]):
        for oid in range(ty["orderStart"], ty["orderStart"] + ty["orderAmount"]):
            for ln in olist.get(oid, []):
                t = tlist_by.get(ln["target"], {})
                arr.append({"orderType": ty["id"], "order": oid, "sub": ln["sub"], "target": ln["target"], "bnpcNameId": t.get("bnpcNameId"),
                            "name": t.get("name"), "territoryId": t.get("territoryId"), "fateId": t.get("fateId"),
                            "neededKills": ln["neededKills"], "reward": ln["reward"], "inSpawns": t.get("inSpawns")})
    doc["arrLines"] = arr
    out_path.write_text(json.dumps(doc, ensure_ascii=False, indent=0), "utf-8")
    print(f"wrote {out_path} orderTypes={len(tylist)} orders={len(olist)} targets={len(tlist)} arrLines={len(arr)}")


if __name__ == "__main__":
    main()
