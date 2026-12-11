import sys, gzip, json, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
c = collections.Counter(); kinds = collections.Counter(); lv = collections.Counter(); rows = []
want = {157, 1036, 161, 1037, 162, 1038, 169, 1039, 202, 1045, 206, 1046, 207, 1047, 208, 1048, 217, 1044, 224, 1043}
with gzip.open(sys.argv[1], "rt", encoding="utf-8") as f:
    for l in f:
        d = json.loads(l); t = d.get("territory_id"); c[t] += 1
        for k in d.get("source_kinds") or []: kinds[k] += 1
        lv["<=50" if (d.get("level") or 0) <= 50 else ">50"] += 1
        if t in want: rows.append((t, d.get("bnpc_base_id"), d.get("bnpc_name_id"), d.get("tw_name"), d.get("level"), d.get("point_reference_hp"), d.get("capture_dates"), d.get("source_kinds")))
print("territories", len(c), "cohorts", sum(c.values()), kinds, lv)
print("arr-duty hits", len(rows))
for r in rows[:25]: print(r)
print("field 134-156,180:", {t: c[t] for t in list(range(134, 157)) + [180] if c[t]})
