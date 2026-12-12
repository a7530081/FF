# HOOKS xdef-shb-1 (data only, no code hook)

Order matters. From the repo root. `PY=work/original-client-study/venv/Scripts/python.exe`

1. Prerequisite (NPC tables 813 814 815 816 819 820 ...): `git apply work/e27/lanes/blk-npcs-shb/blk-npcs-shb.patch` (or `blk-npcs-shb-no-overlap.patch` when blk-npcs-ew is applied; then 813 815 819 820 come from blk-npcs-ew, which is a superset by (ENpcBase, instanceId)).
2. This lane: `git apply work/e27/lanes/xdef-shb-1/0001-e28-xdef-shb-1.patch` (83 NEW files under data/original-client/quests/e28-xdef-shb-1/)
3. Check (expect `0 problems`): `$PY -I -B -X utf8 data/original-client/quests/e28-xdef-shb-1/check.py`
4. Tests (expect `0 failures`): `$PY -I -B -X utf8 data/original-client/quests/e28-xdef-shb-1/test_check.py`
5. Without step 1 check.py reports 635 npcTable/territory mismatches (measured). Before step 1 run it as `check.py . --npcs <scratch dir holding the applied blk-npcs-shb patch>`.
6. Consumer hook (none exists today; nothing reads data/original-client/quests/e28-xdef-shb-1): when a quest of this folder is registered, copy `scenes/<id>.json` to `data/original-client/quests/scenes/<id>.json` (schema `original-client-quest-scenes/1`) and build its playable.json entry from `<id>.json` (`steps[]`, `issuer`, `receiver`, `capabilities`, `sceneDispatch`); `definition.open == []` and empty `playGates` are the gates to look at.
7. data/original-client/quests/e27-x-shb-1 (lane x-shb-1: inventory + 6 drafts) is a different folder; the six drafts 68817 68826 68828 68833 68835 68837 are superseded by `<id>.json` here. Both can be merged side by side.
8. Regenerate (lane folder, not in the patch): `derive.py` (re-derives builder/checker/tests from the xdef-hw-1 templates; set XDEF_TEMPLATE to a frozen copy), then `build_xdef_shb_1.py <repo> <stage outside repo> <npc overlay root>`, then `make_patch.py <stage> <patch out>`.
