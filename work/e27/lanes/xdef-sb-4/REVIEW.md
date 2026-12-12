# REVIEW xdef-sb-4 (read-only review, 2026-12-13)
Verdict: integrate-after-fix (data-only, inert; fix the doc items below, apply after blk-npcs-sb).

Checked
- `git apply --check` OK from repo root; 83 diffs, all `new file mode`, all under data/original-client/quests/e28-xdef-sb-4/ (no existing file edited).
- Inert: no code hook; HOOKS.md step 7 says nothing reads the folder; register.json flags false. Only gates stop quests from being registered (0 of 40 registerable).
- Absolute user paths: none in data; one hit is a deliberate mutation string in test_check.py ("C:/Users/someone/x").
- Spot-checked 14 quests (68498/99/500/08/60/63/09/10/12/80/82/83/719/721) against data/story/msq/chain.json: name, level 70, chain position/orderKey, previous-quest all match. Issuer 阿爾菲諾 (68500) Level row 7074634 appears in local data/story/msq/quests/68500.json. Chain position 123-162 and ids 68498..68721 are consistent.
- Web: none used (STATUS says so); inferred items are labelled (INFERRED, order-dp, bound-reference-*). Open datums are listed rather than invented (454 open items).
- Tests assert: test_check.py has about 39 mutation expectations; STATUS claims 39/39 caught. Not re-run (read-only, about 3 min).

Fix before integrating / caveats
1. STATUS says "Open items 454" while the lane summary says 45; make one number consistent.
2. 68498 is also defined in a lane built on sizes [41,41,41,39] (xdef-sb-3); keep exactly one copy.
3. Requires blk-npcs-sb patch first; without it check.py only lists NPC claims as unverified notes.
4. order-dp scene pins (299 interactions) are only candidates; do not register from them without client observation.
5. STATUS honest overall (nothing run, no client/server). Check results were not re-executed by this review.
