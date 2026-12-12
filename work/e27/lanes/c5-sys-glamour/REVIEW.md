# c5-sys-glamour REVIEW (read-only, 2026-12-12)

Verdict: integrate (the nits below are optional).

## Checked
- `git apply --check` of c5-sys-glamour-0001.patch at HEAD 6834b1cc: OK. STATUS names f353b0fe. The patch adds new files only, so the newer HEAD does not affect it.
- The 5 files are all new and sit in the lane's declared places: data/original-client/e27-sys-glamour/ (2) and work/original-client-run/e27_glamour_{build,wire,test}.py. No existing file is modified.
- The patch is inert. register.json has `readers: []` and `contentClosed: true`. Nothing imports e27_glamour_wire until the HOOKS.md lines are added. Every hook is gated on `OF_E27_GLAMOUR=1`, and slot_kwargs returns kw unchanged when the switch is off.
- I re-read the hook anchors. Each one exists once in the working tree: inventory_flow.py:20 and :153, bridge_front.py:34, :780 and :1040. The I4 anchor docstring is present. bridge_front has `_inv_send(seq)` with (name, opcode, payload) tuples, and the B3 hook matches it.
- The I3/I4 replacements (spawn_models, model_equip_payload) reproduce flow's logic exactly when there are no appearance keys (compared by reading the code). ip.item_info already accepts glamour= and stains=, and ip.model_equip already accepts second_stains=, so no packet code changes.
- Privacy and network: the patch has no absolute paths. The builder requires TC_EXD and has no default path. The patch has no socket or HTTP code. The only subprocess is the test re-running the builder's `--check` with sys.executable.
- TC data: I rebuilt glamour-items.json in memory from the read-only TC Item sheet (`D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`) with the lane's builder. It is byte-identical to the patch content.
- Spot-check of 19 rows against the Item sheet: Name, DyeCount, IsGlamorous and ItemGlamour all match the lane's lists.
  - 10917, 3718, 16068, 34565: dye 1.
  - 8688, 10396, 49114, 15121: dye 2.
  - 9491, 2191, 7840: not glamorous.
  - 17726, 17740, 17741: ItemGlamour 0.
  - 2983 人族束腰衣 (2, true, 21800), 3520 人族手套 (1, true, 21800).
  - The constants 21800 幻象棱晶, 7621 驅幻晶 and 7671 純淨棱晶 are verbatim.
  - items.json names agree for all picks.
- No second rule set: the lane ships no rule at all. The Codex Dresser was not adopted, and STATUS gives reasons that can be checked. The Stain count of 129 agrees with open-dye's STATUS. open-dye and open-glamour ship data only and are referenced, not copied.
- No multi-human features. The glamtest TEST AID is labelled, display-only, in memory and cleared at login.
- The test asserts something real: 41 check() calls, including byte-identity when off and offset-level checks when on, and it exits 1 on any failure. I did not run it, as instructed. The lane reports 46/46.
- STATUS is honest. It separates MEASURED, INFERRED and OPEN, lists what was not run (.NET, servers, game, suites) and flags owner decisions.

## Nits (optional)
1. register.json and STATUS point to stain and quest data as "work/e27/lanes/open-dye dye-table.json" and "work/e27/lanes/open-glamour glamour-dossier.json". After integration these files live at data/original-client/e27-open-dye/dye-table.json and data/original-client/e27-open-glamour/glamour-dossier.json. Point the references there.
2. STATUS "Ran" line contains an absolute per-user scratch path (C:/Users/<user>/...). It is in the lane folder only, not in the patch. Replace it with "session scratchpad".
3. HOOKS.md: also add OF_E27_GLAMOUR to the unset list in work/e14/run-suites.sh when integrating (already stated; reminder only).
