# c5-sys-fates (危命任務) - status

Patch lane. Nothing in the main tree was changed. HEAD at run: f353b0fe.
Deliverable: `c5-sys-fates-0001.patch` (5 NEW files), `HOOKS.md` (no hook to add yet), `build_catalog.py` (lane tool that regenerates the data file).

## Version choice (one rule set)
- No other lane on this topic exists (checked work/e27/lanes: no fate-*, open-*, sys-*, wire-*, x-*, job-*, duty* folder covers FATE).
- Codex proposal: work/codex/systems/task25-coverage.md:19, solo-round1/fates/{README.md, fates.py, fates.patch, checks.py, sample.json}.
- Chosen: **this lane's version** (`E27/FateSession.cs`). Codex's `fates.py` is not integrated; its one usable idea (per-occurrence progress,
  per-actor contribution, one settlement per actor, events counted once) is carried over in C# on the host side, where rules live.

## Decisions
| Item | Decision | Reason |
|---|---|---|
| Codex `fates.py` / `fates.patch` as-is | 先留 | Python rules under `proposals/systems/` (rules belong in .NET host); `goal` supplied by caller with no local source; models only item turn-in. |
| Codex sample.json (FATE 1538-1540 無名眾人廣場) | 要改 (not used) | Wrong scope for 2.0 priority: Rule col7=7, level 1-255, crafter/gatherer-only text. Its `TurnInEventItem` 2002962 is EXH col 40 (unlabelled); the community label `TurnInEventItem` sits on col 39 = 2002956 重建用的物資 (MEASURED fate_tc.jsonl.gz row 1538 values[39..40]; EventItem 2002962 = 加工過的建築物資). Codex says 2050 rows; local sheet has 2051. |
| FATE catalogue (data) | 接 | `fates-2x.json`: 151 FATE rows observed in the 17 spawn territories; names verbatim from the TC sheet, all 151 names found byte-exact in the raw `Fate_0_tc.exd`; 276 observed monster pairs, names re-read from BNpcName; 1 pair with empty TC name (FATE 287, BNpcName 952) marked excluded. All `open:false`. |
| Host session rules `E27/FateSession.cs` | 接 (default-off, unreferenced) | Start/Running/Succeeded/Failed, events counted once, cap at goal, timeout fail, settle once per contributing actor, companion flag. Refuses missing goal/duration instead of defaulting. No reward amounts. |
| Front `e27_fates_wire.py` | 接 (inert) | `on()` = OF_E27_FATES at call time; `steps_for()` returns [] always; only documented field used is ObjectSpawn 786 +0x24 fate u16. |
| Any wiring hook / content opening | 先留 | No FATE start/progress/end packet in our docs; centre/radius, goal, duration, rewards, placement all OPEN. |

## Switches
- `OF_E27_FATES` (new, this lane): default off; host `FateSession.On`, front `e27_fates_wire.on()`.
- `register.json`: `enabled:false`, `openFates: []`. Even with the switch on, every row is closed.

## Evidence
- MEASURED: Fate sheet 2051 rows, values by EXH index (audit export `work/world-evidence-pack/v2/FFXIV_TW_7_3_Official_Client_Audit/client_tables/sheets/fate_tc.jsonl.gz`; header via sheet_headers.jsonl, 111 columns). Columns used: 0 Name, 7 Rule, 8 FateRuleEx, 9 Location, 10/11 ClassJobLevel/Max, 16/17 icons, 19 Music, 21-23 ScreenImage, 39/40 event items. Labels are community CSV labels (validated_csv_labels.json flags their meanings as not officially verified).
- MEASURED: catalogue Rule col7 counts among the 151: 1:125, 2:7, 3:5, 4:14 (meaning of values INFERRED only).
- MEASURED: `Fate.Location` (e.g. 356 -> 4103750, 196 -> 4304993, 1538 -> 8184722) is not a Level row (absent from level.jsonl.gz, 59,074 rows); not found by grep in data/ or docs/. INFERRED: an LGB layout instance id (FateRange marker, docs/gap-ledger.md:66).
- MEASURED: docs/original-client-event-packets.md:110-129 ObjectSpawn 786 +0x24 fate u16; no other FATE packet in docs/original-client-*-packets.md or data/original-client/opcodes-tc-7.3.json (grep "fate").
- OBSERVATION (community Mappy, no version): fate id <-> territory <-> monster pairs from `data/original-client/spawns/*.json separate.observedFateRows`. Placement of those monsters inside a FATE: OPEN. Sapphire `legacyFate` layer names (FATE_004 ...) are NOT mapped to Fate ids.
- REFERENCE only: FFXIVClientStructs FateContext.cs in the evidence pack (client memory, not wire).

## What I ran
- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/c5-sys-fates/build_catalog.py` -> entries 151, monster pairs 276, excludedEmptyName 1, problems 0.
- `git apply --check work/e27/lanes/c5-sys-fates/c5-sys-fates-0001.patch` from repo root -> OK.
- Scratch (outside repo; `git init` + `git apply` of the patch + copies of event_packets.py and fate_tc.jsonl.gz): `e27_fates_replay_test.py` -> 4 tests OK.
- Scratch C# console including only FateSession.cs (net8.0, Nullable, TreatWarningsAsErrors), built with work/engine_route/dotnet, private artifacts path -> 0 errors; `FateSession.SelfCheck()` -> PASS (0 failures). NOT built inside Reimagined.OriginalFront; main-tree build and suites not run. Nothing live.

## OPEN and the shortest live measurement
- M1 (wire): with the official-style capture unavailable, the client side must be read: find the handler(s) that fill the client FateManager/FateContext (REFERENCE FateContext.cs) and the opcode(s) that reach them; record opcode, size, field offsets for start/progress/end. Until then nothing is sent.
- M2 (goal/duration): no local column is identified as duration or goal; check whether any of cols 24-110 match known durations of a handful of ARR FATEs (research_sources: official guide / 灰機 Wiki detail page) before using one.
- M3 (placement): resolve `Location` instance ids through the already-built LGB/planevent index (no rescan) to centre/radius; bind monsters per instance with a BNpcName row (AGENTS rule) instead of the Mappy territory link.
- M4: whether the BNpc spawn packet has a fate id field (not in our docs) and whether ObjectSpawn +0x24 shows anything.

## Owner decisions (conservative default taken)
- Do recruited companions join FATEs and count toward contribution? Default: credited, flagged `Companion`, share undecided.
- Solo scaling and level sync to ClassJobLevel{Max}: default none (not implemented).
- Rewards (EXP table in research sources, gil, seals): default none.
- Scope: Eureka/Bozja, seasonal (Advent/MoonFaire), 無名眾人廣場 crafter FATEs: default out of scope; catalogue covers only observed ARR spawn territories.
