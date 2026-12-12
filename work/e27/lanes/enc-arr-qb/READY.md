# READY: enc-arr-qb

**Verdict.** READY to apply as inert data. It is data only and engineering-checked; nothing in it was verified in the client. MEASURED-live (work/e28/live3.md:77-84, 197): the quest-battle prompt hangs on CT 9003, and no quest-battle instance host is installed.

**Apply.** Run `git apply work/e27/lanes/enc-arr-qb/enc-arr-qb.patch`. It adds new files only; `--check` returned rc 0 at 182ae008. Then run `tools/quest-battles/e28_arr_qb/check_e28_arr_qb.py --selftest`; the expected result is 0 issues and 15/15 mutations caught.

**Switch.** None in the patch. The proposed switch is `OF_QB_ENCOUNTERS=1` (default off), together with `OF_QUEST_BATTLE=instance`. See HOOKS.md.

**What it unblocks.** One encounter file for each of 99 battles (2.x QB2..QB101, plus QB87/88), shaped for the existing dataset loader. It contains:
- 1200 bound placements with TC names, positions and levels.
- Wave plans: REF Sapphire triggers for QB11/15/19/35/37, 改編 for the rest.
- 46 bosses, each with a TC-sheet ability list and a 改編 fallback (auto-attack plus abilities on recast). HP is OPEN, with a labelled fallback.
- Win and defeat rules.
- Coffer search results: none found.

**Before it can be played:**
- An instance host has to name the active QB.
- A wave gate has to be built.
- Respawn has to be disabled (the loader enforces at least 5 s).
- Released waves have to be aggroed, because 870 points read as passive.
- Boss HP needs a real source. With the fallback HP (for example 243 at Lv12), the QB11/35/37 HP-threshold add waves would fire almost at once.

The first four items are code outside this patch (HOOKS.md). The web pass was minimal: one page (QB15), which gave identification only. Boss HP and timelines were not searched on the web for the other 45 bosses.

**Conflicts.**
- 11 QB territories (248, 266-271, 273, 274, 317, 318) already have auto-loaded `spawns/encounters/<tt>.json` files. With the hook on, the e28 file must take precedence for the active QB.
- There is no overlap with the duty-1..3 or blk-duty-bosses territories.
- The data depends on the blk-qb-enemies bindings. Regeneration needs that patch; the data files themselves do not.
