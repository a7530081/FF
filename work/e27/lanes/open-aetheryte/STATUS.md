# open-aetheryte lane (patch lane; main tree untouched)

## Delivered
- open-aetheryte-0001.patch (git apply --check OK): 4 NEW files under data/original-client/e27-open-aetheryte/: build_attunement_table.py, attunement-table.json (68 Aetheryte rows joined with npcs/*.json placement), check_open_aetheryte.py (7 checks), register.json.
- stage/ = the same files unpacked (used to run the builder/checker; REPO_ROOT=<repo> env points them at the real data). Inert: nothing in src/ or the front reads them.

## What exists already (MEASURED, file refs)
- Server: RunService.Travel.cs (TeleportQuery/Commit/Cancel, Return, SetHome, Aethernet same-group + attuned, ACS 203 codes), TravelHost.cs ops, ClientQuests Attuned set, RunService.Quests.cs:279 AetheryteAttune, event_flow.py:1205-1230 (talk handler -> attune -> ACS 509 -> menu scene 0; menu returns [4,dest] aethernet, [1] home), travel/aetherytes.json (68 rows: 27 teleport-listed, 41 shards, groups 1/2/3/4/5), zone_c.py:156 unlock links 1 and 4 set for every character at login.
- Tutorial attunement: unlocks.json set aetheryte-tutorial = quests 65621, 65644, 65645, 65659, 65660, 66104, 66105, 66106 (all named 冒險者入門); served via intro_tour.
## Findings (new)
- Handler id = 0x50000 + Aetheryte id for all 45 placed rows (checked, handlerRuleMatches).
- Of 68 rows, 45 have an ENpc/EObj placement, 23 do not (list in attunement-table.json gaps): shards 31,32,38,39,40,45,46,54,88,93,94,95 and aetheryte 16 瞭望陣營地 (territory 180) lack placement only; 55 狼獄停船場 (250), 62 金碟遊樂園 and shards 63-69, 89 (144/388) lack placement and arrival. These cannot be attuned/used by talk until placement data exists (INFERRED: missing territory npc files or non-ARR layers).
- GeneralAction 7 傳送 -> Action 5, UnlockLink col 0; GeneralAction 8 返回 -> Action 6, col 57 (cooldown group); Action 5 UnlockLink 4, Action 6 UnlockLink 1 (TC sheets read via tools/job_audit/local_excel.py).
## OPEN (not claimed)
1. Which quest/event grants UnlockLink 4 (Teleport) and 1 (Return) in the original: not found in local sheets read; project grants both at login (design simplification). A live check of a fresh character without bits is needed.
2. Teleport fee: client GetTeleportCost 0xa1d390 untraced; web search (one standard search) found only community statements (distance + 100 gil, 999 cap before 6.0; no exact formula). teleport-fee-v1 stays a labelled project rule; client-shown vs server-charged mismatch cannot be excluded without live compare.
3. Whether attuning a main aetheryte also attunes its shards (no source found); each shard is currently attuned by its own talk.
4. Aethernet menu list content, refused-after-menu behaviour, favourites (ACS 508), free-teleport slots (PlayerSetup 0x3e6/0x3e8) are served nowhere / unmeasured live.
5. Missing capability for the 23 gaps: placement extraction for those layers (no packet missing; data missing).
## Ran / not run
Ran: builder, checker (OK 7 checks), git apply --check. Not run: .NET, game, any server, live client.
