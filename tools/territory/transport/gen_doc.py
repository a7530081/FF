"""Generate docs/territory-transports.md from data/territories/transports/*.json (tables) plus the hand-written analysis below."""
import json, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[3]
D = ROOT / "data/territories/transports"
idx = json.loads((D / "index.json").read_text("utf-8"))
ORDER = ["s1t1", "s1t2", "s1f1", "w1t1", "w1t2", "w1f1", "w1f2", "f1t1", "f1t2", "f1f1", "f1r1"]
BUILT = {v["territory"] for v in idx["territories"].values()}
sibs = {t for v in idx["territories"].values() for t in v["siblings"]}

def pos(p): return "(%s)" % ", ".join(f"{x:.1f}" for x in p) if p else "-"
def req(c):
    if not c: return ""
    bits = []
    if c["gil"]: bits.append(f"{c['gil']} Gil")
    if c["classLevel"]: bits.append(f"class Lv {c['classLevel']}")
    if c["requiredQuests"]: bits.append("quests " + "/".join(f"{q['id']} {q['name']}" for q in c["requiredQuests"]))
    return "; ".join(bits)

out = []
w = out.append
tot = collections.Counter()
for bg in ORDER:
    for k, v in idx["territories"][bg].items():
        if isinstance(v, int) and k not in ("territory",): tot[k] += v
text = open(Path(__file__).with_name("doc_head.md"), encoding="utf-8").read()
text = text.replace("{{TOTALS}}", ", ".join(f"{k} {v}" for k, v in tot.items()))
w(text)
w("\n## Per-territory tables\n")
w("Positions are (x, y, z) in territory metres. 'Level row' means the destination PopRange was found only in the Level sheet (type 40), not in the cached LGB layers. `src` = source object kind and base id; the displayed name is verbatim from ENpcResident / EObjName in the TC sheets. Full machine data, including marker ids, layer names, layer sets and WarpCondition rows, is in `data/territories/transports/<bg>.json`.\n")
unbuilt = collections.defaultdict(lambda: collections.defaultdict(set))
for bg in ORDER:
    d = json.loads((D / f"{bg}.json").read_text("utf-8"))
    tn = (d["territoryName"] or {})
    w(f"### {d['territory']} {bg} {tn.get('placeName')}\n")
    w(f"Territory ids sharing this bg: {d['siblingTerritories']}. Counts: {d['stats']}.\n")
    if d["aetherytes"]:
        w("| Aetheryte row | Kind | TC name | Group | Position (PopRange) | Invisible | Requires |\n|---|---|---|---|---|---|---|")
        for a in d["aetherytes"]:
            p = a["popRanges"][0]["resolvedPosition"] if a["popRanges"] else None
            q = a["requirements"]["requiredQuest"]
            w(f"| {a['aetheryteRow']} | {a['kind']} | {a['displayName']} | {a['aethernetGroup']} | {pos(p)} | {a['invisible']} | {q['name'] if q else '-'} |")
        w("")
    if d["exitRanges"]:
        w("| ExitRange instance | Position | Destination territory | DestInstanceId | Paired |\n|---|---|---|---|---|")
        for e in d["exitRanges"]:
            w(f"| {e['instanceId']} | {pos(e['position'])} | {e['destTerritoryType']} {(e['destination'] or {}).get('placeName')} | {e['destInstanceId']} | {e['paired']} |")
        w("")
    groups = collections.OrderedDict()
    for x in d["departures"]:
        s = x["source"]; groups.setdefault((s["type"], s["baseId"], s["displayName"]), []).append(x)
    if groups:
        w("| Source (type id name) | Placed at | Warp row | Kind (inferred) | Destination | Dest position | Requirements (WarpCondition) |\n|---|---|---|---|---|---|---|")
        for (t, b, n), xs in groups.items():
            s = xs[0]["source"]
            where = pos(s["instances"][0]["position"]) if s["instances"] else (pos(s["levelRows"][0]["position"]) + " Level row" if s["levelRows"] and s["levelRows"][0] else "?")
            for x in xs:
                wi = x["warp"]; dp = wi["destPopRange"]
                dt = wi["destTerritoryType"]; dn = (wi["destTerritory"] or {}).get("placeName")
                if dt not in sibs: unbuilt[bg][(dt, dn)].add(x["subtype"])
                w(f"| {t} {b} {n}{' (festival layers)' if s['festivalLayersOnly'] else ''} | {where} | {wi['warpRow']} | {x['subtype']} | {dt} {dn} {('- ' + wi['name']) if wi['name'] else ''} | {pos(dp['resolvedPosition'])}{' (Level row)' if dp['positionSource'] and 'Level' in dp['positionSource'] else ''} | {req(wi['condition'])} |")
        w("")
    if d["chocoboTaxi"]:
        w("Chocobo porters (ChocoboTaxiStand): " + "; ".join(f"{c['source']['displayName']} at stand '{c['standName']}' -> " + ", ".join(f"{t['destinationName']} {t['fare']} Gil" for t in c["targets"]) for c in d["chocoboTaxi"]) + "\n")
    if d["customTalkWithTransportScript"]:
        w("CustomTalk with transport script instructions: " + "; ".join(f"{c['source']['displayName']} (CustomTalk {c['customTalk']}: {c['transportInstructions'][:3]})" for c in d["customTalkWithTransportScript"]) + "\n")
    arr = [a for a in d["arrivals"]]
    w(f"Arrivals into this territory (Warp rows whose TerritoryType is one of its ids): {len(arr)}; unique destination PopRanges {len({a['destPopRange']['popRangeInstanceId'] for a in arr})}. By kind: {dict(collections.Counter(a['subtype'] for a in arr))}.\n")

