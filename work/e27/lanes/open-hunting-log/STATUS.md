# open-hunting-log lane (patch lane; main tree untouched)

## Delivered
- open-hunting-log-0001.patch: 4 NEW files under data/original-client/e27-open-hunting-log/ (build_hunting_log.py, hunting-log.json 549 KB, check_hunting_log.py 87 checks, register.json). `git apply --check` from repo root: see end of file.
- stage/ = the same files unpacked (builder/checker were run from there with REPO_ROOT=<repo>). Inert: nothing in src/ or the front reads them; register.json touches no shared list.

## What the original requires (MEASURED from TC sheets via tools/job_audit/local_excel.py, read-only)
- MonsterNote 600 rows = 12 logs x 50 pages. Row id = ClassJob id*10000 + page for 9 classes (GLA 1, PGL 2, MRD 3, LNC 4, ARC 5, CNJ 6, THM 7, ACN 26, ROG 29; names equal ClassJob.Column0). Jobs (PLD, WAR, BLM...) have no own log (parent class). 1000001/2000001/3000001 = 黑渦團/雙蛇黨/不滅隊 Grand Company logs, only 30 pages each populated (INFERRED id meaning).
- Page: Column0 name (劍術士01), Column1 INFERRED exp (75 .. 21500, monotonic), Column2-5 MonsterNoteTarget ids (1-2 used), Column6-9 INFERRED kills (1-6).
- MonsterNoteTarget 850 rows (849 used): Column1 = BNpcName row (MEASURED: resolves to the on-page monster, names verbatim in hunting-log.json), Column0 INFERRED icon, Column2-7 PlaceName (3 regions + 3 sub-areas; per-city meaning INFERRED), Column8 OPEN.
- ParamGrow HuntingLogExpReward/MonsterNoteSeals non-zero only at levels 1/10/20/30/40 (2500/10000/20000/30000/40000; seals 1181/2141/3603/0/0). Meaning (rank-clear reward?) INFERRED, not proven.
- Unlock quests (data/story/quests/quests, 17 quests, all already in playable.json): 8 start-class twins carry UNLOCK_IMAGE_MONSTER_NOTE 32 + HOW_TO_MONSTER_NOTE 45 (65557 ARC, 65558 CNJ, 65559 LNC, 65789 GLA, 65847 MRD, 65881 THM, 65989 ACN, 66069 PGL); the other 9 (65638 ROG, 65667/8/9, 65821, 65846, 65880, 65988, 66068) carry only the Lua instruction LOGMESSAGE_MONSTER_NOTE_PAGE_UNLOCK (values 1007 LNC,1008 ARC,1009 CNJ,1010 GLA,1013 PGL,1014 THM,1015 MRD,1016 ACN,1020 ROG; meaning of the value OPEN). Names/issuers in unlockQuests[].
- Spawn coverage: every BNpcName of the 9 class logs (59-68 each) has an ambient group in data/original-client/spawns (17 territories), all tier legacy_layout_candidate (client LVD holds no BattleNPC). All 450 class pages are fully spawnable in principle. Grand Company logs 21-22 of 30 names covered.

## What our server has (MEASURED greps, src/ work/original-client-run docs)
- No handler, packet, state or table for MonsterNote/hunting log anywhere (grep MonsterNote|HuntingLog in src, work/original-client-run: only level_packets.py reading ParamGrow column names). docs/original-client-features.md:219 lists it UNTESTED; docs/gap-ledger.md N07/Q02 only mention the sheets.
- Usable pieces already present: FieldKillView carries BNpcNameId + Level (src/Reimagined.Server/FieldWorld.cs:29) and StoryQuestHost.OnKill consumes kills; FrontServedCapabilities = guild-join, scene-zone-move, hand-over, cutscene (ClientQuests.cs:105).

## Exact gap list (nothing patched for these)
1. Client-side data: which packet/unlock state carries hunting-log unlock and per-page progress is unknown (no TC opcode named for it in opcodes-tc-7.3.json; candidates: PlayerSetup unlock bitmask, a MonsterNote-progress block in the login burst, or an InfoProxy request). OPEN, needs a live capture of an original-client login.
2. Per-character kill tally (page, target, count, completed) + persistence: not built; data to drive it is now in hunting-log.json. Needs a consumer on FieldKillView.BNpcNameId (design choice: count only the character's own kills; party sharing OPEN).
3. Page unlock rule (level / previous page / rank) not in MonsterNote sheet; rank grouping of the 50 pages (which 5/10 pages form a rank) and the ParamGrow rank reward are INFERRED only. Needs the TC manual / 灰機 Wiki check or live.
4. Exp reward application: MonsterNote.Column1 meaning and any class/level modifier OPEN; not to be applied until confirmed.
5. Client UI opening (Hunting Log window ULD, "Monster note" menu entry, UNLOCK_IMAGE_MONSTER_NOTE rendering, LOGMESSAGE_MONSTER_NOTE_PAGE_UNLOCK message) needs the quest unlock reward packet path; docs show quest reward unlock params unhandled (MRD plan 65847 note "no repo handler found").
6. Grand Company logs: enlistment (GC quests) not served; id-to-company mapping INFERRED.
7. Spawn tier: all spawn evidence is legacy_layout_candidate; kills of those monsters count only where the field world actually spawns them.

## Ran / not run
Ran: builder, checker (87 checks, 0 failures; includes re-reading BNpcName from the sheets), git apply --check. Not run: .NET, game, any server, live client. No client behaviour is claimed.

git apply --check open-hunting-log-0001.patch (repo root): OK (4 new files, no conflicts at HEAD 35d2c69).
