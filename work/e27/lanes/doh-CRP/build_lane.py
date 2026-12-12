"""Lane doh-CRP builder: regenerates stage/ (the exact tree the patch adds) and the patch from the repo data. Read-only on the repo.
usage: build_lane.py [--root D:/Download/remake]"""
import json, subprocess, sys, shutil, hashlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[sys.argv.index('--root') + 1]) if '--root' in sys.argv else HERE.parents[3]
STAGE = HERE / 'stage'
sys.path.insert(0, str(STAGE / 'tools/e27-doh-CRP'))
import crp_lib as L  # noqa: E402

DATA = STAGE / 'data/original-client/quests/e27-doh-CRP'
snap = DATA / L.SCENE_SNAPSHOT
R = L.derive(ROOT, snap)
F = {"facts": R["facts"], "served": R["served"], "registered": R["registered"]}
for old in DATA.glob('*.json'):
    if old.name != L.SCENE_SNAPSHOT:
        old.unlink()


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding='utf-8', newline='\n')


rows = []
for qid, d in R['defs'].items():
    d = dict(d)
    d['blockers'] = L.blockers(d, F)
    d['registrable'] = False
    d['registrableWhy'] = [b['code'] for b in d['blockers']]
    d['sources'] = ["data/story/quests/quests/%d.json" % qid, "data/story/scenes/%d.json" % qid, "data/story/jobquests/CRP.json", "TC sheets Item/Recipe/Gathering*/ClassJob"]
    dump(DATA / ("%d.json" % qid), d)
    rows.append(d)

cap_only = [d['questId'] for d in rows if set(d['capabilitiesNeeded']) <= R['served']]
clean = [d['questId'] for d in rows if not [b for b in d['blockers'] if b['code'] in ('scene-dispatch-weak', 'scene-dispatch-missing', 'multi-npc-hand-over', 'npc-unplaced', 'capability-unserved')]]
register = {
    "schema": 1, "lane": L.LANE, "status": "INERT lane data: no loader reads this folder; nothing is merged into playable.json / definitions / indices",
    "register": [],
    "registerWhyEmpty": "three preconditions fail for every quest (see preconditions); a registered CRP quest would be offered to any job (CategoryJobs has no 木工師), its prerequisite 65720 is unreachable (no CRP guild-join row), and its hand-over would advance without any item check or removal",
    "capabilityClean": clean,
    "capabilityCleanMeaning": "quests whose needed capabilities are all served and whose dispatch/NPC/multi-trade checks pass; NOT registrable until the preconditions hold. Order = chain order.",
    "capabilitiesNeededButServed": cap_only,
    "preconditions": [
        {"id": "P1-class-gate", "detail": "ClientQuests.ClassJobIds gets CRP=8 and CategoryJobs gets 木工師 -> [CRP] (ClassJob row 8 / ClassJobCategory name verbatim from the sheet); AcceptBlock then needs a character crafting-class level model (level uses the selected job today)"},
        {"id": "P2-guild-join", "detail": "guild-join-results.json needs a CRP row for 65720 (scene 0 return: select{if GetClassLevel(CLASS_JOB_WOODWORKER) >= 0 then result 7}, same shape as THM) and the join must create the class level record", "supplied": "65720.json e27.guildJoinRow (data only)"},
        {"id": "P3-hand-over-items", "detail": "a hand-over that checks item id, quantity and HQ against the TC inventory and removes them (HandOver today only checks the NPC), plus a source of crafted items (crafting/gathering/vendor)"}],
    "outsideRange": R['outside'],
    "front": {"served": sorted(R['served']), "classJobIds": sorted(R['facts']['classJobIds']), "categoryJobs": sorted(R['facts']['categoryJobs']), "guildJoinClasses": sorted(R['facts']['guildJoinClasses'])},
}
# the data-only guild-join row for 65720 (shape of guild-join-results.json classes[...])
g = [x for x in json.load(open(ROOT / 'data/story/scenes/65720.json', encoding='utf-8'))['scenes'][0]['steps'] if x['method'] == 'return' and x['args']]
join_row = {"questId": 65720, "name": R['defs'][65720]['name'], "issuer": R['defs'][65720]['issuer']['name'], "issuerTerritory": R['defs'][65720]['issuer']['territoryId'],
            "issuerEnpcBaseId": R['defs'][65720]['issuer']['id'],
            "sceneReturns": [{"cond": None, "args": json.dumps(g[0]['args'], ensure_ascii=False)}, {"cond": None, "args": "[]"}],
            "evidence": "client-lua-static (scenes/65720.json scene 0 returns), same extraction as guild-join-results.json"}
d65720 = json.load(open(DATA / '65720.json', encoding='utf-8'))
d65720['e27'] = {"guildJoinRow": join_row}
dump(DATA / '65720.json', d65720)
dump(DATA / 'register.json', register)
cc = L.codex_compare(ROOT, R)
dump(DATA / 'codex-compare.json', {"schema": 1, "lane": L.LANE, "headers": R['headers'], "rows": cc,
                                   "legend": {"OK": "equal / consistent", "MISMATCH": "differs from the local sheets or the quests", "GAP": "no coverage for this class", "HAZARD": "code reading: can go wrong at integration"}})
inv = {"schema": 1, "lane": L.LANE, "classJob": {"id": L.CRP_CLASSJOB, **R['classJob']}, "headers": R['headers'], "meta": R['meta'],
       "quests": [{"questId": d['questId'], "name": d['name'], "level": d['level'], "previous": d['requirements']['previous'],
                   "items": [(x['itemId'], x['name'], x['quantity'], 'HQ' if x['hqRequired'] else 'NQ/HQ') for x in d['itemRequirements']],
                   "blockers": [b['code'] for b in d['blockers']]} for d in rows]}
dump(DATA / 'inventory.json', inv)

# ---- patch (new files only, plain git apply)
files = sorted(p for p in STAGE.rglob('*') if p.is_file())
out = []
for p in files:
    rel = p.relative_to(STAGE).as_posix()
    text = p.read_bytes().decode('utf-8')
    assert '\r' not in text and text.endswith('\n'), rel
    lines = text.split('\n')[:-1]
    out.append("diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n" % (rel, rel, rel, len(lines)) + "".join("+" + l + "\n" for l in lines))
(HERE / '0001-doh-CRP-quest-definitions-and-checker.patch').write_bytes("".join(out).encode('utf-8'))
print('files', len(files), 'clean', clean, 'capOnly', cap_only)
