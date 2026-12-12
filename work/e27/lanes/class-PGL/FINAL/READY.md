# READY class-PGL

**Verdict: ready-data-only** (inert blocker definitions + checker; `register: []`).

**Codex version chosen:** none (no work/codex/takeover2/class-PGL). Ours kept. STATUS.md records the verification of Codex round2-fixes starter/advance PGL entries (66090 four listener rows instead of one; 66091/66234 unplaced EObjs; 66094 extra unlock action 36940).

**REVIEW.md was missing; own review result:** applies cleanly; new files only (8 data + 3 tools); inert (`registrable:false`, register `enabled:false`, nothing loads the folder, playable.json untouched); no network or process code; names verbatim (see spot-check); tests assert (15, with 11 negative mutations; generator output equals shipped files, compared ignoring CR).

**Files the patch adds** (FINAL/class-PGL-data.patch 8 files + FINAL/class-PGL-tools.patch 3 files; both pass `git apply --check` from the repo root against HEAD f61df076):
- data/original-client/quests/e27-class-PGL/{66090,66091,66094,66098,66102,66103,66234}.json, register.json
- tools/e27-class-pgl/{build_class_pgl,check_class_pgl,test_class_pgl}.py

**Fix applied:** TC sheet path now `E27_TC_EXD` env var or existing `--tables` flag (default unchanged); `import os` added.

**Hooks the integrator must add:** none. **Switch name:** none (inert).

**Quests that would become playable:** 0 from this lane. 66094 is already in playable.json (tier D, verified by grep/parse in scratch) and its file here is only a blocker record for the missing quest-battle 30 / wait EObj part. Needs: 66090 (eobj-interact, event-enemies), 66091/66234 (eobj-interact, combo-credit), 66098 (eobj-interact, event-enemies, quest-battle 31; hand-over needs OF_QUEST_ALLOW_HANDOVER=1), 66102 (eobj-interact, quest-battle 32), 66103 (quest-battle 33 and 34 only; nearest to registrable). Live measurement: whether 試煉之岩 spawns one 土元精 per rock (4) or five; what the client sends for 木人 hits and whether 連擊 is required; how 崩拳 after 正拳 x3 is reported (counter UI8BH); quest-battle entry actor/sequence for scenes 14/14/12/5/8; quantity conflicts 66090 5/4, 66091 8/5, 66103 1/5; quest-battle enemy names.

**Checks run (scratch tree, FINAL patches applied for real):**
- `check_class_pgl.py --repo .`: 0 issues, 7 definitions (TC sheets read).
- `test_class_pgl.py --repo .`: 15 tests OK.
- `build_class_pgl.py --repo . --out <scratch>`: regenerates the 8 data files identically (ignoring CR).
- Independent TC-sheet spot-check: Quest 66090 堅若磐石, 66091/66234 疾風迅雷, 66094 鬥魂不再, 66098 點燃鬥魂, 66102 烈火光明星，馳騁奔流星, 66103 拳聖; BNpcName 113 土元精, 266 盧恩族護甲手, 216 毒蟾蜍, 696 黃蜂雲, 950 毒水蜥, 290 沙蠕蟲; ENpcResident 1003829 秋秋拓, 1003830 哈蒙, 1003890 維格法爾; EventItem 2000409 木人. All verbatim.
- Not run: dotnet, client, server, check_enemy_names.py. Engineering checks only.

**Conflicts with other lanes defining the same ids:**
- No file-path collision with any other lane patch.
- job-MNK defines 66098, 66102, 66103 (e27-job-MNK/, a wrapped definition with `definitionSha256`; same names and levels). Different folders; register each id from one source only. gap-data-3 and gap-order-4 list 66102 under both class-PGL and job-MNK; gap-order-3 records 66091 as covered by class-PGL; gap-order-2 mentions 66090; gap-order-6 records 66234 as covered by class-PGL.
