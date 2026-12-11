import json, collections
from pathlib import Path
OUT = Path("D:/Download/remake/work/lane-catalogue/changed/data/original-client/catalogue")
D = json.load(open(OUT / "duties.json", encoding="utf-8"))
M = json.load(open(OUT / "msq.json", encoding="utf-8"))
J = json.load(open(OUT / "job-quests.json", encoding="utf-8"))
duties, msq = D["duties"], M["quests"]
EX = {0: "ARR 新生", 1: "HW 蒼天", 2: "SB 紅蓮", 3: "ShB 漆黑", 4: "EW 曉月", 5: "DT 黃金"}
dm = {d["id"]: d for d in duties}
L = []
def table(head, rows, align=None):
    L.append("| " + " | ".join(head) + " |")
    L.append("|" + "|".join("---" for i in range(len(head))) + "|")
    for r in rows:
        L.append("| " + " | ".join(str(x) for x in r) + " |")
    L.append("")

L += ["# Content catalogue summary (TC 7.3 client sheets, offline)", "",
      "Generated 2026-12-06 by work/lane-catalogue/build_summary.py from duties.json, msq.json, job-quests.json. Client version file 2026.11.05.0000.0000. Every number is an engineering count of sheet rows; nothing was run in a client. Labels: sheet values are verified reads of the installed TC sheets; column meanings marked INFERRED are listed in README.md.", ""]

# 1 MSQ per expansion
L.append("## 1. Main-scenario quests per expansion (ScenarioTree sheet, 1,035 quests)")
L.append("")
c = collections.Counter(q["expansion"] for q in msq)
table(["Expansion (Quest.Expansion)", "Quests"], [(EX[k], c[k]) for k in sorted(c)] + [("Total", sum(c.values()))])
L.append("ARR count 298 includes the three start-city branches (Gridania / Ul'dah / Limsa) and their opening quests; the three branches have 3 distinct opening quests and converge. By start branch (quests whose ScenarioTree key names a city): " +
         ", ".join(f"{k}: {v}" for k, v in collections.Counter(q["startBranch"] for q in msq if q["startBranch"]).items()) + ".")
L.append("")
cc = collections.Counter((q["journalCategory"], q["journalCategoryName"]) for q in msq)
L.append("### By JournalCategory (the client's own story section) and patch key")
L.append("")
rows = []
for (cid, nm), n in sorted(cc.items()):
    ps = [q["patch"] for q in msq if q["journalCategory"] == cid]
    rows.append((cid, nm, n, f"{min(ps, key=lambda s: tuple(int(x) for x in s.split('.')))} .. {max(ps, key=lambda s: tuple(int(x) for x in s.split('.')))}"))
table(["Category id", "Name (TC)", "Quests", "Patch keys (INFERRED from ScenarioTree key)"], rows)
pc = collections.Counter(q["patch"] for q in msq)
L.append("By patch key: " + ", ".join(f"{k}:{pc[k]}" for k in sorted(pc, key=lambda s: tuple(int(x) for x in s.split('.')))) + ".")
L.append("")
last = M["lastQuest"]
L.append(f"**Chain end:** {last['id']} 「{last['name']}」 Lv{last['level']}, ScenarioTree key `{last['key']}` (7.3 section, 10th and last entry; the highest sort key in the sheet 39690). No key of the form T_VER74x/75x exists. Evidence is the sheet only.")
L.append("")

# 2 duties by type x size x expansion
L.append("## 2. All duties (ContentFinderCondition sheet: %d rows = %d with a name + %d blank-name rows that carry a territory (192 quest battles of link type 5, 9 PvP) listed here, plus %d id-only rows skipped)" % (D["totalSheetRows"], D["namedCount"], D["blankNameRowsIncluded"], D["emptyRowsSkipped"]))
L.append("")
L.append("Party size = ContentMemberType total players (column 6). Expansion = TerritoryType.ExVersion of the duty's territory; 'n/a' where the row has no territory.")
L.append("")
keyf = lambda d: (d["dutyClass"].split(" (")[0], d["members"]["totalPlayers"])
cnt = collections.defaultdict(collections.Counter)
for d in duties:
    cnt[keyf(d)][d["expansion"] if d["expansion"] is not None else "n/a"] += 1
rows = []
for (cl, n), c in sorted(cnt.items(), key=lambda x: (x[0][0], x[0][1])):
    rows.append((cl, n) + tuple(c.get(e, 0) for e in range(6)) + (c.get("n/a", 0), sum(c.values())))
table(["Duty class (INFERRED from ContentType + size)", "Players"] + [EX[e] for e in range(6)] + ["n/a", "Total"], rows)
tot = collections.Counter(d["dutyClass"].split(" (")[0] for d in duties)
L.append("Totals by class: " + ", ".join(f"{k} {v}" for k, v in sorted(tot.items(), key=lambda x: -x[1])) + ".")
L.append("")
L.append("### Party composition (ContentMemberType rows in use)")
L.append("")
mt = collections.defaultdict(list)
for d in duties:
    mt[d["members"]["contentMemberTypeId"]].append(d["id"])
