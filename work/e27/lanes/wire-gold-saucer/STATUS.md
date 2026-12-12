# wire-gold-saucer STATUS (2026-12-12, HEAD 63e94e35)

Patch lane. Delivers `wire-gold-saucer.patch` (4 NEW files, nothing existing edited), `HOOKS.md` (3 host + 3 front one-line hooks, and an
optional suite line), `register.json`. Not queued for integration. Engineering checks only: nothing here was sent to or seen in the client.

New files in the patch:
- `src/Reimagined.OriginalFront/E27/GoldSaucerHost.cs`: `GoldSaucerHost` (`saucer-op` -> `saucer-result`; ops `triad-talk`, `mgp-sync`;
  memory-only MGP ledger `TryApply` with one-time operation ids, for rules callers only) and `GoldSaucerChecks.Run` (self-test block).
- `work/original-client-run/e27_gold_saucer_front.py`: `on_client` (C2S Talk 766 with a TripleTriad handler -> one rules message + one log
  line; never answers the client), `on_host` (log only), `mgp_sync_message`.
- `work/original-client-run/e27_gold_saucer_replay.json`: the shared offline replay fixture (client payloads, host messages, host replies).
- `work/original-client-run/e27_gold_saucer_test.py`: front replay test plus sheet/data re-checks.

## Result table

| Item | Result | Label |
|---|---|---|
| Talk 766 layout {u64 target, u32 handler, u32 0} used as input | docs/original-client-event-packets.md section 3 (send site 0xb718ec) | MEASURED (doc) |
| TripleTriad handler type 0x23 | TC sheet page `TripleTriad_2293760.exd`: first row 0x230000 | MEASURED (sheet) |
| TripleTriad row range 0x230000..0x23008D, 142 rows, one page | `Exh('TripleTriad')` rows=142, pages=[(2293760,142)] | MEASURED (sheet) |
| 35 TripleTriad NPC handler links, all rows of that sheet | data/original-client/npcs/*.json (kind TripleTriad, evidence client-sheet), e.g. 130.json 莫莫蒂 1001353 -> 0x230009 | MEASURED (data) |
| MGP item | Item row 29 = 金碟幣 (sheet), docs/original-client-store.md:13 | MEASURED |
| Place name | TerritoryType 144 (w1eb) -> PlaceName 1484 = 金碟遊樂園 (the lane title's 金碟遊樂場 is not the TC name) | MEASURED (sheet) |
| Client answer of a triad talk with the switch on | unchanged: the existing EventStart 721 + EventFinish 177 pair (event_flow.unhandled_start_step / EventFlow.on_talk "started and finished without a scene") | MEASURED offline (test), client behaviour not observed |
| event_packets.handler_kind(0x23xxxx) | returns 'type0x23', not 'TripleTriad', so the 'TripleTriad' entry of event_flow.SCENE_UNSAFE_KINDS (line 77) never matches; the talk still ends at the unrouted start+finish branch | MEASURED (code read) |
| Host refusals | not-a-triad-handler, not-a-triad-row, row-mismatch, unknown-npc, triad-window-open (recorded), unknown-op, bad-message, saucer-disabled | engineering rule (implementation_choice) |
| Triple Triad window wire (open, deck, place card, result) | no opcode/layout in docs/original-client-*-packets.md | OPEN |
| MGP display: slot of item 29 in the currency container, 835 vs 298, log row | docs give gil only (2000/slot 0, REFERENCE); nothing for MGP | OPEN |
| MGP persistence, payouts, rewards | none in Career/SaveStore; no verified payout table | OPEN |
| Triad NPC decks, rules per NPC, first-player draw | TripleTriad sheet has 30 columns, not decoded here | OPEN |
| Gold Saucer territory NPCs | no data/original-client/npcs/144.json | OPEN (data gap) |
| Cactpot, GATEs, racing, arcade, fashion, mahjong | no wire documented | OPEN, closed |

Counts: 7 resolved (MEASURED rows above), 7 open.

## Switches

- `OF_SAUCER=1` (host and front environment; unset = off). Same name as work/e27/lanes/sys-gold-saucer (its Python
  `tools/gold_saucer/host.py` has no caller; this lane's C# host is the wire endpoint, the Triple Triad rules there are not ported: OPEN
  until the window wire is known).
- Inert until registered: nothing constructs `GoldSaucerHost` or imports `e27_gold_saucer_front` before the HOOKS.md lines are added.
  With the hooks and the switch off: no host instance, no `saucer-op` case, the front never sends it, so the wire output is unchanged.
- With the switch on the client still receives exactly what it receives today; only a log line and a rules message are added. No MGP
  is ever credited from the wire.

## What I ran (all in a scratch directory outside the repo)

1. `git apply --check work/e27/lanes/wire-gold-saucer/wire-gold-saucer.patch` from the repo root: OK (writes nothing; `src/Reimagined.OriginalFront/E27` still absent).
2. `git apply` of the patch into an empty scratch dir; `diff -r --strip-trailing-cr` against my source tree: identical (autocrlf=true gives CRLF).
3. Front test from the applied copy with `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8` (sys.path = applied
   work/original-client-run, then the repo's work/original-client-run for event_flow / event_packets; `--root D:/Download/remake`):
   `PASS e27_gold_saucer 28/28`.
4. Scratch copy of `src/` (no bin/obj) + the new file: `dotnet build Reimagined.OriginalFront.csproj --artifacts-path <scratch>` with
   DOTNET_CLI_HOME / NUGET_PACKAGES / MSBuildEnableWorkloadResolver=false: 0 warnings, 0 errors (TreatWarningsAsErrors).
5. Scratch console runner compiling only `GoldSaucerHost.cs`, calling `GoldSaucerChecks.Run(<applied copy>)`: `SAUCER 12/12`.
   Negative control: fixture copy with `"challenges": 2` -> 2 FAIL (the comparison is real).
Not run: the OriginalFront SELFTEST (hook H3 not in place), run-suites.sh, any server, the game.

## Shortest live measurements for the open items

1. Triad window: owner session, `OF_SAUCER=1`, OF_SCENE_PROBE=1, talk to 莫莫蒂 (流沙屋總管, territory 130) and pick the Triple Triad
   option: record every C2S opcode after 766 (the expected 721/177 pair is answered; does the client open a window, send EventReturn /
   yield, or nothing?). Settles whether a triad handler needs scenes before any match can be served.
2. MGP display: owner session, send one 835 {container 2000, slot s, item 29, qty 1} for s = 1.. until the currency window shows
   金碟幣 (or read the TC currency container table statically, the same way inventory doc table 1.3 was produced).
3. Window opcodes for Cactpot / GATEs / racing: only after 1; no local reference exists.
