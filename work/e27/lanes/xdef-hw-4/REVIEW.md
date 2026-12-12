# REVIEW xdef-hw-4 (read-only, 2026-12-13)
Verdict: integrate (data-only; after blk-npcs-hw merged).
- Patch sha256 be52963e...0f23 matches STATUS; `git apply --check` OK; 71 files all new under data/original-client/quests/e28-xdef-hw-4/; no deletions/modes.
- Inert: nothing in src/ or work/original-client-run names the folder. The only absolute-path-looking string is a test mutation in test_check.py.
- Spot-check (12 of 34, applied in scratch) vs data/story/msq/quests: name, level 60, previous and issuer match for 67777 67773 67878 67772 67877 67886 67783 67891 67882 67781 67775 67892. Potencies/recasts/unlock levels not applicable (quest data).
- Web-informed: none (STATUS says only local sheets); INFERRED parts labelled (area-target NPC matches, kill binding, order-dp = candidate not pin). Nothing invented seen; 456 open items honestly listed.
- Tests assert (27 mutations) but I did not run them (read-only). STATUS honest: only 67778 and 67891 complete; never played.
- Caveats: 67886/67891 overlap x-hw-4 (pick one source per quest); 15 territories not in served-index; npcTable verdicts depend on blk-npcs-hw.