rows = []
for k in sorted(mt):
    m = dm[mt[k][0]]["members"]
    r = m["rolesPerParty"]
    rows.append((k, m["totalPlayers"], m["parties"], m["playersPerParty"], (f"T{r['tank']}/H{r['healer']}/M{r['melee']}/R{r['ranged']}" if r else "none"), len(mt[k])))
table(["ContentMemberType id", "Total players", "Parties", "Per party", "Roles per party (INFERRED order T/H/Melee/Ranged)", "Duties"], rows)
L.append("Roles are per party. Alliance rows (total 24) read T1/H2/M3/R2 per party of 8 in the sheet; the meaning of this triple (minimum or composition) is not confirmed.")
L.append("")

# 3 MSQ required duties
req = [d for d in duties if d["msqRequired"]]
gate_only = [d for d in req if d["msqRequiredViaGateOnly"]]
L.append("## 3. Duties required by the main scenario (%d duties: %d direct, %d only through a prerequisite gate)" % (len(req), len(req) - len(gate_only), len(gate_only)))
L.append("")
L.append("Definition (sheet evidence, parameter meaning INFERRED from names): an MSQ quest has an `INSTANCEDUNGEON#` quest parameter whose argument is an InstanceContent row (mapped to ContentFinderCondition through InstanceContent.ContentFinderCondition), or lists the duty in `Quest.InstanceContent[]` (accept prerequisite: duty must be cleared; only quest 65899 艾奧傑亞的支柱 uses it, with the three Hard primals). A parameter equal to the quest's own `InstanceContentUnlock` would be an unlock reward, not an entry; none of the MSQ references turned out to be of that kind (`msqReferencedOnly` = 0). **Gates:** the sheet `QuestAcceptAdditionCondition` adds accept conditions to 4 MSQ quests; two of them (65961 慶功會為誰而開 and 69307 光之戰士的起源) require the non-MSQ quest 66031 希望之光, whose prerequisite chain contains the three Crystal Tower quests 古代人迷宮 / 希爾科斯塔 / 暗之世界 that enter the three 24-player Crystal Tower alliance raids. These three are counted as required with role 'transitive gate' (`msqGateRequiredBy`, `msqRequiredViaGateOnly`). Quests 67199, 70057 and 69307 (and non-MSQ 66572) also carry an accept-condition value 17 that is not a quest id; its meaning is unknown (gap).")
L.append("")
def size_label(d):
    n = d["members"]["totalPlayers"]
    return {1: "solo", 4: "4", 8: "8", 24: "24"}.get(n, str(n))
sizes = sorted({size_label(d) for d in req}, key=lambda s: (s != "solo", int(s) if s.isdigit() else 0))
L.append("Counts below include the 3 gate-only alliance raids in the 24-player column.")
L.append("")
cnt = collections.defaultdict(collections.Counter)
for d in req:
    cnt[d["expansion"]][size_label(d)] += 1
rows = [(EX[e],) + tuple(cnt[e].get(s, 0) for s in sizes) + (sum(cnt[e].values()),) for e in sorted(cnt)]
rows.append(("Total",) + tuple(sum(cnt[e].get(s, 0) for e in cnt) for s in sizes) + (len(req),))
table(["Duty expansion"] + [f"{s} players" for s in sizes] + ["Total"], rows)
L.append("Combined view requested (solo = MSQ quest battles counted by the quest's expansion; 4/8/24 = required duties counted by the duty's territory expansion; 24 = Crystal Tower alliance raids via the 希望之光 gate):")
L.append("")
qbx = collections.Counter(q["expansion"] for q in msq for b in q["questBattles"])
rows = [(EX[e], qbx[e], cnt[e].get("4", 0), cnt[e].get("8", 0), cnt[e].get("24", 0)) for e in range(6)]
rows.append(("Total", sum(qbx.values()), sum(cnt[e].get("4", 0) for e in cnt), sum(cnt[e].get("8", 0) for e in cnt), sum(cnt[e].get("24", 0) for e in cnt)))
table(["Expansion", "solo (quest battles)", "4 (dungeons+4-man trials)", "8 (trials)", "24 (alliance raids)"], rows)
L.append("Same, by class and size:")
L.append("")
cnt2 = collections.defaultdict(collections.Counter)
for d in req:
    cnt2[d["dutyClass"].split(" (")[0]][size_label(d)] += 1
rows = [(k,) + tuple(cnt2[k].get(s, 0) for s in sizes) for k in sorted(cnt2)]
table(["Class"] + [f"{s} players" for s in sizes], rows)

# 4 DawnContent coverage
L.append("## 4. Client NPC party systems (DawnContent) versus MSQ-required duties")
L.append("")
dc = [d for d in req if d["clientNpcPartyCovers"]]
kinds = collections.Counter()
for d in dc:
    for r in d["dawn"]:
        kinds[r["kind"].split(" (")[0]] += 1
rows = []
for s in sizes:
    a = [d for d in req if size_label(d) == s]
    b = [d for d in a if d["clientNpcPartyCovers"]]
    rows.append((f"{s} players", len(a), len(b), len(a) - len(b)))
