# c5-sys-retainers STATUS (雇員與探險)

## Deliverable

- **Patch:** `c5-sys-retainers-0001.patch`. It adds 5 new files and touches no existing file. Line endings are LF. `git apply --check` from the repo root, HEAD c8be4ac6 (rechecked at handback): OK.
  - `data/original-client/e27-sys-retainers/ventures.json`: the venture catalogue, 188 KB. It holds all 1104 RetainerTask rows, plus RetainerTaskNormal, RetainerTaskParameter and RetainerTaskRandom, the TC names of the reward items and categories, `openTasks` (176: 168 in category 34, combat classes, and 8 in category 19, 漁師; none for 採掘師 or 園藝師) and `closedTasks` (928, each with a reason), and source sha256 values.
  - `data/original-client/e27-sys-retainers/register.json`: inert. Nothing reads it.
  - `work/original-client-run/e27_retainers_build.py`: rebuilds the catalogue from the TC named_tables EXD. It also cross-checks every cell against `D:/Download/nj4h96/tables` and stops on any layout drift.
  - `work/original-client-run/e27_retainers_rules.py`: the venture rules.
  - `work/original-client-run/e27_retainers_test.py`: 986 checks. They cover the rebuild compared with the committed file (the builder enforces link integrity over all rows and stops on a dangling link), verbatim names, the Codex values re-measured, a module purity check (no socket/struct import, no container id ≥ 10000), and a rule-level replay.
- **HOOKS.md:** no hook now. The only line to add is `OF_E27_RETAINERS` in the suite runner's unset list. It also records the future one-line front hook and the host port, decided once.
- **Switch:** `OF_E27_RETAINERS` = "1" enables it; default off. `Ventures()` and `inferred_tier()` raise PermissionError when it is off, and nothing imports the module.

## One version chosen

- **open-retainer** (wave 2: integrate) owns the unlock quests 66968/66969/66970, the desks (CustomTalk 720905), the items (7064 傳喚鈴, 21072 探險幣 …), the script-call list and the 15-gap list. It has no rules, so this lane does not repeat any of it; `register.json` lists it under `dependsOn`.
- **This lane** owns the venture rules and the full venture catalogue. It revises open-retainer's "column meaning OPEN" for RetainerTask*: the values are MEASURED, and the names are now INFERRED (see Evidence).
- **Codex** `solo-round2/retainers/rules.patch` is a second candidate for the same rules. It is replaced by this lane's corrected module (要改), not kept alongside.
- **Codex** `housing/round25-staff` layers on Codex `retainers.Retainer`. No E27 lane adopted it. A Grep over every `work/e27/lanes/*/*.patch` for `retainers.py`, `from retainers import`, `class Retainer`, `e27_retainers_` and `e27-sys-retainers` hits only this lane's patch. The STATUS files of sys-housing and wire-housing have no retainer item. c5-sys-market holds Codex's market `Listings` as 先留 and builds no retainer. Its yard-staff code needs Codex's class shape (`Retainer(owner, enabled)`), which this module does not provide. Housing yard retainers stay 先留 for the housing lane.

## Decisions

| Item | Decision | Reason |
|---|---|---|
| Codex values (task 1 = cat 34 / lv 1 / cost 1 / 60 min / Task 1; Normal 1 = item 5291 ×5/7/10/12/15) | 接 | Re-measured from the EXD and the second export; they match. 5291 = 柔軟的粗皮, 34 = 戰鬥精英 魔法導師. |
| Codex owner-only, one active venture, duplicate-claim refusal, random refused | 接 | Kept. The duplicate check is now a serial number, so a replayed collect after success is refused. |
| Codex class eligibility from a host-supplied set | 要改 | Now uses the ClassJobCategory row booleans (local sheet). |
| Codex host-chosen duration ≤ MaxTimemin | 要改 | Duration = MaxTimemin. No unmeasured shortening. |
| Codex capacity `room < amount` (an item count) | 要改 | Replaced by a host predicate `fits(item, qty)`. No slot or stack number is invented. |
| Codex `transfer` (retainer stock deposit/withdraw) | 先留 | Retainer containers 10000..10006 exist in the client table (MEASURED, docs/original-client-inventory-packets.md:132), but the transfer flow (596 on those containers, the 0x170.. packets) is undocumented. Getting a container id wrong in a 596 is a crash path (same doc, line 136: unknown containers are not null-checked), so nothing is sent before the ids are measured. |
| Rows with nonzero Unknown0 / ConditionParam0 / ConditionParam1 / Unknown1 | 先留 (closed) | 801 non-random rows have these set (e.g. task 83: ConditionParam0 = 72). Their meaning is unknown. Only the 176 rows with these columns at zero are open. |
| Random ventures (125 rows, RetainerTaskRandom 30001..30125, e.g. 探索委託：平地1級) | 先留 | Their reward tables and exploration result are not in local data I could resolve. |
| Reward tier | 接 as a required host input | `inferred_tier()` (RetainerTaskParameter: four thresholds per family) is shipped only as a labelled INFERRED helper and is not called by `collect`. |
| Experience | 接 (reported only) | `collect` returns the row's Experience. The retainer level curve and level-up (ItemRetainerLevelUp) are OPEN and not applied. |
| Cancel venture | 先留 | The bell script calls UpdateRetainerTaskCancel (open-retainer script-calls), but no cancel or refund rule is known. |
| Hiring, roster, retainer class change, market selling | 先留 | The packets are undocumented. Market selling also touches other players' economy, which the single-player rule excludes; an adaptation needs the owner. |
| Host C# (`src/Reimagined.OriginalFront/E27/`) | 先留 | Default globbing plus TreatWarningsAsErrors would compile any file there into the live host. There is no roster store and no reachable entry point. It is ported once the packets are measured (HOOKS.md), with the Python module removed then. |
| Front wire (`e27_retainers_wire.py`) | 先留 | No documented packet to translate. |

