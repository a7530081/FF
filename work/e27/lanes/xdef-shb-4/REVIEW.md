# REVIEW xdef-shb-4 (read-only review, 2026-12-13)

Verdict: **integrate** (one optional nit).

Checked
- `git apply --check` from repo root: OK. Patch has 81 `new file mode` diffs, all under data/original-client/quests/e28-xdef-shb-4/ (39 defs, 39 scene maps, register.json, check.py, test_check.py). No edits to existing files.
- Inert: no .py/.cs/.json in src, work/original-client-run or tools references e28-xdef-shb-4; HOOKS.md says nothing reads the folder. The three prerequisite NPC patches named in HOOKS.md exist (blk-npcs-ew, blk-npcs-shb-no-overlap, blk-npcs-hw).
- Applied in a scratch repo outside the project (43 entries in the lane folder). I did not run check.py or test_check.py.
- Spot-check of 12 randomly chosen quests (69314, 69601, 69598, 69307, 69546, 69594, 69299, 69552, 69549, 69602, 69599, 69303) against the installed TC Quest sheet via tools/story/_msq_schema.py: Name, ClassJobLevel[0], IssuerStart and TargetEnd all match (48/48). Alisaie / Alfinaud names in 69546 are present in ENpcResident_tc. check.py re-reads Quest, ENpcResident, BNpcName, Level and EObjName independently of the builder.
- Web-informed content: none claimed. The lane uses only local sheets, decoded scripts and NPC tables; chain order comes from data/story/msq/chain.json. Nothing in the data is labelled web-sourced and nothing is wrongly labelled.
- Nothing invented: unknown datums stay as itemised open items (64 scene-pin-open, 19 eobj-not-placed, 7 kill-name-open). The four QuestBattle ids (5038/5041/5042/5044) are left open rather than guessed. Instance ids 74/75/20071/76/77 are only referenced, not filled in.
- Tests assert: test_check.py has real plain asserts. The real data must pass and 31 in-memory mutations must each be reported.
- STATUS.md is honest: it says nothing was run in the client, uses MEASURED / INFERRED / OPEN labels, and states that only 3 of 39 quests have no closed capability or unserved territory. Its counts (12 complete, 90 open) are plausible from register.json.
- Potencies and recasts: not applicable (quest data). Unlock levels are quest levels, and they match the sheet.

Nits (non-blocking)
- check.py and the builder hard-code the default TC sheet path `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` as a fallback. It is overridable by `--exd`, `E28_EXD` and `E27_EXD`. It points at the read-only install and is not user-profile data, but it is an absolute path. Consider reading it from repo config.
- check.py strips `quest-var-sync` from the C# capability set. That is documented in STATUS.md, but it will need re-running once the writer change lands.
- The lane's src/ copies and the builder are not part of the patch (documented).
