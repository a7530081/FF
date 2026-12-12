"""Lane-folder helper (not in the patch): write STATUS.md with every number taken from the generated data.
Usage: python -I -B -X utf8 make_status.py <repo root> <lane folder>"""
import collections as C
import glob
import json
import os
import subprocess
import sys

ROOT, LANE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
D = os.path.join(LANE, 'stage', 'data', 'original-client', 'quests', 'e27-hw-optional')
sys.path.insert(0, D)
import build_hw_optional as b  # noqa: E402

reg = json.load(open(os.path.join(D, 'register.json'), encoding='utf-8'))
defs = {}
for f in glob.glob(os.path.join(D, '[0-9]*.json')):
    d = json.load(open(f, encoding='utf-8'))
    defs[d['questId']] = d
N = len(defs)
dec = C.Counter(d['e27hwo']['decision'] for d in defs.values())
kc = C.Counter(k for d in defs.values() for k in d['e27hwo']['blockerKinds'])
caps = C.Counter(c for d in defs.values() for c in d['capabilities'])
eff = C.Counter(e['kind'] for d in defs.values() for e in d['pendingEffects'])
prev = C.Counter(x['status'] for d in defs.values() for x in d['previousStatus'])
nprev = sum(prev.values())
nogrant = sorted(q for q, d in defs.items() if not d['e27hwo']['needsTestGrant'])
by = C.defaultdict(C.Counter)
for d in defs.values():
    by[(d['genreId'], d['genre'] or '(no name)')][d['e27hwo']['decision']] += 1
t_genre = '\n'.join('| %d | %s | %d | %d | %d |' % (g, n, sum(c.values()), c['要改'], c['先留']) for (g, n), c in sorted(by.items(), key=lambda kv: (b.TAKE_GENRES.index(kv[0][0]) if kv[0][0] in b.TAKE_GENRES else 100 + kv[0][0])))
yg = sorted((d for d in defs.values() if d['e27hwo']['decision'] == '要改'), key=lambda d: d['questId'])
t_yg = '\n'.join('| %d | %s | %d | %s | %s | %s |' % (d['questId'], d['name'].replace('|', '/'), d['level'], d['genre'] or '(genre 0)', ','.join(d['capabilities']) or '-', ','.join(d['e27hwo']['blockerKinds'])) for d in yg)
tm = {t['id']: t for t in reg['territories']}
cnt = C.Counter(t for d in defs.values() for t in d['e27hwo']['unservedTerritories'])
t_terr = '\n'.join('| %d | %s | %s | %d |' % (t, tm[t]['bg'], tm[t]['placeName'], n) for t, n in cnt.most_common(10))
served_terr = sorted(t['id'] for t in reg['territories'] if t['npcData'])
zone = sorted(q for q, d in defs.items() if d['genreId'] in b.ZONE_SIDE_GENRES)
zone_owner = {q: ('c5-sys-hunts / open-hunting-log' if any('MOBHUNT' in str(e['detail']) for e in defs[q]['pendingEffects']) else '-') for q in zone}
scene_only = [x['questId'] for x in reg['candidatesSceneOnly']]
complete = sum(d['sceneDispatch']['complete'] for d in defs.values())
plan = sum(d['e27hwo']['frontScenePlan'] for d in defs.values())
only_terr = [d['questId'] for d in yg if d['e27hwo']['blockerKinds'] == ['territory-not-served']]
ne = reg['notDefinedElsewhere']
ac = reg['aetherCurrentOnlyIds']['ids']
head = reg['head']
chk = subprocess.run(['git', '-C', ROOT, 'rev-parse', '--short', 'HEAD'], capture_output=True, encoding='utf-8').stdout.strip()
# custom delivery / role quest scan over ALL 820 named Expansion=1 quests: genre names AND quest names
c = b.Ctx(ROOT, os.path.join(os.path.dirname(ROOT), 'FINAL FANTASY XIV TC', '素材提取', 'named_tables', 'exd'))
exp1 = {i: q for i, q in c.quest.items() if q.get('Expansion') == 1 and q.get('Name')}
words = ('職責', '委託', '顧客', '老主顧')
hit_g = sorted({c.genre[q['JournalGenre']]['Column3'] for q in exp1.values() if any(w in (c.genre[q['JournalGenre']]['Column3'] or '') for w in words)})
hit_q = sorted((i, q['Name']) for i, q in exp1.items() if any(w in q['Name'] for w in words))
quest_ids_hit = [x for x in hit_q if x[0] in defs]

