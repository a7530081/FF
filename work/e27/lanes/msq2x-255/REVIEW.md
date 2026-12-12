# Review: lane msq2x-255 (read-only review, 2026-12-12)

Verdict: **integrate** (two nits listed below; neither blocks the merge).

## Checks
- `git apply --check` from the repo root at the current HEAD: OK. 7 files, all `new file mode`, no edits to existing files:
  data/original-client/quests/e27-msq2x-255/{65963.json, register.json, scenes/65963.json, proposals/scenes/65964.json}, tools/quest_e27_255/{build,check,test}_e27_255.py.
- Inert until registered: nothing in src/, work/original-client-run/ or tools/ reads the lane folder. The only directory loaders (StoryQuests.cs:182, build_enemy_bindings.py:96) are non-recursive `*.json` reads of other folders. The proposal for 65964 is not wired in.
- No network or process code: the patch has no socket, subprocess, http or 127.0.0.1 code. The only absolute path is `INSTALL_EXD = D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`, which is read-only and the same convention tools/story/build_*.py already use. The patch holds no private data.
- I reran the lane checker and tests myself on the patch applied to an empty scratch directory. This is an engineering check only:
  - `check_e27_255.py`: `ok 65963 漫長的慶功會: 4 steps, 6 NPC placements checked`, 0 errors.
  - `test_e27_255.py`: 27 tests OK.
  - The tests include negative cases (the generator's own record fails, a 巴薩羅繆/皮平 swap is rejected, the installed 65964 map fails coverage), so they do assert something.
- Names and values checked independently against the TC sheets through tools/story/_msq_schema.py (all verbatim):
  - Quest Name/Id, 17 rows: 65906 伊達的決心 GaiUse601 through 65964 希望的燈火 GaiUse616, plus 70127 皇都伊修加爾德保衛戰 XxcUse607 and 65965 犧牲與誓言 GaiUse508. The 6xx block claim holds.
  - ENpcResident Singular, 8 rows: 莫莫蒂 1001353, 娜娜莫的侍女 1010997, 皮平 1010998, 巴薩羅繆 1001821, 阿爾菲諾 1011622/1010928, 雅艾勒 1006401, 奧爾什方 1006384.
  - BNpcName 3340 莫高海蛇.
  - EventItem: 2001545 微髒的瓶子, 2001546 買花的錢, 2001547 梅茵菲娜雛菊.
  - Quest 65963: GilReward 1502 and ExpFactor 20 match the lane file. PreviousQuest 65962, IssuerStart 1001353, TargetEnd 1006384 and level 50 also match.
  - Level rows: 3146810 is T130 at (21.07, 7.45, -78.78) with Object 1001353. 5608625 is T141 at (76.35, -0.47, -169.68) and 5608535 is T155 at (222.87, 252.33, 119.04); both match STATUS.
  - `expAmount` is null and declared as not recovered, so it is not invented.
- STATUS.md is honest: everything is labelled as an engineering check, it says nothing ran in the client or on a server, and the relocation gap and the live questions are left OPEN. Note: the orchestrator's lane summary said "I ran the game", but STATUS says the game was not run. STATUS is correct.

## Nits (fix when convenient)
1. STATUS.md line 132 says the apply check ran "at HEAD b31962f", while line 4 says ba05409. Make the two lines agree. The check passes at the current HEAD.
2. STATUS.md line 131 records a scratch path that contains the Windows user name. It is not in the patch, but a relative description ("session scratchpad") would be better.

## Integrator reminders (from the lane, confirmed)
- Merge step 2 *replaces* the shared scenes/65963.json. A half merge is caught by `check_e27_255.py --merged`.
- POPRANGE relocation after scenes 4 and 8 is not served (shared gap). 65963 is reachable only with a test grant of 65962.
