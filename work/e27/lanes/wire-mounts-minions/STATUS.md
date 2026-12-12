# wire-mounts-minions lane STATUS (2026-12-12, base HEAD 70e562f3)

Patch lane: nothing in the main tree was modified. This folder holds the deliverables: `wire-mounts-minions.patch` (5 new files), `HOOKS.md` (4 one-line hooks), `register.json`, and `harness/` (a checks project used from a scratch copy; it is not part of the patch).
Switch: `OF_E27_MOUNTS_MINIONS=1`. Unset is off. The code is inert until HOOKS.md is registered, and with the switch off the wrapped answer is byte-identical to the existing one (measured).
Labels: MEASURED = file:line or a command run here. INFERRED. OPEN. ENGINEERING CHECK ONLY: nothing was run against the client, the front or a server.

## Result table

| # | Item | Result | Label |
|---|------|--------|-------|
| 1 | Swimming while mounted on the ground: main `Water` "swim" clears Passengers only, reports nobody in `released`, and leaves CompanionMounts in place (RunService.Travel.cs:343). | Host `E27MountsMinionsHost.Wrap` reads the session state first, calls the existing public `RunService.Alight` for every passenger and own-mount member, then runs the normal Water. The answer's `released` lists them, and `releasedCompanionMounts` / `e27` are added. Flying is still refused with "flying". The OF_DIVE dive-from-flight path is untouched. | MEASURED (checks 13/13) |
| 2 | Front: an op `water` result never sends dismount steps for members (travel_flow.py:242 and flight_front.py:215 op lists leave out water; bridge_front.py:1540 handles only the dive meta). | `e27_mounts_minions_front.water_result_steps`: AC 930 from each released member, or `flight_front.pillion_alight` plus seat removal for an OF_PILLION seat. The rider gets nothing. | MEASURED (replay 8/8, hook 6/6) |
| 3 | Dismount: main `Dismount` clears CompanionMounts but `released` = passengers only (RunService.Travel.cs:272-273). Own-mount AI members are never told to get off. | Host appends the own-mount members to an accepted dismount's `released`. The existing `travel_flow.result_steps` already sends their AC 930 (replay test), so no front hook is needed. | MEASURED |
| 4 | Minions: CT 102/103 -> AC 270 already wired under OF_STORE (bridge_front.py:2192, HEAD :2168). Re-send after FinishZoning is at bridge_front.py:705-710 (frame-confirmed, docs/original-client-play.md:2198-2199). | Not duplicated and no hook. The replay test checks that a water release never emits AC 270. | MEASURED (code), not re-seen live |
| 5 | Mount via 473 type 13 -> 814, ACS 903 unlock, CT 101 -> AC 930 + ACS 915 | Already wired (TravelHost/travel_flow). Only decoded in the replay to confirm the messages that Wrap sees. | MEASURED (code); 814 and 930+915 frame-confirmed (travel-packets.md:252-253) |

Counts: resolved 3 (items 1-3, engineering only), already wired and reused 2 (items 4-5), OPEN 6 (below).

## Evidence
- MEASURED: docs/original-client-travel-packets.md:41-42 (mount 473 type 13 -> 814; CT 101 -> AC 930 + ACS 915), :65-67 (CT 101/102/103), :80, :92 (814), :113-115 (903/915/930), :215 (AC 270 REFERENCE), :252-254 (814 alone and 930+915 confirmed in a frame; pillion inconclusive).
- MEASURED: data/original-client/travel/mounts.json Mount 34 「大陸行鳥」 seats 2, Mount 4 「古卜」. territories.json 140 「西薩納蘭」 mountAllowed/enableRidePillion true. data/original-client/store/unlock-items.json Companion row 1 「微炸彈」, row 2 「自走人偶001號」. All names are verbatim client-sheet extracts, read by the tests.
- INFERRED: the AI members are recruited only for content (AGENTS.md 2026-12-06), so the release path is rarely hit.
- REFERENCE: AC 930 sourced from an NPC member (travel_flow U-P2). AC 270 MinionSpawnControl name.
- Alternative not used: Codex `work/codex/systems/handoff/default-off/mounts.patch` (Water overload with releasePartyMounts; it edits the shared RunService.Travel.cs and Travel.Checks). That patch reports passengers only, while this lane also reports the own-mount members. Choosing between them is an integrator decision. The sys-mounts lane's `tools/systems_pack/mounts/mount_rules.py` is not applied and is not imported.

## OPEN (shortest live measurement)
1. What the client expects when it starts swimming while mounted (does it dismount itself on CT 608, or does it need AC 930 / ACS 915 / a Conditions packet?). CT 608 has no row in the packet docs (REFERENCE name in travel_flow.py:40). Live: in 140, mount 4, walk into water. Log the CT 608 and watch whether the rider stays on the mount with the server sending nothing.
2. Does AC 930 sourced from an NPC member release it from a pillion seat or from its own mount (U-P2)? Live: OF_E27_MOUNTS_MINIONS=1, recruit 2, Mount 34, `travel seat`, walk into water. Frame: both members on foot.
3. The order Alight -> Water writes 2-3 save operations. A crash between them leaves the members released while the character is still mounted (INFERRED harmless: `travel-sync` clears the session at login).
4. Minion after relog: `store_minion` is front memory only, and the rules do not persist the summoned minion. Whether the original keeps it after logout is unknown. Live or official guide check, then decide.
5. Minion without OF_STORE: the owned list comes from store-sync, so with OF_STORE off CT 102 is unanswered (bridge_front.py:2192 is inside the store branch). Decide whether minions need their own switch.
6. The Bridge self-test with H2 was not run here (it needs the full data/ tree). The same `E27MountsMinionsChecks.Run` passed 13/13 in the harness.

## Exactly what was run (scratch only, outside the repo)
- `git archive HEAD` subset -> scratch tree. New files written there. `dotnet build harness/Harness.csproj -p:Root=<tree>/ --artifacts-path <scratch>` (0 warnings, 0 errors). The harness gave `E27-MM 13/13`.
- `dotnet build src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj` on the tree with the patch only (0 warnings, 0 errors), and again with H1+H2+F1+F2 applied (0 warnings, 0 errors).
- With venv python -I -B -X utf8: `e27_mounts_minions_replay_test.py` OK (8). `e27_mounts_minions_hook_test.py`: SKIP unhooked, 6/6 hooked. Existing `test_travel_front.py` 28/28 hooked. Existing `test_travel_flow.py` OK.
- A fresh `git archive HEAD` with `git apply wire-mounts-minions.patch` re-ran the harness 13/13, the replay OK and the hook SKIP. The real repo got `git apply --check` only: OK.
- Not run: work/e14/run-suites.sh, any server, front, game or listener.
