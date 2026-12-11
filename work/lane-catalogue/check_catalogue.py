import json, re, collections
O = "D:/Download/remake/work/lane-catalogue/changed/data/original-client/catalogue/"
m = json.load(open(O + "msq.json", encoding="utf-8"))["quests"]
dd = json.load(open(O + "duties.json", encoding="utf-8"))
d = dd["duties"]
jq = json.load(open(O + "job-quests.json", encoding="utf-8"))["jobs"]
pos = {q["id"]: q["order"] for q in m}
bad = [(q["id"], p) for q in m for p in q["previousQuests"] if p in pos and pos[p] >= q["order"]]
missing = [(q["id"], p) for q in m for p in q["previousQuests"] if p not in pos]
dids = {x["id"] for x in d}
dangling = [(q["id"], r["cfc"]) for q in m for r in q["requiresDuties"] + q["requiresDutiesViaGate"] if r["cfc"] not in dids]
qbmiss = [(q["id"], b["cfc"]) for q in m for b in q["questBattles"] if not b.get("cfc") or b["cfc"] not in dids]
print("msq", len(m), "unique", len(pos), "order violations", len(bad), "prereqs outside MSQ", len(missing), "dangling duty refs", len(dangling), "quest battles without a listed CFC", len(qbmiss))
assert not bad and not missing and not dangling and not qbmiss
print("duties", len(d), "unique", len(dids))
# CFC.UnlockQuest vs quest InstanceContentUnlock
both = [x for x in d if x["unlockQuest"] and x["questsUnlockingViaReward"]]
agree = [x for x in both if x["unlockQuest"]["id"] in {q["quest"] for q in x["questsUnlockingViaReward"]}]
print("CFC.UnlockQuest populated", sum(1 for x in d if x["unlockQuest"]), "reward-unlock populated", sum(1 for x in d if x["questsUnlockingViaReward"]), "both", len(both), "agree", len(agree))
print("disagree sample", [(x["id"], x["name"], x["unlockQuest"]["id"], [q["quest"] for q in x["questsUnlockingViaReward"]]) for x in both if x not in agree][:6])
# verbatim marker
txt = open(O + "duties.json", encoding="utf-8").read() + open(O + "msq.json", encoding="utf-8").read() + open(O + "job-quests.json", encoding="utf-8").read()
print("occurrences of unresolved macro marker 〔…〕 in all three files:", txt.count("〔…〕"))
names = [x["name"] for x in d if x["name"]] + [q["name"] for q in m]
print("names containing 〔…〕:", sum(1 for n in names if "〔…〕" in n))
# role quests
roles = collections.defaultdict(set)
for j in jq:
    if j["roleQuests"]:
        fam = collections.Counter(r["roleGenreName"].split("：")[0] for r in j["roleQuests"])
        non_story = {k for k in fam if not k.startswith("職能劇情任務")}
        ok = len(non_story) in (3, 4) or j["kind"].startswith("base")
        roles[j["abbreviation"]] = non_story
        if j["kind"] != "base class":
            assert len({r["roleGenreName"].split("：")[1] for r in j["roleQuests"]}) == 3, j["abbreviation"]
tank = {j["abbreviation"] for j in jq if j["role"] == "tank" and j["roleQuests"] and j["kind"] != "base class"}
print("role quest genres per tank job:", {a: sorted(roles[a]) for a in sorted(tank)})
assert all(all("防護" in g for g in roles[a]) for a in tank)
print("ok")
