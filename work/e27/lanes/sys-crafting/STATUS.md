# sys-crafting lane STATUS

NOT queued for integration. Default-off (env OF_CRAFT=1, PROPOSED name), inert, new files only; no shared list, run-suites.sh or src/ file edited.

## Deliverable
- crafting.patch (6 new files; `git apply --check` from repo root at HEAD 501c7e7: OK, run):
  - tools/systems_pack/crafting/CraftingRules.cs: Codex crafting.patch rules (base 3c5cfe3) plus CraftingSwitch gate; Start/Cancel/CompleteNormal return "crafting-disabled" unless OF_CRAFT=1 (or an injected Func<bool> in tests). Deliberately NOT under src/: only the test project links it, so no shipping project compiles it.
  - tools/systems_pack/crafting/recipes.sample.json (Codex out/recipes.json, 3 recipes), register.json (integrator merge, queued_for_integration=false, requires_first), ENTRY-SPEC.md (hooks, packets, switch, tests, live questions).
  - tests/Reimagined.Crafting.Checks (Program.cs + csproj): 12 checks; takes repo root dir as argv[0] like run-suites.sh does.

## Evidence
- MEASURED: work/e26/plan/systems-wiring.md:57-63 and :97 (no host/front verb, no persistence, only 3 recipes, no craft formulas, no window evidence); packet facts ItemInfo 416 and InventoryActionAck 836 from docs/original-client-inventory-packets.md:144 and 2.2; no crafting opcode in docs/original-client-*-packets.md (grep: no synthesis/craft hit); 752/168 are EventResume family (event-packets.md:46,410); API used exists at HEAD (ClientInventory.cs: Clone/All/Count/Get/Set, InventoryRules.Add:322).
- INFERRED: switch name, host verb style (QuestHost.cs:130), SaveStore.Mutate persistence pattern (JobQuests.cs:36).
- OPEN: every crafting opcode/offset, Synthesis window, progress/quality/durability/CP/EXP formulas, failure and cancel cost, HQ rules, full Recipe table, CraftAttempt persistence.

## Ran
- Scratch copy (outside repo) of src/Reimagined.Runs + items data + the patch files; project .NET 8 SDK with private --artifacts-path: build 0 errors, Crafting.Checks 12/12 both with OF_CRAFT unset and OF_CRAFT=1 (the tests inject the switch). `git apply --check` on repo; patch applied to an empty scratch dir, content equals scratch tree modulo CRLF.
## Could not run / did not
- No suite runner, no game/server/client, nothing against current main build tree (tests ran on a scratch copy of Runs at HEAD 501c7e7 sources). No front-level test (no verb exists).

## Must exist first
1. Full Recipe/RecipeLevelTable extract in data/original-client. 2. Decoded crafting packets + live Synthesis window evidence. 3. Persistence slot for CraftAttempt in the inventory's SaveStore.Mutate. 4. Host verb with server-owned attempt id and trusted success signal. Then: move CraftingRules.cs to src/Reimagined.Runs, add "Crafting" to run-suites.sh.
