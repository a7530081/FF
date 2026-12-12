# c5-sys-leves (理符 system rules; patch lane, main tree untouched)

Codex row: work/codex/systems/task25-coverage.md:22 (`4|理符`), files work/codex/systems/solo-round1/leves/{README.md, leves.patch, leves.py,
checks.py, sample.json} and solo-round1/catalog.py. Treated as clue data; every value re-read from the installed TC sheets.

## Delivered
- `c5-sys-leves-0001.patch`: 7 NEW files. `git apply --check` from the repo root: OK against HEAD f353b0fe (FINAL re-checked at f61df076).
  - `data/original-client/e27-sys-leves/build_leve_journal.py` builds `leve-journal.json` from the TC EXD. It holds the 191 battle leves (journal fields, levemete, handler), 37 GuildleveAssignment gates, cap and sequence values, ClassJobCategory 34 and 17 client text rows.
  - `check_leve_journal.py` performs 2,822 comparisons against the sheets and checks that the register is inert.
  - `register.json` (`enabled:false`, `capabilities:[]`, switch `OF_E27_LEVES`).
  - `src/Reimagined.OriginalFront/E27/LeveJournal.cs`: the host rules plus `SelfCheck` offline replay.
  - `work/original-client-run/e27_leves_talk.py` (front note; `talk_note` never raises, so a bad data file cannot keep the player locked) + `work/original-client-run/e27_leves_replay.py` (replay of 766).
- `HOOKS.md`: 2 one-line front hooks and no host hook. `harness/`: make_patch.py, apply_hooks.py, C# harness (scratch only). `stage/`: the files unpacked.
- Switches: `OF_E27_LEVES` is off by default and only the literal "1" enables it. When on, the only effect is one extra log note on a levemete talk; the 721/177 packets stay identical (replayed). LeveJournal is called by nothing.

## One rule set (choice)
- Rules: this lane's C# `LeveJournal` replaces Codex `leves.py`. Do not integrate Codex `leves.patch`: it targets `proposals/systems/leves.py`, outside the lanes, and Python is not the rules side.
- Data: `work/e27/lanes/open-levequest` remains the single source for unlock quests, levemete placement and the Lv1-15 objective tables (REVIEW: integrate). This lane does not rebuild those; it ships only the journal fields. Its levemete/handler pairs agree with open-levequest's levemete-table.json for all 19 shared levemetes (name and handler diffed). The 20th, 艾洛因 1011208 (Ishgard, 393248), is outside that ARR table. MEASURED here from ENpcBase.ENpcData.
- `work/lane-leves/rules.md` (untracked leves.json not used) was the clue source for the text rows; every row was re-read.

## Decisions
| # | Item | Decision | Reason / evidence |
|---|---|---|---|
| 1 | Codex LeveJournal accept/cancel/report shape | 要改 | Replaced by LeveJournal.cs with the fixes 2-11 below. |
| 2 | Codex leves.patch target path | 先留 (do not integrate) | `proposals/systems/` is not a lane folder; it would create a second rule set. |
| 3 | Codex sample values rows 21/22/23 | 接 (values only) | MEASURED Leve rows 21-23 match (checker). Caveats: they are craft leves (DataId 917649+); catalog.py selects rows with GilReward > 0, which hides every 0/0 battle row; `totalRows` 1807 = 1808 rows minus row 0 (1757 named). |
| 4 | Codex report() returns ExpReward/GilReward | 要改 | MEASURED: ExpReward = 0 on all 191 battle rows and GilReward = 0 on 161. Claim returns Gil from the sheet, `Exp = null, ExpOpen = true`. The EXP formula is OPEN. |
| 5 | Codex cancel closes the instance forever | 要改 | No local evidence. Abandon removes the leve from the journal, refunds nothing (INFERRED, owner decision) and never blocks a later accept. |
| 6 | Accepted cap 16 | 接 (new) | MEASURED HowToPage 501 「最多可以接受16個」; refusal text Addon 588. |
| 7 | A running leve cannot be abandoned | 接 (new) | MEASURED LogMessage 1375 「執行中的理符任務無法放棄。」. |
| 8 | Fail → retry state → paid retry | 接 | MEASURED LeveSystemDefine 0-3 (GL_SEQ_ACCEPTED 1, RETRY 3, FINISH 255), Addon 478, LogMessage 1372. Retry cost = AllowanceCost is INFERRED (the Addon 478 count is a parameter). |
| 9 | Allowance stock and regeneration | 先留 | HowToPage 501 states +3 per 12 h (MEASURED text). Cap 100 is INFERRED from blank-named LeveSystemDefine 37 (the script text was not found by grep). Stock is a required constructor input; no regeneration code. Owner decision. |
| 10 | Eligibility (Codex: caller-supplied bool) | 要改 | Derived instead: ClassJobCategory 34 (MEASURED: all DoW/DoM incl. THM/BLM, no DoH) and the gate quests GuildleveAssignment.Quest[0..1] of the levemete handler (MEASURED). All-of join is INFERRED; in all 37 rows Quest[1] equals Quest[0] or is the 65536 placeholder, so the join choice changes nothing today. |
| 11 | Level below ClassJobLevel | 要改 (conservative) | Refused. INFERRED: Addon 584/606 only warn about "非推薦等級" EXP loss; whether a lower level may accept is OPEN. Owner decision. |
| 12 | Levemete talk note (front) | 接 (default-off) | Uses only 766 (doc §3) and the handler range (doc §4). The EventFlow replay shows identical packets on/off. GuildleveAssignment stays in SCENE_UNSAFE_KINDS. |
| 13 | Levemete scenes, GuildLeve window, accept/abandon/retry triggers | 先留 OPEN | Not in our packet docs: the window fill (LeveWork, allowances, completed bits), the menu returns and the Journal trigger opcodes. |
| 14 | Leve run (director 0x8001, spawn, kill credit, 20 min timer, return) | 先留 OPEN | Director 0x8001 is undocumented. The client has no BattleNPC layout (gap-ledger N06), so spawn positions are a project choice. |
| 15 | Difficulty (MaxDifficulty 4) | 先留 OPEN | The enemy-level offset per difficulty and the reward bonus are unknown. |
| 16 | Craft / gathering / grand-company leves | 先留 | These need the DoH/DoL and GC systems. The journal data is battle-only. |
| 17 | Unlock quests, levemete placement, objectives | 接 the open-levequest version | Not duplicated (see "One rule set"). |

