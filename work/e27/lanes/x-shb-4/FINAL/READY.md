# READY: x-shb-4

**Verdict: ready-data-only**

Inert data and checker only. Nothing is played, registered or live. 3 of 39 quests are static candidates with caveats and are not reachable through the normal chain.

## Version chosen
- Codex takeover2/x-shb-4 is docs-only (no alternative patch). Its one claim (journal split: positions 119-138 = 拂曉回歸 JournalGenre 9, 20 quests; 139-157 = 末日序曲 JournalGenre 10, 19 quests; no genre 8) was verified against inventory.json (20 / 19). Taken, and applied to the lane STATUS.md (REVIEW must-fix item 1). Our patch kept unchanged, since the fix is wording only.
- Patch re-checked against HEAD 1ae7ebde: identical to 0001-e27-x-shb-4.patch, applies cleanly, no drift.
- SHA-256 of FINAL/0001-e27-x-shb-4.patch: 8e1cd681e31f2e66b3029fc928123d0eea3df6ea88f36952f5e632e611b1ed01

## Files the patch adds (7, new files only)
- data/original-client/quests/e27-x-shb-4/register.json, inventory.json, 69546.json, 69549.json, 69550.json
- tools/original-client/quests/e27_x_shb_4/check.py, test_check.py

## Hooks and switch
- No hooks, no HOOKS.md, no switch. Nothing reads e27-x-shb-4. Flags registered/enabled/live = false.
- To use the 3 quests an integrator must convert them from the e27 draft schema to the definitions-e25d schema, register them, and add test grants for previous quests 69545 / 69548.

## Playable-after-integration
- Count: 3 (69546 找回你的心, 69549 代理首領希卡爾多, 69550 子彈穿透激浪), only with test grants, since 69545 / 69548 are blocked. 36 stay OPEN (26 territories without NPC data; closed capabilities eobj-interact 23, instance-duty 5, quest-battle 4 with ids 5038/5041/5042/5044 unresolved, event-enemies 2).
- Needs a live measurement: client handling of script kinds menu (69546), spawn (69549, one step maps to scenes 2,3,4,6,8), yes_no (69550), and whether standby (69550) is satisfied by talk.

## Checks run (patch applied in a scratch repo outside the tree; real repo root passed read-only for the sheets)
- git apply --check from repo root on HEAD 1ae7ebde: pass.
- check.py: 0 problems. test_check.py: 33 checks passed.
- Review spot-check: 39/39 Name, level and PreviousQuest match the TC sheets; issuer/receiver 38/39 (69312 issuer is an EObj, expected).
- Not run: .NET (no code added), game, servers.

## Conflicts with other lanes (register.json ids)
- c5-shb-duties/FINAL defines 69301, 69311, 69551, 69602 (quest-battle quests). Here they are notRegistered (OPEN), so no collision; take the definitions from c5-shb-duties.
- c5-shb-jobs (and its FINAL) defines 69318. Here it is notRegistered; take c5-shb-jobs.
- Mentions only: c5-shb-duties 69305/69313/69314/69547/69598, c5-shb-optional 69306/69318/69552, x-ew-1/2/3 mention 69602. No definition clash for 69546/69549/69550.
