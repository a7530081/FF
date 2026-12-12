# REVIEW c5-sys-chocobo-companion (2026-12-12, read-only review)

Verdict: **integrate-after-fix** (2 small fixes, below).

## Checks
- `git apply --check c5-sys-chocobo-companion-0001.patch` from the repo root: OK. 6 new files, no existing file changed.
- New paths: `src/Reimagined.OriginalFront/E27/ChocoboCompanion.cs`, `work/original-client-run/e27_chocobo_companion_{replay,check}.py`,
  `data/original-client/e27-sys-chocobo-companion/{companion-rules,replay-item-use,register}.json`. All are lane-owned new names. `make_patch.py` rebuilds the patch from `stage/`.
- Inert: `Attach` returns null unless `OF_E27_CHOCOBO_COMPANION=1` and the data file exists. `SpawnWired` is a constant false, so every 4868 use is refused and nothing is changed. All data files have `enabled:false`. No shared list is edited.
- HOOKS.md: each of the 3 anchors occurs exactly once in the current Program.cs. `project`, `InDuty`, `wantAllies`, `Now()` and `runs.GetQuestSnapshot(Op(..)).Completed` (List<int>) exist and fit the signature `Func<IReadOnlyCollection<int>>`.
- No network or process code. The replay script says it uses no socket and is offline. The checker is read-only.
- Paths: the TC install path `D:/Download/FINAL FANTASY XIV TC/...` is the checker default, and `E27_TC_EXD` overrides it. Existing repo tools use the same path. None of the patch files has a user-profile path.
- Spot-check against the TC sheets (read again via tools/job_audit/local_excel.py in this review): all of the following match.
  Item 4868 基沙爾野菜 (ItemAction 309, cast 1, description text verbatim); ItemAction 309 Column0/1 = 851/1; Quest 66698 可靠的搭檔;
  BuddyAction 2-7 離開/跟隨/自由戰術/防護戰術/進攻戰術/治療戰術 with ids 901/902/906/903/904/905, icons and order; BuddyRank 21 values;
  BuddySkill rows 1-10 columns; Action 817-828 陸行鳥強擊…陸行鳥再生, 71 羅剎衝, 77 敏銳, 83 龍劍, 76 虛槍, 82 掃堂腿, 88 櫻花怒放.
- Codex: buddy.patch was judged and not merged. No Codex value is copied. The lane is the one companion rule set, and open-chocobo stays as the data dump (the cross-check is optional). Other lanes have no duplicate rule set.
- No multi-human feature. D2 (refuse while recruited allies are present) fits the single-player NPC-party route and is labeled as an owner decision.
- The checker and tests assert something real: the field-by-field sheet comparison, the 473 to item-use to ACS 700 byte layout, the guard that the switch-off path changes when item-actions.json gains 4868, and SelfCheck on the duration math and commands.
- STATUS.md is honest: engineering checks only, nothing seen in the client, and MEASURED/INFERRED/OPEN are kept separate.

## Fixes before integration
1. STATUS.md "What I ran" names the absolute scratch path `C:/Users/<user>/AppData/...` (user-profile path, private). Replace it with "session scratchpad (outside the repo)".
2. HOOKS.md H3: `runs.GetQuestSnapshot` goes through `store.Mutate` and can throw `RuleException`. Program.cs line ~2289 wraps the same call in try/catch. Wrap the lambda the same way (on an exception, treat the quest as not completed / an empty list) so the item-use case cannot throw. This happens only with the switch on and item 4868. Optionally note that each use records a persistent "quest-snapshot" operation.

## Notes (no action needed)
- BuddySkill rows with Column4=false point at the Action 71-88 rows (lancer/pugilist-era names). The lane labels the column meaning OPEN and no rule uses skills. Keep it that way until it is verified.
- Add `OF_E27_CHOCOBO_COMPANION` to the unset list in work/e14/run-suites.sh at integration time, as HOOKS.md says.