Counts: 接 6 (3, 6, 7, 8, 12, 17); 要改 5 (1, 4, 5, 10, 11); 先留 6 (2, 9, 13, 14, 15, 16).

## Evidence labels
- MEASURED (installed TC sheets, re-read by the checker):
  - Leve rows: all 191 battle rows (DataId 65536..131071) are ClassJobCategory 34, TimeLimit 20, CanCancel true and ExpReward 0; AllowanceCost is 1 on 176 and 10 on 15.
  - GuildleveAssignment 393216..393252: Type and Quest[0..1].
  - ENpcBase.ENpcData → handler; ENpcResident names, verbatim: 20 battle levemetes.
  - Level.Object = levemete.
  - Texts: HowToPage 501; Addon 469/473/468/478/582/584/587/588/606/607; LogMessage 1372/1373/1374/1375/1431/1432.
  - Docs: docs/original-client-event-packets.md §3 (766 layout) and §4 (0x06 range). event_flow.py:77 (unsafe kinds) and on_talk (`route is None` branch).
- INFERRED: the result-code to client-text mapping in LeveJournal (cap→Addon 588, no-allowance→LogMessage 1432, running→1375, abandon→1373/1374, retry→1372, abort→1431); retry cost = AllowanceCost; one leve running at a time; no abandon refund; all-of gate join; refusal below ClassJobLevel; allowance cap 100 and regeneration rows (blank names).
- OPEN: the meaning of GuildleveAssignment Quest[1] = 65536 (row 0 placeholder?) on 393227, 393234, 393235 and the 軍隊 rows 393239-393247 (treated as no second gate); EXP for ExpReward 0 and the difficulty bonus; reward items and their choice; the window/allowance packet; Journal trigger opcodes; director 0x8001 chain; spawn layout; whether completed leves are offered again; allowance start stock.

## Ran (scratch tree = HEAD f353b0fe (FINAL re-checked at f61df076) subset via git archive + patch; outside the repo)
- `git apply --check` on the repo: OK. `git apply` in scratch: OK.
- check_leve_journal.py: 2,822 ok, 0 failed (reads the installed sheets).
- e27_leves_replay.py: before hooks, 14 passed and 1 skipped (replay). After apply_hooks.py: 22 passed, 0 failed on the HEAD front files, and 22 passed on a copy with the 2026-12-12 working-tree front files (anchors unique in both).
- test_event_flow.py with hooks: 65 passed, 2 failed. HEAD without hooks gives the same 2 failures (FileNotFoundError: files absent from the scratch subset), so there is no regression.
- .NET (work/engine_route/dotnet, private --artifacts-path): HEAD + patch Reimagined.OriginalFront builds with 0 warnings and 0 errors. The harness LeveJournal.SelfCheck reports OK (rows 191, cap 16, switch default off).
- Not run: work/e14/run-suites.sh, the game, any server or listener, any live client. No client behaviour is claimed.

## Shortest live measurements (owner sessions)
1. Levemete talk, with the switch on (confirms the inert path): talk to 蒂爾尼 (148). Expect the note in the front log and the player to be released after 177.
2. Window fill (blocks everything else):
   - Static first: find the TC handler that writes QuestManager +0xE28 (LeveWork[16]) and +0xFA8 (allowances) (REFERENCE offsets from lane-leves).
   - Then one hand-made packet before talking to 蒂爾尼, and play scene 0 of 0x60001. Record the EventReturn params of the menu (領取報酬/傭兵任務).
3. Journal triggers: owner clicks accept, abandon, retry and difficulty with the packet recorder on. Record the client opcodes and layouts.
4. Director 0x8001: AC 100 InitDirector `(0x8001<<16)|leve` + DirectorVars 834 on a field; see whether the todo and timer show. Record the CT 801 reply.

## Owner decisions (conservative default taken)
- Allowance start stock and regeneration (rules.md §3 proposal: wall-clock +3/12 h, cap 100). Default: none applied; the caller must pass a stock.
- Accepting below ClassJobLevel. Default: refused.
- Abandon refund. Default: none.
- EXP for battle leves (ExpReward 0). Default: no EXP granted (`ExpOpen`). Any formula would be an adaptation.
- Leve monster positions (newly created or legacy_layout_candidate). Default: none; content stays closed.
- Whether completed leves are offered again. Default: completion is recorded and does not block.