w("\n## Transports offered here whose destination territory is not built\n")
w("From the Warp rows above (destination territory id not among the built territories or their shared ids). Interiors, ferries and airships are listed with the kinds of Warp that lead there.\n")
w("| Offered in | Destination territory | Kinds |\n|---|---|---|")
for bg in ORDER:
    for (dt, dn), ks in sorted(unbuilt[bg].items(), key=lambda kv: kv[0][0]):
        w(f"| {bg} | {dt} {dn} | {', '.join(sorted(ks))} |")
w("")
ub = json.loads((D / "unbuilt.json").read_text("utf-8"))["territories"]
rows = ["| Territory | Aetherytes / shards | Warp sources placed (Level rows) | Warp arrivals | Chocobo stands |", "|---|---|---|---|---|"]
for t, e in ub.items():
    if not (e["aetherytes"] or e["warpSources"] or e["warpArrivalsFrom"] or e["chocoboStands"]): continue
    ae = ", ".join(f"{a['aetheryteRow']} {a['name']}{' (invisible)' if a['invisible'] else ''}" for a in e["aetherytes"]) or "-"
    ws = "; ".join(f"{x['displayName']} ({x['warpRow']} -> {x['destTerritory']} {x['destName']}{', ' + str(x['gil']) + ' Gil' if x['gil'] else ''})" for x in e["warpSources"][:6]) + (f" and {len(e['warpSources']) - 6} more" if len(e["warpSources"]) > 6 else "")
    ch = ", ".join(c["standName"] for c in e["chocoboStands"]) or "-"
    rows.append(f"| {t} {e['placeName']} ({e['name']}) | {ae} | {ws or '-'} | {len(e['warpArrivalsFrom'])} | {ch} |")
tail = open(Path(__file__).with_name("doc_tail.md"), encoding="utf-8").read().replace("{{UNBUILT}}", chr(10).join(rows))
w(tail)
(ROOT / "docs/territory-transports.md").write_text("\n".join(out), "utf-8")
print("ok", len("\n".join(out)))
