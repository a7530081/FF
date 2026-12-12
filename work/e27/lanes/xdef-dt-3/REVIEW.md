# REVIEW xdef-dt-3 (read-only, 2026-12-13)

Verdict: INTEGRATE (data only, inert). Apply after blk-npcs-dt.

## Checks
- Applies: `git apply --check` OK at current tree. Applied in a scratch dir outside the repo: 85 files (41 quests, 41 scenes, register.json, check.py, test_check.py).
- New files only: 85 `new file mode`, 0 `--- a/` edits. All under data/original-client/quests/e28-xdef-dt-3/.
- Inert: register.json has registered/enabled/live = false. No hook is needed or provided.
- Absolute user paths: none. One default in check.py points at the read-only TC install `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`. This is project-standard, overridable with --exd or E28_EXD, and only read.
- Spot check (12 random of 41: 70495 70906 70903 70488 70835 70842 70484 70480 70904 70780 70781 70487): the quest name, native id (KinGme...) and issuer name all occur in the local TC Quest and ENpcResident sheets. The previous chains stay inside the slice, with 70289 as the only external entry. Presence is a byte match, not a row-level join; check.py does the structural join. Action potency, recast and unlock level do not apply to quest data.
- Web-informed parts: none claimed. The data comes from local sheets and data/story/msq/chain.json. INFERRED items (order-dp scenes, the enter-area to eobj-interact mapping) are labelled and never marked pinned.
- Nothing invented: unknown data is listed as open, not guessed. Examples: QB 5081 has no row, BNpcName is withheld for 70486/70487/70842/70902, and 33 EObj placements are unresolved.
- Tests: test_check.py is a small mutation test (4 defs; STATUS says every in-memory mutation is caught). check.py has 485 lines of real sheet assertions. I did not run either, per the rules; STATUS reports 0 problems / 0 failures.
- STATUS honest: it says nothing was played, 8 of 41 are definition-complete, and 33 have 187 open items. READY says "ready-data-only", not playable.

## Notes for the integrator
1. Apply blk-npcs-dt first. Without it, check.py reports NPC-table problems, or you need `--npcs <overlay>`.
2. Supersedes the e27-x-dt-3 inventory and drafts. Do not load both.
3. The 142 open scene pins and the unserved capabilities (eobj-interact 19, instance-duty 5, event-enemies 4, quest-battle 1, emote 1) mean the data unlocks no quest by itself.
4. Re-run check.py and test_check.py after merge to confirm 0 problems / 0 failures.
