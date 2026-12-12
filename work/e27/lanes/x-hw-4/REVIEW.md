# Review of lane x-hw-4 (read-only)

Verdict: integrate-after-fix (minor).

Checked:
- `git apply --check` from the repo root: exit 0. The patch has 8 new files and no edits to existing files. Paths: data/original-client/quests/e27-x-hw-4/ (2 definitions, 2 scenes, register.json) and tools/original-client/quests/e27_x_hw_4/ (core, check, test_check). STATUS.md says "12 new files"; that count includes the files in the lane folder.
- The files are inert until merged: no switch, and nothing in src/ names the lane. Merging needs the integrator to append to playable.json and copy the scene maps, and the quests need OF_SCENES_NEW=1.
- No absolute user paths or private data in the patch. The only process code is a read-only `git ls-files` call in check.py. There is no network code.
- Names: 20 strings were grepped against the installed TC sheets (Quest, BNpcName, Item, PlaceName and related). All 20 were found: 靈魂繼承者, 路易索瓦的得意門生, 藏悲痛於心中, 四國會談, 出人意料的幫手, 命運的止境, 伊修加爾德假日, 庫爾札斯西部高地, 阿爾菲諾, 帕帕力莫, 阿莉塞, 迷你穆恩布瑞達, 管弦樂琴樂譜：永遠的離別, 石之家, 嘎埠, 德拉瓦尼亞雲海, 憶罪宮, 炎帝陵, 福爾唐伯爵府. The reward items are in Item sheets.
- test_check.py has 23 assert/def lines, including negative mutations. I did not run it, as instructed.
- STATUS.md is honest: it says it is engineering data, nothing was played, confidences are inferred, and the 32 open quests are not claimed as done.

Fixes before integrating:
1. The lane folder has unstaged deletions of tracked core_hook.py and core_scene.py. Confirm they are intended leftovers from an older layout and commit the deletion, or restore them. They are outside the patch.
2. STATUS.md says "2 quests registered" and also lists the chain and `groups: msq:heavensward` as an invented but flagged naming. The integrator should confirm that group string, since no sibling lane uses it.
3. build_x_hw_4.py hardcodes the sheet location relative to the repo root's parent. This is fine for a local script, but note it is not portable.
