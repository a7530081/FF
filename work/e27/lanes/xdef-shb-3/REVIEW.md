# REVIEW xdef-shb-3 (read-only review, 2026-12-13)

Verdict: INTEGRATE (after the NPC-table patches; one optional nit).

## Checks
| item | result |
|---|---|
| applies | `git apply --check 0001-e28-xdef-shb-3.patch` OK at the working tree (MEASURED) |
| new files only | 81 `new file mode`, 0 `--- a/` hunks; all under `data/original-client/quests/e28-xdef-shb-3/` (39 defs, 39 scenes, register.json, check.py, test_check.py) |
| inert | no code hook, no switch; HOOKS.md step 7 confirms nothing reads the folder; `quest-var-sync` token ignored |
| absolute user paths | none of `C:\Users`/`a7530081`. Only two lines in check.py: default `--exd` fallback `D:/Download/FINAL FANTASY XIV TC/...named_tables/exd` (read-only install, overridable by `--exd`/`E28_EXD`). Nit: acceptable, optional to make it env-only. |
| sheet spot-check (12+) | Independently re-read Quest / ENpcResident / BNpcName with `tools/story/_msq_schema.py` on the installed TC sheets: quest name + nativeId + level match for 8 quests (69157 69171 69184 69187 69212 69214 69218 69298); issuer/receiver ENpcBase ids match Quest sheet for the same 8; ENpcResident names (1029783 琳, 1030213/1030216 阿莉塞) match; BNpcName 8428/8429 被操控的遊末邦市民, 8430-8432 得到寬恕的妒忌/偷竊/情欲, 8631 泳蟹, 9175 徘徊郊狼 match. Potency/recast/unlock-level checks are not applicable (quest data lane). |
| web-informed | none used; the only external-origin data is the community BnpcPairsSimple.json (local copy, MIT), labelled `pair-unique-community`, INFERRED; 69184 uses the quest text macro (`bound-text-macro`) |
| nothing invented | 92 gaps are left as explicit `definition.open` items; order-dp scene candidates are never pinned; EObj `ok-area-contained` rule labelled INFERRED; 69213 receiver Level row labelled script-actor derived |
| tests assert | test_check.py runs real data plus 38 mutations that must be caught (39 cases); checker re-reads sheets independently of the builder. Not re-run here (no suites). |
| STATUS honest | yes: states never played, never client-seen, 5/39 complete, every quest has play gates (unserved territories or closed capabilities), counts consistent with the per-quest table |

## Caveats for the integrator
- Merge order matters: blk-npcs-ew, then blk-npcs-shb with the 7 excludes (HOOKS.md), then this patch; otherwise check.py reports about 743 npcTable mismatches.
- check.py needs the BnpcPairsSimple.json file in the evidence pack and `state/test-work/story-schemas/...Quest.yml`.
- Not playable: no quest of this slice has empty `playGates`.