rows.append(("All", len(req), len(dc), len(req) - len(dc)))
table(["Party size", "MSQ-required duties", "With a DawnContent row", "Without"], rows)
L.append("DawnContent rows total: %d (rows 1-35 carry member NPC lists = Trust; rows 200-238 carry none = Duty Support; split INFERRED). Rows by kind among covered MSQ duties: %s." % (sum(1 for d in duties for r in d["dawn"]), dict(kinds)))
L.append("")
per_exp = collections.defaultdict(lambda: [0, 0])
for d in req:
    per_exp[d["expansion"]][0] += 1
    per_exp[d["expansion"]][1] += d["clientNpcPartyCovers"]
table(["Duty expansion", "MSQ-required", "With DawnContent row"], [(EX[e], per_exp[e][0], per_exp[e][1]) for e in sorted(per_exp)])
L.append("The DawnContent sheet gives which duties the client covers and (Trust rows only) the candidate member NPC rows with names. It does not give the party's role composition; Duty Support rows list no members.")
L.append("")

# 5 quest battles
L.append("## 5. Quest battles in the main scenario")
L.append("")
qbs = [(q, b) for q in msq for b in q["questBattles"]]
c = collections.Counter(q["expansion"] for q, b in qbs)
cq = collections.Counter(q["expansion"] for q in msq if q["questBattles"])
table(["Expansion (of quest)", "Quests with a quest battle", "Quest-battle parameters"], [(EX[e], cq[e], c[e]) for e in sorted(c)] + [("Total", sum(cq.values()), sum(c.values()))])
via = collections.Counter(b["resolvedVia"] for q, b in qbs)
L.append("Resolution: " + "; ".join(f"{k}: {v}" for k, v in via.items()) + ". Party size of the quest battle (from the territory's ContentFinderCondition ContentType 7 row where resolved):")
L.append("")
ps = collections.Counter()
for q, b in qbs:
    cf = b.get("cfc")
    ps[b.get("totalPlayers", "unresolved")] += 1
table(["Players", "Quest battles"], sorted(ps.items(), key=lambda x: str(x[0])))
L.append("The QuestBattle sheet has 201 rows (ids 0-200); later quest battles (params 5001..5082) exist only as ContentFinderCondition rows of ContentType 7 (82 rows). Every one of the 85 resolves to a ContentFinderCondition row that is listed in `duties.json` (field `questBattle`; the 192 blank-name link-type-5 rows are included).")
L.append("")
L.append("MSQ quests whose sheet marks a duty entry (listener 5010000) but carry no INSTANCEDUNGEON/QUESTBATTLE parameter: " + ", ".join(f"{q['id']} {q['name']}" for q in msq if q["dutyEntryUnresolved"]) + ". These may be instanced areas without a ContentFinderCondition or duties not resolvable from the sheet; **gap**.")
L.append("")

# 6 required > 4
L.append("## 6. Everything required by the main scenario with more than 4 players (%d duties)" % sum(1 for d in req if d["members"]["totalPlayers"] > 4))
L.append("")
rows = []
for d in req:
    n = d["members"]["totalPlayers"]
    if n > 4:
        rows.append((d["id"], d["name"], d["dutyClass"].split(" (")[0], n, EX[d["expansion"]] if d["expansion"] is not None else "n/a", d["classJobLevelRequired"], "yes" if d["allowUndersized"] else "no", "yes" if d["clientNpcPartyCovers"] else "no",
                     (", ".join(f"{r['quest']}" for r in d["msqRequiredBy"]) or "") + ("; via gate " + ", ".join(f"{r['msqQuest']} (gate {r['gateQuest']})" for r in d["msqGateRequiredBy"]) if d["msqGateRequiredBy"] else "")))
table(["CFC id", "Name (TC)", "Class", "Players", "Expansion", "Lv", "Unrestricted/undersized flag", "DawnContent", "Required by MSQ quest(s)"], rows)
L.append("All other >4 requirements are 8-player trials (Hard and normal 8-player trials). The three 24-player entries are required only through the 希望之光 gate and are listed with the gate quest in `msqGateRequiredBy`. No 8-player raid is required in this sheet. Duties reached only through cutscene or Lua flows are invisible here (README gaps).")
L.append("")

# 7 job quests
L.append("## 7. Job quests (job-quests.json)")
L.append("")
rows = []
for j in J["jobs"]:
    u = j["unlockQuest"]
    rows.append((j["classJob"], j["nameTC"], j["abbreviation"], j["kind"].split(" (")[0], j["role"] or "-", j["startingLevel"], f"{u['id']} {u['name']} Lv{u['level']}" if u else "-", j["chainCount"], len(j["parentClassChain"]), len(j["roleQuests"])))
table(["Id", "Name", "Abbr", "Kind", "Role", "Start Lv", "Unlock quest", "Own chain", "Parent-class chain", "Role quests"], rows)

(OUT / "summary.md").write_text("\n".join(L), "utf-8")
print("ok", len(L))
