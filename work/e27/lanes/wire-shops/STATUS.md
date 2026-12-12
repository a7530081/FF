# wire-shops lane: shops (商店) system-pack wiring. Patch lane; the main tree is untouched. Not integrated.

Base: HEAD 6ab75b63 (working tree dirty with other lanes' files). Deliverables in this folder:
- `wire-shops.patch`: 4 NEW files, 608 lines, sha256 9d176282fa6f356f956987807b7002571227ffe27d23b69b80558ccea7ef9e16. `git apply --check` from the repo root: OK (MEASURED, 2026-12-12).
  - `src/Reimagined.OriginalFront/E27/E27ShopsWire.cs`: host entry point. `Attach(project, runs, Op, Say)` and `Guard(JsonObject m)`.
  - `src/Reimagined.OriginalFront/E27/E27ShopsChecks.cs`: 21 host checks, offline replay of the front messages through the wire and the unchanged QuestHost.
  - `work/original-client-run/e27_shops_wire.py`: front entry points `on_request` / `on_reply` (measurement probe), `classify`, `FRONT_HOOKS`, `apply_hooks`.
  - `work/original-client-run/e27_shops_replay_test.py`: 9 offline replay checks that feed encoded client packets into `EventFlow.on_client`.
- `HOOKS.md`: the 7 exact one-line hooks (4 in Program.cs, 3 in event_flow.py) and how to register the suites.

## Finding first
- MEASURED (code read): gil shops are already wired end to end in HEAD. The front's `event_flow.py` handles Talk, scene 0, scene 10 (flags 0x2001), `[1,i,q]` / `[2,c,s]` / `[3,i]` and the `shop-op` messages. The host's `QuestHost.cs` `shop-op` calls ShopBuy / ShopSell / ShopBuyback (RunService.Quests.cs:287/318/360). `bridge_front.py` builds the flow with `shops.json`.
- The Codex pack (work/codex/systems/shops) adds one rule: a buy-back must name a known shop. ShopBuy and ShopSell already refuse `unknown-shop`; ShopBuyback ignores the shop id (RunService.Quests.cs:360-366, MEASURED).
- INFERRED from our front's code (event_flow.py:1118 `_route_GilShop`, :1138 `shopId=s.handler`, :1321 `load_shops` drops empty shops), with replay check 9 as one sample (263244): through our front this rule cannot fire. A window opens only for a shop in `shops.json`, and a buy-back always carries that window's handler. This describes our front, not the client. The stale-shop case is therefore exercised only by a SYNTHETIC host message. Value is low: this is hardening, not a missing feature.
- SpecialShop (handler 0x1B, 1427 rows) stays closed: `SCENE_UNSAFE_KINDS` gives start+finish, unchanged. No local document describes its packets, and the TC column order is only INFERRED from 4 shops (docs/original-client-store.md:14). OPEN.

## Result table
Counts: 10 resolved (engineering, scratch runs), 6 open (U3 buy carrier, `[3,index]` form, 946 size, client display of the refusal, SpecialShop, questGate).

| Item | Result | Label |
|---|---|---|
| Buy-back of an unknown / empty shop id refused `unknown-shop`, gil and buy-back list unchanged, real gil and current list in the answer | host check PASS | MEASURED (scratch run), engineering only |
| No catalog / unreadable shops.json -> `shops-unavailable` | host check PASS | MEASURED (scratch run) |
| Refusal has exactly QuestHost's shop-result keys (accepted, buyback, changed, ctx, gil, item, op, qty, reason, shopId, total, type) | host check PASS | MEASURED (scratch run) |
| Switch off: Attach returns null; the stale-shop buy-back completes as before through QuestHost | host check PASS | MEASURED (scratch run) |
| Known shop + bad index, buy, sell, other types, bad field type: all pass to QuestHost unchanged | host check PASS | MEASURED (scratch run) |
| Encoded 766 / 710 / 486 / 335 / 710 packets give the documented shop-op messages (sell `[2,0,1]`, buy `[1,0,1]` via yield, buy-back `[3,0]`) | front replay PASS | MEASURED (scratch run) for our code; the client side is per the doc labels below |
| The front shows the E27 refusal as a window kept open (EventPlay scene 10, lead [0,100] + 220 buy-back params, opcode 946), with no log or slot update | front replay PASS | SYNTHETIC answer (`unknown-shop` for known shop 262151, which the host would not send); client acceptance OPEN |
| Probe off: hooked flow byte-identical to the unhooked one (packets and notes) | front replay PASS | MEASURED (scratch run) |
| Probe on: 1 record per request (via, family, decoded form) and per reply (packet, opcode, size, 946 size note); packets unchanged; optional JSONL file | front replay PASS | MEASURED (scratch run) |
| Hooks do not change test_event_flow.py: PASS/FAIL list identical with and without F1-F3 (65 PASS; 2 FAIL in both only because the scratch tree lacks work/e24 data) | same | MEASURED (scratch run) |
| U3: buy carrier (yield 147 vs return 710 family) | not settled | OPEN (sell is on 486 = return family, MEASURED E19) |
| `[3,index]` buy-back request form | used as documented | REFERENCE Kawari, unmeasured on TC |
| 946 EventPlay size (1048 recorder vs 1052 Kawari) | not settled | OPEN |
| Client display of an `unknown-shop` refusal | not observed | OPEN (unreachable from the front anyway) |
| SpecialShop window, packets, exchange columns | content closed | OPEN |
| questGate enforcement (shops.json `questGate`, note IC-SHOP-GATE-1) | not touched | OPEN |

## Switches (all default off, inert until registered)
- `OF_SHOP_BUYBACK_VALIDATE` (host, env, read at call time, only the exact value "1"). Same name as systems-wiring.md / sys-shops. Unset: `Attach` returns null, `Guard` returns null, nothing is loaded.
- `OF_E27_SHOPS_PROBE` (front, exact "1") and `OF_E27_SHOPS_PROBE_LOG=<path>` (optional JSONL file). Unset: every hook returns at once.
- Until the HOOKS.md lines are added, nothing calls the new code. The Python test is named `e27_shops_*` so the `test_*.py` glob skips it. The host checks run only after hook H4.

## Overlaps
- sys-shops (work/e27/lanes/sys-shops): same rule, same switch, but implemented in Runs (`RunService.ShopBuybackChecked`) with an edit to QuestHost.cs. This lane is the no-Runs, no-QuestHost alternative. Integrate one of the two (see HOOKS.md). No other lane's register.json defines a shop; this was re-grepped after the c5-sys-* and other wire-* lanes appeared (c5-sys-market / c5-sys-npc do not mention GilShop, shop-op or 262151). doh-*, open-dye and open-glamour only cite shop ids from shops.json as data.
- Other `wire-*` lanes share `src/Reimagined.OriginalFront/E27/`. Every file and type here is prefixed `E27Shops`.

## Exactly what I ran (all in scratch outside the repo: %TEMP%/claude/.../scratchpad/wire-shops)
1. `git archive HEAD src` into scratch, plus the 4 new files. HOOKS.md H1-H4 were applied by an anchor-exact script, which found each anchor once. A harness csproj referenced OriginalFront. Built with work/engine_route/dotnet (DOTNET_CLI_HOME / NUGET_PACKAGES as required, MSBuildEnableWorkloadResolver=false, private --artifacts-path): 0 errors, 0 warnings. Harness `E27ShopsChecks.Run("D:/Download/remake")`: **21/21 PASS** (project data read-only; saves in a temp dir that is deleted afterwards). The checks call `Guard` and then `QuestHost.Handle` through a local function in the same order. Hook H3 (the `case "shop-op" when` line in `Bridge.Handle`) was compile-checked only and never executed.
2. Copy of the working-tree src (dirty Program.cs/QuestHost.cs, without bin/obj) plus the new files plus H1-H4: OriginalFront build 0 errors, 0 warnings. The full OriginalFront self-test was not run.
3. Python (venv, -I -B -X utf8) with REIMAGINED_PROJECT=D:/Download/remake: `e27_shops_replay_test.py` **9/9 PASS** against a copy of the working-tree front, against a copy of the HEAD front (hooks in memory), and against a working-tree copy with F1-F3 written into event_flow.py (`hooks integrated`). All three also pass with `OF_SHOP_BUYBACK=0` in the shell, because the test pins that switch.
4. test_event_flow.py in scratch trees (copy of data/original-client and a stub docs/MASTER-SPEC-V3.1.md), with and without F1-F3: identical results (65 PASS, 2 environment FAILs).
5. `git apply --check work/e27/lanes/wire-shops/wire-shops.patch` from the repo root: OK. Applying into an empty dir reproduces the 4 files (identical except for CRLF).
NOT run: run-suites.sh, any existing .NET suite, the full OriginalFront self-test, the front, the client, any server.

## Shortest live measurements for what stays open
1. U3, 946 size, and the refusal/accept window behaviour, in one session. Set `OF_E27_SHOPS_PROBE=1`, talk to 麥森塔 (GilShop 262151 購買道具, territory 132), then:
   - buy 1 item;
   - sell 1 stack;
   - buy it back.

   The front log's `E27SHOPS` C->S lines show `via` (yield/return) for `[1,i,q]` and `[3,i]`, which settles U3 for buy and confirms the buy-back form. The S->C lines show the 946 reply (1048 bytes). If the window stays usable after the reply that follows the sale, the 1048 size is accepted. Also confirm that log row 1687 shows.
2. Client display of an `unknown-shop` refusal: there is no front path to it. Leave `OF_SHOP_BUYBACK_VALIDATE` off for play. The cheapest check is the same session with the switch on: a normal buy-back must still complete (shop id known).
3. SpecialShop: talk to any SpecialShop NPC with the front logging the client's packets after EventStart/EventFinish. The window/scene numbers are untraced, so no answer is attempted. It needs a traced scene and a column check against the TC EXH before any code.
