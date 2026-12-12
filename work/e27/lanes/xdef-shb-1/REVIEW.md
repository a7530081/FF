# REVIEW xdef-shb-1 (read-only, 2026-12-13)

Verdict: integrate-after-fix (one small data-tag fix; everything else passes).

## Checks
- Applies: `git apply --check` on the main tree returns rc 0 (MEASURED). Patch is 83 `new file mode` entries, 0 deleted/renamed/modified; all under `data/original-client/quests/e28-xdef-shb-1/` (43 top level incl. check.py, test_check.py, register.json; 40 scene maps).
- Inert: no code hook, no switch, nothing reads the folder (HOOKS.md step 6 agrees). Needs blk-npcs-shb merged first (documented, order given).
- Absolute user paths: none with a user name. The only absolute path is check.py's default sheet folder `D:/Download/FINAL FANTASY XIV TC/...` (same convention as other lanes; overridable by --exd / E28_EXD). Not a blocker.
- Sheet spot-check (I rebuilt the patch content in scratch and read the TC sheets with tools/story/_msq_schema.py, independent of check.py), 12 data points, all match:
  1. Quest name x40 (68815..68854): 0 mismatches.
  2. Quest ClassJobLevel[0] x40: 0 mismatches.
  3. Quest PreviousQuest chain x40: 0 mismatches.
  4. 68820 PreviousQuest 68819 and join 1.
  5. 127 distinct ENpcResident ids: names all equal the Singular column.
  6. Same 127: Level row X/Z equal the recorded positions (0 off by more than 0.01).
  7. BNpcName 8427 得到寬恕的懦弱 (68820 kill, text macro).
  8. BNpcName 8581 鷹蜓 (68847; Quest listener value 8581 equals the macro).
  9. BNpcName 8566 郊狼 (68830 candidate, correctly labelled candidate-unique-text-name, not a binding).
  10. BNpcName 8578 毒苔菇 (68850 reference-only candidate, stored as referenceCandidates).
  11. ContentFinderCondition 676 = 殺戮鄉村水灘村, Content 72, territory 837, Lv71 (68836 -> IC 72).
  12. ContentFinderCondition 649 = 水妖幻園多恩美格禁園, Content 65, territory 821, Lv73 (68848 -> IC 65).
  Potencies, recasts and unlock levels do not apply: this is quest data only, no combat numbers.
- Web: none used; every datum is local. Labels MEASURED / INFERRED / OPEN are present throughout and unresolved items stay open (144 open items listed, 12 kill names unbound, 30 eobj placements unbound). Nothing invented that I found: unresolved kill bases keep nameStatus unresolved, order-dp interactions are not counted as pins.
- Tests assert something: test_check.py runs real data plus about 39 mutations (wrong name, level, previous, Level row, npcTable claim, slice ids, fake pins, kill name, capability drift, ...), each expecting a specific error substring. Not tautological. I did not run them (no suites).
- STATUS honest: states "never seen in the client", "not playable yet", closed capabilities per quest, 68835 only INFERRED, QuestBattle 185 data file absent.

## Findings
1. (fix) Every one of the 40 definitions carries `groups: ["msq:heavensward"]` (hard-coded at build_xdef_shb_1.py line 691, inherited from the xdef-hw-1 template by derive.py) while genre is 漆黑反叛者 and the chain is Shadowbringers. Wrong tag; any consumer grouping by it files these under Heavensward. Change to a Shadowbringers tag (e.g. `msq:shadowbringers`) in the builder, rebuild, remake the patch. check.py/test_check.py do not look at this field, so add an assertion.
2. (note) 68848 target NPC 1031669 尤里安傑 has territoryId/levelRow/position null (npcTable status no-territory). Honest and not counted as placed; keep it visible in the open list.
3. (note) Duty ids (IC 72/65) are referenced by id only; Quest sheet InstanceContent[] is 0, binding comes from the content inventory and matches the CFC rows above. QuestBattle 185 data file is absent, a documented play gate.
4. (note) Builder/checker are derived from a snapshot of a still-changing xdef-hw-1 lane; hashes are recorded. Rerun derive.py if that lane moves.
