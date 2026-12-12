# READY: open-levequest (2026-12-12, HEAD cd242cec)

**Verdict: ready-data-only** (6 inert new files; the lane's own REVIEW said integrate; verdict narrowed to data-only because no unlock quest can be listed until leve capabilities exist).

**Codex version: none.** No `work/codex/takeover2/open-levequest` exists. `takeover2/leve` is a different lane (`leve`, data under e27-leve) and was not substituted (see conflicts). Our version kept unchanged; no must-fix items in REVIEW.

## Files in FINAL
`open-levequest-final.patch` (byte-identical to open-levequest-0001.patch; `git apply --check` OK at HEAD cd242cec), `register.json` (the one the patch adds), `READY.md`.

## Files the patch adds (6, new only)
`data/original-client/e27-open-levequest/`: `build_leve_tables.py`, `check_open_levequest.py`, `register.json`, `leve-unlock-table.json` (16 quests), `levemete-table.json` (53 ARR levemetes), `arr-battle-leves-lv1-15.json` (88 leves).

## Review done here (REVIEW.md existed; I added the checks it said were not run)
- New files only, LF, no whitespace warnings under `--whitespace=error-all`; register `enabled:false`, `capabilities:[]`; no src/ or playable.json change; inert.
- 10 levemete names re-read from ENpcResident (e.g. 托托諾瓦 1001796, 勞力士 1004417, 卡・拉芙敏 1004736): all equal. 8 quest names (65756, 66229 挑戰理符任務; 66224 枯骨營地理符開放; 65979 石場水車理符開放; 66228, 66232, 65552, 65553) equal the Quest sheet.
- Checker has 357 ok() assertions (counts, name vs layout, inert register); re-run on the scratch apply of the FINAL patch: `OK 357 checks`.

## Hooks / switch
None; no switch. Integrator adds nothing now. Proposed capability names (from register.json, none exist): levemete-menu, leve-accept, leve-director-8001, leve-run, leve-reward. Do NOT add the 16 unlock quests to playable.json / FrontServedCapabilities (Reachable() would mislock skills).

## Playable after integration: 0
Would make playable once capabilities exist: 16 unlock quests (65756, 66223, 66229 Lv10 挑戰理符任務; 13 camp 理符開放: 65757, 66224, 66230, 65979, 66231, 66228, 65980, 66232, 65550, 65552, 65551, 65553, 65554), 53 levemetes, 88 Lv1-15 battle leves. Each needs: GuildLeve window packet (LeveWork[16], allowances), leve director 0x8001 chain (only 0x8003/4/C known), journal triggers (client opcodes unknown), run controller + spawns (no BattleNPC layout in client), reward formula (ExpReward 0 on sampled rows). Live-only questions listed in STATUS.md.

## Checks run
`git apply --check`; scratch apply of FINAL patch; `check_open_levequest.py` OK 357. Not run: .NET, game, server, live client.

## Conflicts with other lanes
- No path collision (`e27-open-levequest` vs `e27-leve` vs `e27-sys-leves`). No quest-id collision in any register.json.
- Topic overlap, not an id clash: `leve` (data-only battle-leves.json/levemetes.json) and `c5-sys-leves` (journal rules in C#; its READY names open-levequest as the single source for unlock quests, levemete placement and Lv1-15 objectives). Integrator note: `leve-0001.patch` contains a test line that reads `work/e27/lanes/open-levequest/stage/data/original-client/e27-open-levequest/arr-battle-leves-lv1-15.json` (a lane-folder path, not a repo path); after integration it must read `data/original-client/e27-open-levequest/arr-battle-leves-lv1-15.json`, or that lane's check fails.