## Evidence

- **MEASURED**
  - RetainerTask EXH column (type, offset) pairs, all 14, are asserted in the builder. Cell values come from `named_tables/exd/RetainerTask_0.exd` and the related pages; sha256 values are in `ventures.json` under `sources`.
  - The cell-by-cell comparison with `D:/Download/nj4h96/tables/RetainerTask*.json` is equal.
  - Item rows 5291 柔軟的粗皮, 5318 結實的筋腱, 21072 探險幣; ClassJobCategory 17 採掘師, 18 園藝師, 19 漁師, 34 戰鬥精英 魔法導師.
  - Link integrity: 979 non-random → Normal and 125 random → Random all resolve; all 1104 → Parameter resolve.
  - VentureCost values are {0, 1, 2}; MaxTimemin values are {0, 60, 1080}.
- **INFERRED**
  - All column names. They come from the community EXDSchema via the R10 clue package, which says `schema_semantics_are_community_inferences: true`.
  - VentureCost is paid in 探險幣 21072.
  - The tier mapping: 34 → ItemLevelDoW, 17/18 → PerceptionDoL, 19 → FSH.
  - MaxTimemin is the actual wait.
- **OPEN**
  1. The client side of desk CustomTalk 720905: what the client sends when the desk menu is used. event_flow.py:77 treats CustomTalk as scene-unsafe.
  2. The retainer-maker request and reply, and the 693 RetainerInformation payload. Only names and opcodes are known: 16 UpdateRetainerSlotsReply, 23 DistRetainerInfo, 693 RetainerInformation. Our lobby sends 23 as 536 zero bytes (lobby_b.py:188-189).
  3. The retainer container flow (596 on 10000..10006). The CT 0x170..0x194 family is unnamed (docs/original-client-inventory-packets.md:246).
  4. The venture accept and result packets, and where the reward tier comes from.
  5. The meaning of Unknown0, ConditionParam0, ConditionParam1 and Unknown1 (e.g. what ConditionParam0 = 72 gates), the retainer level curve, and random venture rewards.
  6. The hiring gate. This is owned by open-retainer (its OPEN 1) and is not re-decided here.

## What I ran

- Probes and the builder run against the read-only EXD and the nj4h96 tables in scratch `C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/c5ret`, using the project venv with `-I -B -X utf8`.
- The patch was generated from a scratch git index. `git apply` into a clean scratch tree that contains only `tools/store/exdio.py`, then `e27_retainers_test.py`: `986 checks, 0 failed`.
- `git apply --check` in the repo: OK.
- I did not run .NET (no C# shipped), the suite runner, any server or the game. No client behaviour is claimed.
- One read-only recursive grep (started by me) timed out in the background; nothing relies on it.

## Shortest live measurement (a ladder; each rung says what our server must already answer)

"Live" means the owner's client against our own loopback front. That front serves zero retainers and answers none of these packets, so the steps cannot be one session.

- **Rung 1: needs nothing new (settles OPEN 1).** In a city, talk to a desk NPC (1003275 弗里德維布, 1000233 帕內爾 or 1001963 恰恰比). Read the OF log: which event packets arrive for CustomTalk 720905, and how the front answers them. If the menu opens, choose the hire entry and log the client's first request (opcode and size).
- **Rung 2: static, no session (settles OPEN 2 and 3).** The server-to-client layouts (693, the retainer-maker reply, the retainer-container packets) come from reading the client's handlers statically, as the inventory doc did. The other way is the replay-guess method in docs/original-client-features.md:309 (U1): send one guess at a time in a no-input run and watch whether repeated requests stop.
- **Rung 3: only after a retainer exists in the client (settles OPEN 4 and 5).** Ring a 傳喚鈴, send venture task 1 with a Lv1 combat class, and log the accept and result packets. Then, with a Lv10 採掘師, try task 83 to see what ConditionParam0 = 72 gates. None of this is reachable before rungs 1 and 2 are served.

## Owner decisions (conservative defaults taken)

- **Market selling by retainers:** default is none (it is a multi-human economy feature).
- **Random ventures:** default is closed.
- **Whether retainers are in scope before the 2.0 MSQ/class-quest coverage:** default is inert, not wired.
- **Housing yard retainers (Codex round25-staff):** default is not adopted.