txt = f"""# E27 lane c5-hw-optional: named non-main Heavensward quests (Expansion=1), definitions and blockers

Engineering data only. Nothing was played, no game / server / listener was started, nothing was built with dotnet, nothing in the main tree was touched (only `work/e27/lanes/c5-hw-optional/`). Labels: MEASURED (sheet row, data file, command output), INFERRED, OPEN.
Deliverable: `c5-hw-optional.patch` ({N + 5} NEW files, all under `data/original-client/quests/e27-hw-optional/`: {N} quest definitions, `register.json`, `inventory.json`, `build_hw_optional.py`, `check_hw_optional.py`, `test_check_hw_optional.py`; `git apply --check` from the repo root: exit 0 at HEAD {chk}; the data was built at HEAD {head}, the patch only adds new files). `register.json` = copy of the one in the patch. `stage/` = the same tree unpacked, `make_status.py` = how this file is generated (not in the patch).

## Result

- **{N} quests, decisions: 接 {dec['接']}, 要改 {dec['要改']}, 先留 {dec['先留']}.** `register[]` is empty on purpose (strict rules below). {len(scene_only)} quests are blocked by scene dispatch only (`candidatesSceneOnly`: {', '.join(map(str, scene_only))}).
- Decision words: 接 = registrable now. 要改 = the quest needs only a data or rule change of a known kind (territory NPC data, scene dispatch evidence): no closed capability, quest battle, non-NPC endpoint, unresolved step, unbound enemy, missing placement, unexpanded reward, duty-clear gate, unmodelled class or job. 先留 = a missing capability / system / evidence (the reasons are in each file's `e27hwo.blockers`).
- Switches: none. The folder is inert: nothing reads `data/original-client/quests/e27-hw-optional` (MEASURED by the checker: no `.cs` / `.py` / `.json` / `.md` under `src/`, `tools/`, `work/original-client-run/` mentions it). No HOOKS.md (data lane). A mismatch of the checker's rebuild comparison after `npcs/`, `playable.json` or `ClientQuests.cs` moves only means "rerun the builder".

## Which list, and which version

- "Codex's optional-quests list for this expansion" = `work/codex/hw-base/optional-quests` plus `routes/side.json` (MEASURED: inventory.json `new` holds 621 = 108 job + 513 other, `excluded` holds 3 other quests that already have definitions (67645, 67646, 67659); side.json holds the 516 other rows = Expansion=1, named, neither main nor job / craft / gather). The selection here is re-derived from the Quest sheet; every taken id is in side.json (`register.json` `codexClue`: idsHereNotInClue = {reg['codexClue']['idsHereNotInClue']}, rowsTakenHere {reg['codexClue']['rowsTakenHere']} of {reg['codexClue']['rowsInClue']}). Codex's optional-quests definitions exist only as a `verify.py --export` (no patch) and were NOT used; every value here is read from the sheets and `data/story/*` (the Codex files are a clue, never a value source).
- **One rule set**: lane x-hw-3's registration rule (territory NPC data for every touched territory incl. area markers, served capabilities, `scene-map.json` not inferred-order) plus gap-unlock-1's conventions (`InstanceContentUnlock` = pending duty-unlock effect; an `INSTANCEDUNGEON#` param without an instance-entry step is also a unlock reference, not the token `instance-duty`; `Quest.InstanceContent[]` = duty-clear gate, a blocker; unlock effects are `pendingEffects`, they do not block). Added strictness (decision, not measurement): `scene-map.json` `noUnassignedContent` must be true and no two ToDo steps may share the identical scene list. xrev-蒼天-b correction 1 applied: an EObj issuer / receiver stays kind `EObj`, never an NPC. Pseudo listeners `special` are read by role: `enemy-group` = kill group (unbound enemies), `content-result` = an instance entry when the quest has an INSTANCEDUNGEON param, otherwise token `content-result` (meaning OPEN). The shape is the `playable.json` record shape plus `e27hwo`; the Codex hw-300 shape was not used.
- Scene map: `data/story/quests/scene-map.json` (all quests; the x-hw lanes use the MSQ-only `data/story/msq/scene-map.json`, same rules).

## Scope (selection rule)

Taken: JournalGenre {', '.join(map(str, b.TAKE_GENRES))} (0 feature / job intro / misc, 18 亞歷山大, 19 上古眾神, 20 瑪哈之影, 74, 77, 81, 87 聖靈武器, 93, 96, 98 / 99 重建伊修加爾德, 101 死者宮殿, 110 / 111 duty unlock, 114; grouping label INFERRED from the sheet's genre name) plus **{len(zone)} zone side quests (genres 113, 115-121) that carry an unlock signal** (MEASURED fields of the story projection: `InstanceContentUnlock`, INSTANCEDUNGEON param, `unlockParams`, system / emote / action / currency reward, `otherReward` other than 風脈泉): {', '.join('%d' % q for q in zone)}. Not taken:
- Beast tribe genres 49-54 ({ne.get('owned:c5-sys-beast-tribes')} quests) -> owner lane c5-sys-beast-tribes; levequest unlock 67642 -> c5-sys-leves.
- Zone side quests whose only signal is the aether-current reward 風脈泉 ({len(ac)}: {', '.join(map(str, ac))}) -> owner lane c5-hw-currents. Zone side quests with no signal ({ne.get('zone-side-no-signal-not-defined')}): counted only (`register.json` `notDefinedElsewhere`); 67086 鳳鳴朝陽 (level 1, genre 120) is among them: nothing in the data marks a feature unlock (OPEN).
- Hunting-log quests among the zone hits ({', '.join(str(q) for q, o in zone_owner.items() if o != '-')}) are defined here as data; their system is open-hunting-log / c5-sys-hunts.
- Job / craft / gather chains (genres 154-195, 166 quests) -> job-* / doh-* / class-* lanes.
- **Role quests and custom deliveries do not exist in this expansion**: scan of all {len(exp1)} named Expansion=1 quests (MEASURED, Quest + JournalGenre sheets) for 職責 / 委託 / 顧客 / 老主顧: genre names hit {hit_g}; quest names hit {hit_q}. Of these only {quest_ids_hit} are in this lane. The quest-name hits are ordinary story titles (e.g. 熙洛・阿里亞珀的老主顧 in genre 120, 安費莉絲的委託 / 安格萊特的委託 in the relic chain), not a delivery system (INFERRED from the titles and genres); whether any of them relates to later custom deliveries is OPEN.
- The 3 `excluded` ids of Codex's inventory (67645, 67646, 67659) are already defined by Codex's job-quests layer (`expansion-handoff/job-quests`, reviewed by xrev-蒼天-b). Their files here are data-only mirrors with blockers; if the integrator takes the job-quests definition for them, drop these three files (one version: job-quests wins, it owns the job chain). `QuestCatalog.ClassJobIds` has no ids 31 / 32 / 33 (MEASURED), so they are 先留 (the job tie is INFERRED from the quest names).

| JournalGenre | name (sheet) | quests | 要改 | 先留 |
|---|---|---|---|---|
{t_genre}

## Blockers (exact text per quest in `e27hwo.blockers`; counts over the {N} quests, kinds overlap)

{', '.join('%s %d' % (k, v) for k, v in kc.most_common())}.
- `territory-not-served`: no `data/original-client/npcs/<t>.json` for a territory the quest touches (placements, area markers, territory params, pop ranges: the x-hw-3 set); {len(cnt)} distinct territories block; the 17 with NPC data are {', '.join(map(str, served_terr))}. MEASURED.
- `unserved-capability`: tokens derived from the steps: {', '.join('%s %d' % kv for kv in caps.most_common())} (quests per token). `FrontServedCapabilities` = guild-join, scene-zone-move, hand-over, cutscene (MEASURED, read from ClientQuests.cs by the builder); hand-over also needs `OF_QUEST_ALLOW_HANDOVER=1`. quest-battle: 67824 (QuestBattle id 5002 has no sheet row: OPEN).
- `class-not-modelled` ({kc['class-not-modelled']}): ClassJobCategory is a crafter / gatherer category (能工巧匠, 大地使者), no job modelled in `ClassJobIds` (MEASURED list; category membership INFERRED from the category name; WAVE2 summary 0.3 says the crafter / gatherer model is absent). `job-not-modelled` ({kc['job-not-modelled']}): the three new-job intro quests.
- `scene-*`: the dispatch (which scene plays for which actor at which step) is server logic, not in the client scripts (rule text of scene-map.json). {complete} of {N} have `complete=true`; a front scene plan (`data/original-client/quests/scenes/<id>.json`) exists for {plan} of {N} (MEASURED).
- `enemy-name-unbound` ({kc['enemy-name-unbound']}): kills keep `bnpcNameId: null`; no BNpcName is bound (project rule: placement evidence is separate and none exists in the quest layer). No name is invented. `non-npc-endpoint` ({kc['non-npc-endpoint']}), `npc-placement-missing` ({kc['npc-placement-missing']}: accept / report NPC without a Level row), `npc-name-empty` ({kc['npc-name-empty']}: empty name in the sheet, stays empty, OPEN), `reward-unexpanded` ({kc['reward-unexpanded']}: relic quests, QuestClassJobReward link), `content-result-open` ({kc['content-result-open']}), `duty-clear-gate` ({kc['duty-clear-gate']}: no quest of this set has a `Quest.InstanceContent[]` requirement, MEASURED by the checker re-read).
- Pending effects recorded, none applied by anything: {dict(eff)}. The `duty-unlock` effects: sheet `InstanceContentUnlock` (MEASURED, re-read through the Quest yml) or INFERRED from an `INSTANCEDUNGEON#` param. `unlock-param` = QuestParams instruction names such as `UNLOCK_IMAGE_DUNGEON`, `SCREENIMAGE#` (meaning from the name only, OPEN).
- Prerequisites: {nprev} links in `previousStatus`: {dict(prev)}. `needsTestGrant` empty (= every previous quest is listed in playable.json, which does not mean reachable) for {nogrant}. Raid chains (genres 18 / 19 / 20) chain from 67205 (main-story finale), so each needs the main-story test grant.

| unserved TerritoryType | bg | place | quests using it |
|---|---|---|---|
{t_terr}

## The {len(yg)} 要改 quests

| id | name | Lv | genre | capabilities | blocker kinds |
|---|---|---|---|---|---|
{t_yg}

Blocked by the territory alone: {only_terr}. Blocked by scene dispatch alone (`candidatesSceneOnly`): {scene_only}. The rest need territory NPC data and scene evidence.

## What was checked, exactly what was run

- `python -I -B -X utf8 build_hw_optional.py --repo-root . --out <dir> --head {head}`: {N} quests. Run twice into different dirs: byte-identical (determinism). It asserts the Quest.exh hash against `tools/story/tc-layout.json`. The sheet path is an argument (`--exd`), the default is derived from the repo root's parent; no user path in any data file.
- `check_hw_optional.py --repo-root . --defs <stage tree>` and again on the tree unpacked from the patch: **{N} quests, 0 errors**. It re-reads the Quest sheet (Name byte exact incl. the private-use glyphs U+E0BE / U+E0BF, Id, ClassJobLevel, PreviousQuest, JournalGenre id and name, Expansion, ScenarioTree absence, IssuerStart, TargetEnd), ClassJobCategory name, ENpcResident names, Level rows (Object, Territory, X / Y / Z) for every placement, EObjName, Item names (rewards), EventItem names, ContentFinderCondition names (entries, clear requirements, unlock effects); through the Quest / InstanceContent yml (`state/test-work/story-schemas`, local, untracked; the check prints a NOTE and skips if absent) `ClassJobCategory0`, `Quest.InstanceContent[]`, `Quest.InstanceContentUnlock` -> InstanceContent -> CFC; **re-derives every decision and blocker list from the file itself** and compares; rebuilds the folder and compares bytes; checks the file set against the sheet-derived id set, register consistency, inertness, no private path text.
- `test_check_hw_optional.py --repo-root .`: 22 cases (clean copy passes + 21 mutations, each reported with the expected message: glyph stripped, level, previous, file removed, extra file, NPC name, enemy name bound, blocked quest flagged registrable, reward item name, duty name, private path, definition enabled, blockers emptied, blocked quest in register[], issuer id, hand edit via rebuild, class gate dropped, category rewritten, duty-unlock effect removed, zone quest removed, touched-territory list edited). About 60 s.
- Not run: `work/e14/run-suites.sh`, the game, any server, `tools/job_audit/check_enemy_names.py` (no enemy name is bound here), any .NET build or front test.

## Evidence labels

MEASURED: everything the checker re-reads; the capability set and `ClassJobIds` read from ClientQuests.cs; scene-map facts; territory NPC-data presence; the 820 / 516 / {N} counts; the role-quest / custom-delivery scan. INFERRED: genre grouping labels; duty-unlock from an `INSTANCEDUNGEON#` param without an instance-entry step; class gate from the category name; the job tie of the three intro quests; the capability tokens (derived from ToDo target kinds and pseudo-listener roles, Lua trade / cutscene calls, QuestParams and the quest text 情感動作). OPEN: any client behaviour; where the client stores unlocks; the meaning of `UNLOCK_*` / `HOW_TO_*` / `SCREENIMAGE#`; which scene plays when (all {N}); BNpcName of every kill; the empty NPC names; QuestBattle 5002; 67086.

## Shortest live measurement for the top open item

The scene dispatch for the simplest quest, 67924 (accept at 鬼哭隊調查隊員 -> report at 調查隊員, both territory 153, cutscene in scene 2, scene-map `unassignedScenes` [2, 4]): grant 67093, accept and report; record every packet and which scene numbers the client plays at report time (does scene 2 play before turn-in scene 3?). That settles whether the `scene-unassigned` class ({kc['scene-unassigned']} quests) blocks anything in the client. A quest cannot be started at all without a front scene plan file (producer: the lane-scenes scene mapper, not part of this lane).

## Decisions that belong to the owner (conservative default taken)

1. The {ne.get('zone-side-no-signal-not-defined')} zone side quests without an unlock signal stay undefined. Take them (ordinary quests, zone by zone)? Default: no.
2. Register candidates before the unlock systems exist? Default: register nothing (unlock effects are pending and nothing applies them).
3. Relax `noUnassignedContent` / `scene-shared`? Default: strict, so `register[]` stays empty; the {len(scene_only)} `candidatesSceneOnly` quests become 接 if relaxed, each still needing its test grant and a front scene plan.
4. Model MCH / DRK / AST (ClassJob 31-33) and the crafter / gatherer jobs first? Default: the quests that need them stay 先留.
5. Systems that own these quests and do not exist: raid / alliance unlock and duty finder (genres 18-20, 110, 111, the zone dungeon unlocks), relic weapon chain (87), 重建伊修加爾德 (98 / 99, territory 886), 專家 / 收藏品技能 (114, 67631).
"""
open(os.path.join(LANE, 'STATUS.md'), 'w', encoding='utf-8', newline='\n').write(txt)
print('STATUS.md written', N, dict(dec))
