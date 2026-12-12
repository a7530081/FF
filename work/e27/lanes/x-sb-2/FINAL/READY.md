# x-sb-2 READY

**Verdict: ready-data-only.** Inventory of slice 2 (41 quests, positions 42-82, 68217 .. 68051) plus 7 inert draft definitions (68217, 68020, 68023, 68035, 68039, 68044, 68050; schema `e27-x-sb-2-definition-draft/1`, not the playable.json shape, no scene maps). `register.json` has registered/enabled/live all false and `quests[]` empty. Nothing becomes playable from this patch.

**Version chosen:** ours (no work/codex/takeover2/x-sb-2). work/codex/sb-base/routes/main.json is a clue; the lane's order equals it (STATUS section 2) but no Codex value is used.

**Fixes applied:** none needed; REVIEW listed none. FINAL patch is byte-identical to the lane patch (new files only, so it is still valid at HEAD 1ae7ebde).
Remaining nit, left alone on purpose: build_xsb2.py docstring line 3 names the install path D:/Download/FINAL FANTASY XIV TC (descriptive; the scripts compute the sheet path from the repo root's parent).

**Files FINAL/x-sb-2-e27-definitions.patch adds (13 new), all under data/original-client/quests/e27-x-sb-2/:** 68020.json 68023.json 68035.json 68039.json 68044.json 68050.json 68217.json, register.json, inventory.json, inventory.md, territories.md, build_xsb2.py, check_xsb2.py. `git apply --check` from the repo root: OK.

**Hooks the integrator must add:** none. No switch. Nothing in src/ or tools/ reads the folder.

**Playable after integration: 0.** Every quest in the slice has the territory blocker: 613 紅玉海, 614 延夏, 622 太陽神草原 (and instance territories) have no data/original-client/npcs/<T>.json and are not served. The 7 drafts use only served capabilities but their scene dispatch is not determined (no scene maps built). The other 34 need closed capabilities: eobj-interact 34 (18 are pure arrival targets), event-enemies 8, quest-battle 2, instance-duty 2, emote 2. A single owner decision (an arrival-rule capability) would unlock the 18 area-only ones, per WAVE summaries. Each would still need a live client measurement.

**Checks run (patch applied for real into an empty scratch git dir; XSB2_ROOT=D:/Download/remake, XSB2_DIR=scratch lane, read-only on the repo):**
- `check_xsb2.py`: 0 failures (re-derives the slice from the TC Quest/ScenarioTree/ENpcResident sheets and compares).
- `check_xsb2.py --selftest`: 0 failures, 8 planted mistakes caught.
- Scripts inside the patch are identical to the lane-folder copies.
- Own spot-check: 258 distinct CJK names in the lane looked up verbatim in the installed TC exd sheets (all `_tc.exd`): 0 not found (12 item names such as 牛鬼尾肉 and 靈樹樹根 are quest event items, found only in the wider sheet set). 10 random samples ok. Reviewer additionally checked 18 quest names and 10 NPC names.
- No user-profile paths in data; no network or process code beyond a local git call in the builder.
**Conflicts with other lanes:** none. Quest ids are disjoint from x-sb-1, x-sb-3 and x-sb-4 (computed from the patches); writes only e27-x-sb-2.
