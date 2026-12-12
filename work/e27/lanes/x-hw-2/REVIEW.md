# Review x-hw-2 (read-only)

Verdict: integrate-after-fix (minor)

- Patch: `git apply --check` passes; 6 NEW files, all under data/original-client/quests/e27-x-hw-2/; nothing existing modified; inert until 67531 is registered (no src/ reference).
- Checker (check_x_hw_2.py, run without selftest): 1 registered, 34 open, 35 inventory rows, 0 errors. Mutation selftest claimed 4/4 (not rerun).
- Names: all 35 quest names found verbatim in data/story/quests projections; NPC names (吉布里隆, 熱拉迪厄, 特製香料葡萄酒, 武神鬥技場, 德拉瓦尼亞雲海, 福爾唐伯爵府) found in installed TC exd / npcs/418.json.
- No network/process code. 

Fixes:
1. xhw2_common.py:14 hardcodes INSTALL_EXD = D:/Download/FINAL FANTASY XIV TC/... (absolute user path); make it a CLI arg/env default.
2. STATUS.md says git apply passes against HEAD 5525a4fe while recent HEAD differs; refresh the hash note (cosmetic).
Honest caveats (STATUS is honest): 67531 dispatch is INFERRED, not played; merge needs level gate / OF_QUEST_ALLOW_HANDOVER / questgrant 67530.
