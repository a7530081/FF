# kit-MCH review (read-only)

Verdict: integrate-after-fix (minor, documentation/merge only; no code defect found).

- Applies: `git apply --check` OK. 11 new files only (6 data json, MachinistGauges.cs, test program + csproj, 2 tools); no existing file touched.
- Inert until hooked: data lives in data/jobs/e28-kits/MCH, not in catalog-manifest until `tools/e28/mch_install.py` runs; MachinistGauges.cs is a self-contained partial of CombatWorld (all members `Machinist*`); test project is not in any solution. Hooks are marked `E28 kit-MCH hook`, installer is idempotent and aborts if an anchor is missing.
- No absolute user paths (only grep hit is an installer error message); installer takes the repo root as argument.
- Spot-check vs data/jobs/generated/mch/actions.json: all 40 catalog abilities compared for name, sourceActionId, unlock level, and potency (at least one bracket value) = 0 mismatches. Recast/charges/unlock-quest checked by hand for 17 (Drill 20s/1 charge/67246, Air Anchor 40s Lv76, Chain Saw 60s Lv90, Hypercharge 10s/67233 Lv30, Ricochet 30s/2 charges/67240, Wildfire 120s Lv45, Heat Blast Lv35/67234, Auto Crossbow Lv52/67242, Flamethrower Lv70/68445, Queen Lv80, Excavator Lv96, Full Metal Field Lv100, etc.): all match.
- Web-informed parts are labelled in STATUS (OPEN/INFERRED): overheated 1.5 s GCD, 100 heat/battery caps, rotation priority order, Queen/Rook strike scaling. Nothing found invented beyond those.
- Tests: Program.cs has real assertions (137 checks claimed, engineering-only; I did not re-run). STATUS is honest: states engineering checks only, lists 8 engine gaps and the QuestCatalog.ClassJobIds ending at NIN (quests 67232.. not yet playable).
- Fixes before merge: (1) HOOKS.md says 7 hook edits, READY.md says 9, STATUS says 7 - reconcile; (2) other kit/rotation lanes hook the same Casting.cs/Kit.cs/GameplayKeys.cs/manifest, expect hunk merging; (3) add ClassJob 31 to QuestCatalog before MCH is actually playable.
