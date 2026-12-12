# x-sb-1 READY

**Verdict: ready-data-only.** Inventory (41 quests) plus 13 inert draft definitions and scene maps. `register.json` `quests: []`. Nothing becomes playable from this patch alone.

**Version chosen:** ours (no work/codex/takeover2/x-sb-1 exists). Codex's work/codex/sb-base/routes/main.json is a clue only; its first 41 ids match our order (lane STATUS section 2). Names come from the generator reading the TC sheets, not from Codex.

**Fix applied (the one REVIEW nit):** `installedBuild` in register.json and inventory.json no longer carries the absolute install path (`<TC install>/素材提取/named_tables/exd`). Both REVIEW nits accounted for (nit 2, the HEAD hash in STATUS.md, is documentation: apply check now also passes at 1ae7ebde, see below). The patch was edited textually (2 lines), nothing else changed.

**Files FINAL/x-sb-1.patch adds (30 new, 0 modified), all under data/original-client/quests/e27-x-sb-1/:** register.json, inventory.json, check.py, test_check.py, 13 drafts (67984 67985 67986 67988 67990 67992 67997 68171 67998 68003 68006 68007 68013 .json) and 13 scenes/<id>.json. `git apply --check` OK at HEAD 1ae7ebde.

**Hooks the integrator must add:** none. Drafts carry `e27.registered=false` and sit in `e27-x-sb-1/` (not `quests/scenes/`); no src/ or tools/ code enumerates `e27-*` (re-grepped `git grep` at HEAD: only DutyQuestResults.cs and StoryQuests.cs enumerate their own directories). To make a draft playable later: merge its entry into playable.json and its scene map into quests/scenes/<id>.json after the blocker is gone.
**Switch:** none (inert). `OF_SCENES_NEW=1` would be needed for multi-target steps, as for other post-2.0 quests.

**Playable after integration: 0 now.** 13 drafts are one capability from playable: all blocked by unserved territory NPC data (no data/original-client/npcs/<T>.json for 635 神拳痕 [67984 67985 67986 67990 67997 68171], 612 基拉巴尼亞邊區 [67988 67990 67998 68003], 620 基拉巴尼亞山區 [67992], 628 黃金港 [68006 68007], 613 紅玉海 [68013]). The 5 Lv61-62 drafts (67998 68003 68006 68007 68013) also need quest-exp.json levels above 60 (clamped to Lv60 values by QuestExpTable.Original, ClientQuests.cs:271). 68004 訴說多瑪的人 is the only territory-clean quest but its seq-2 speaker mapping (寶明/寶山/緋桐) is an OPEN proposal. 28 quests are blocked by closed capabilities (eobj-interact 9, event-enemies 4, quest-battle 3, instance-duty 1) or untyped steps. Even after unblocking, each needs live measurement in the original client (scene dispatch, fade, reward EXP); nothing was played.

**Checks run (patch really applied in an empty scratch git dir; tool run against root D:/Download/remake read-only):**
- `check.py --root D:/Download/remake --lane <scratch lane> --sheets`: PASS (sheets). It re-reads the TC sheets (names/levels/ENpc/EObj/PlaceName/territory rows) and the served state at HEAD.
- `test_check.py --root D:/Download/remake --sheets`: 15/15 (13 of them negative mutations).
- Own spot-check: 139 distinct CJK names in the lane (quest, ENpc, item, kill-target names) looked up verbatim in the installed TC exd sheets (Quest, ENpcResident, BNpcName, EObjName, PlaceName, Item, ContentFinderCondition, TerritoryType): all found except 古舊的筆記, which is in EventItem_2000000_tc.exd (quest event item, found there). 10 random samples ok. Reviewer additionally checked 40 entries.
- Kill display names stay `OPEN` (no invented BNpcName).
**Conflicts with other lanes:** none. Quest id sets of x-sb-1 (13 drafts), x-sb-2 (7), x-sb-3 (9), x-sb-4 (17) are pairwise disjoint (computed from the patches); each lane writes only its own `e27-x-sb-N` folder. x-sb-2 and x-sb-3 STATUS also mention territories 612/613/620/628/635 as unserved; a single npcs/<T>.json for these would unblock drafts in several lanes at once.
