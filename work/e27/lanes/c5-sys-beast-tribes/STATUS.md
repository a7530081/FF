# c5-sys-beast-tribes (友好部族): patch lane, main tree untouched

## Delivered
| Path | What |
|---|---|
| c5-sys-beast-tribes-0001.patch | 8 NEW files; `git apply --check` from the repo root at HEAD 7174330a: OK (writes nothing). |
| HOOKS.md | 5 host one-liners (Program.cs) + 2 front hooks (bridge_front.py), anchors checked unique at HEAD. |
| stage/ | the patch's files unpacked (source of the patch; `stage/` doubles as a project root for the tests). |
| harness/ | lane tools, not in the patch: gen_fixture.py (writes the replay fixture; expectations hand-written), make_patch.py, apply_hooks.py (scratch copy only), Harness.csproj.txt + Main.cs.txt (C# replay). |

Patch contents: `data/original-client/e27-sys-beast-tribes/{build_beast_tribes.py, beast-tribes.json, check_beast_tribes.py, register.json}`,
`src/Reimagined.OriginalFront/E27/BeastTribeHost.cs` (ledger + `BeastTribeChecks`), `work/original-client-run/{e27_beast_tribes_front.py,
e27_beast_tribes_replay.json, e27_beast_tribes_test.py}`.

Switches: `OF_TRIBE=1` (default unset = off; Attach returns null, every hook is `?.`/`btf.on()`). Optional `OF_TRIBE_PER_TRIBE_DAILY` (unset = no
per-tribe cap) and `OF_TRIBE_RESET_UTC_HOUR` (unset = 15). register.json: `enabled:false`, `capabilities:[]`. Inert even with the switch on:
no tribe quest is in `data/original-client/quests/playable.json` (checked), so the quest host refuses them before the ledger sees an accept.

## One version (Codex vs this lane)
Codex proposal: `work/codex/systems/solo-round2/tribe/` (README, rules.patch -> repo-root `tribe.py`, check.py), row 3 of
`work/codex/systems/task25-coverage.md`. Its sheet values re-checked here and correct (Quest 66758 收集占卜凶吉之物 tribe 1 rank 1 +10;
BeastTribe 1 CurrencyItem 21076 MaxRank 4; rank 1 RequiredReputation 150; HowToPage 1440/1450). Its rules are **要改** and are NOT applied:
cumulative points compared with a per-rank threshold (wrong from rank 2 on), no bar cap, no rank-up transition, quota passed in by the caller
(the MEASURED 12/day of HowToPage 1441 is not used), no unlock state, a Python module at repo root with no caller. This lane's
`BeastTribeHost.cs` is the single rule set. Other lanes: none has tribe rules (grep BeastTribe/友好部族/tribe over work/e27/lanes);
`open-dye` notes tribe dye shops gated by quests 66754/66789/66857/66911/67023 (shops stay closed here); `c5-sys-achievements` leaves
tribe achievements 先留. No conflict.

## Decisions
| # | Item | Decision | Reason / evidence |
|---|---|---|---|
| 1 | Codex tribe.py rules | 要改 | see above; replaced by BeastTribeHost.cs. |
| 2 | Tribe table (19 tribes, 9 ranks, 655 tribe quests, HowToPage 1440-1452/1780/1792) | 接 | MEASURED: BeastTribe, BeastReputationRank, Quest (cols BeastTribe/BeastReputationRank/ReputationReward/BeastReputationValue/DailyQuestPool/IsRepeatable), Item (currency names), HowToPage; names verbatim, builder + checker rebuild-equal. |
| 3 | 12 accepts per day, all tribes together | 接 | MEASURED HowToPage 1441 「每天能夠接受12個友好部族任務」. |
| 4 | Unfinished quest of an earlier day blocks new accepts | 接 (scope 要改 later if measured) | MEASURED HowToPage 1441 「前一天的任務沒有完成時無法接受新的任務」; literal reading = all tribes. Scope per tribe or global: OPEN. |
| 5 | Rank quests = non-repeatable with BeastReputationValue 65535; ladder from their ranks; completion -> next ladder rank or MaxRank | 接 (INFERRED meaning) | MEASURED pattern: one per (tribe, rank) for all 19 tribes; ladder end + 1 step = MaxRank in all 19 (e.g. 蜥蜴人族 0,1,2,3 -> 4; 骨頜族 0,3..7 -> 8); repeatables start at the first unlocked ladder rank. Accept needs a full bar (INFERRED from the 65535 marker). |
| 6 | Reputation bar per rank, capped at RequiredReputation, reset to 0 on rank-up | 接 as default, owner decision | RequiredReputation MEASURED (0,150,360,510,720,990,1320,1730,0); the per-rank/cap/reset reading is INFERRED (not in local data). |
| 7 | One credit per (accept day, quest); credit only for an accept the ledger recorded | 接 | engineering safety (retransmit/relog); no client behaviour claimed. |
| 8 | Per-tribe daily cap | 先留 (switch, unset) | not in local data. DailyQuestPool is 1..3 for the ARR tribes 1-4 but a single value 2 for tribes 5-19, so it cannot give a per-tribe count. OPEN. |
| 9 | Daily reset hour | 先留 (default 15 UTC, INFERRED) | HowToPage 1792 holds the time only as SeString macro `02 06 02 01 03` (0x06, REFERENCE name SetResetTime, encoded param 0x01); hour OPEN. Owner decision. |
| 10 | Abandon keeps the allowance spent | 先留 default | INFERRED; HowToPage 1792 says only 鳥人族 supply quests cannot be re-taken after abandon until reset. OPEN. |
| 11 | Which quests are offered each day (DailyQuestPool rotation) | 先留 | server-side choice, no local data. |
| 12 | Reputation display (角色 -> 評價, HowToPage 1442) | 先留 | no documented packet in docs/original-client-*-packets.md. Front logs only (`shown:false`). |
| 13 | Client daily-quest state (re-offer after reset) | 先留 | 419 QuestCompleteFlag can clear a completed bit (+2 = 0, MEASURED handler read), but whether that re-opens a daily on the client, or a separate daily packet is needed, is OPEN. Nothing is sent. |
| 14 | Tribe quests in the quest catalog | 先留 | none in playable.json; objectives (ENEMY slots, event items, trade, ScreenImage 202/203 in data/story/scenes/66758.json) need quest capabilities not served. Content stays closed. |
| 15 | Tribe shops (HowToPage 1451-1452), tribal currency rewards, BeastRankBonus | 先留 | shop gates / reward wiring not traced; BeastRankBonus has 17 columns vs 10 schema names (OPEN). |
| 16 | 鳥人族 (tribe 5) | 先留 | crafter-only (HowToPage 1780), needs DoH quests. |
| 17 | Persistence of the ledger | 先留, owner decision | memory-only; lost on host restart. |
| 18 | Repeatable re-accept in RunService.Quests | 先留 | the existing quest rules keep a completed set; whether a completed repeatable can be accepted again is outside this lane (integrator / quests owner). |

Counts: 接 6 (items 2-7, wired default-off) / 要改 1 (item 1, Codex rules) / 先留 11 (items 8-18).

## Owner decisions (conservative default taken)
Reset hour (15 UTC), per-tribe cap (none), bar cap and reset on rank-up (on), previous-day block scope (all tribes), abandon refund (none),
persistence (none), whether tribe content enters the catalog at all (closed).

## What I ran
1. `build_beast_tribes.py --root D:/Download/remake` (in stage): 19 tribes, 9 ranks, 655 quests.
2. `check_beast_tribes.py --root D:/Download/remake`: PASS 31/31 (fresh rebuild equal, sample rows, HowToPage text, 19 ladders, register off, none served).
3. `harness/gen_fixture.py` -> replay fixture (84 host steps, 3 front cases, 2 packet-419 payloads).
4. Scratch harness (BeastTribeHost.cs alone, work/engine_route/dotnet, private artifacts): `SELFTEST 87/87`. Mutation check: two altered
   expectations -> 2 FAIL as expected (scratch copy).
5. `e27_beast_tribes_test.py --root stage`: PASS 17/17.
6. `git apply --check` at the repo root: OK.
7. Scratch tree = `git archive HEAD` (src, tools/story, tools/job_audit, work/lane-leves/schemas, bridge_front.py, playable.json) + patch +
   `apply_hooks.py` (7 anchors found once): `dotnet build` Reimagined.OriginalFront succeeded (0 warnings, warnings as errors); py_compile of the
   hooked bridge_front.py OK; check 31/31 and front test 17/17 from the scratch tree.
Not run: OriginalFront --selftest, the game, any server/listener, run-suites.sh. No client behaviour is claimed.

## Evidence labels
MEASURED: TC sheets above (row/column values in beast-tribes.json, sha256 of each EXH recorded), HowToPage 1441/1442/1451/1780/1792 text,
docs/original-client-event-packets.md section 5 (419 layout). INFERRED: rank-quest meaning, bar cap/reset, rank >= quest rank gate, reset hour 15,
abandon no refund. OPEN: items 8-18.

## Shortest live measurements
- Reputation display / daily state: static first (no game): trace the PlayerSetup 483 copy routine 0x9ddf90 (`m_psmap.py`) for a PlayerState
  array indexed by BeastTribe row (19 × {u8 rank, u16 rep} expected shape is a guess); then one live login with a non-zero value at the found
  offset and open 角色 -> 評價: does 蜥蜴人族友好度 show it?
- Daily re-offer: complete one tribe daily, then send 419 `{quest-0x10000, 0, 0, 0, 0}` and talk to the issuer (菲布布・夏 1005550): is the quest
  offered again?
- Reset hour: read the SetResetTime macro handler in the client (macro 0x06) or a live HowToPage 1792 screen showing the printed hour.
