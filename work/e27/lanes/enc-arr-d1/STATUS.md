# Lane enc-arr-d1 STATUS (2026-12-12, HEAD 4f1717d6)

Scope: 沙斯塔夏溶洞 (cfc 4, terr 1036), 塔姆・塔拉墓園 (cfc 2, 1037), 銅鈴銅山 (cfc 3, 1038), 伊弗利特討伐戰 (cfc 56, 1045). 9 bosses.

## Patch `enc-arr-d1.patch` (7 new files, `git apply --check` OK at repo root; sha256 babcc5ee761e6972b5b0441269ebf4a7e669bfc9ea1aa9cbb4bf782b76b7f0ea)
- `data/original-client/encounters/e28-arr-d1/{cfc4-sastasha,cfc2-tam-tara,cfc3-copperbell,cfc56-ifrit,index}.json`, schema `e28/encounter/1`: territory, trashPacks (legacy packs minus boss points; members with position/level/sense/respawn/HP), bosses (identity, creditBases, helperBases, placement, hp, autoAttack, abilities, adds, timeline, fallbackRotation, win), loot, open[].
- `tools/e28/check_enc_arr_d1.py`, `tests/E28EncArrD1/test_enc_arr_d1.py` (9 tests).
- `build.py`, `mkpatch.py` stay in this lane folder (not in the patch; they read work/ packs).
- The schema is the spawn dataset's (`data/original-client/spawns/encounters/<t>.json`: ambient/points/x_arr.packs; there is no `encounters/` folder in the tree), extended with boss data.

## Evidence
MEASURED (this run, installed TC sheets): BNpcName Column0 of 248 name references (bosses, adds, trash members); Action Name/Cast100ms/CastType/EffectRange of 47 ability rows; BNpcBase Column3 (ModelChara) for credit/helper bases. Bosses: 1204 銳牙夸爾, 1382 麥迪森船長, 1206 海虎牙 鄧恩; 455 虛無魂魔, 73 主宰者 加爾梵斯; 548 憤怒的科托斯, 554 怒水腐液, 101 強腕的居格斯; 1185 伊弗利特.
Legacy tier (unverified for 7.3): all placements and levels (Sapphire 3.3 export), packs (12 m single linkage, implementation_choice).
Community (BossMod 6e74941c, cactbot 9cbe9dd2, Garland cache; Global, not TW-verified): shapes (cone/circle/donut radii), caster symbols, Ifrit timeline (49 entries, actions 453/454/455/456/458), coffer item lists.
INFERRED: Sastasha boss HP (Kawari drop-in via 1036.hp.json: 3828 / 4785 / 5869 for Chopper / Madison / Denn).
web-sourced, to verify: https://www.garlandtools.org/db/doc/instance/en/2/4.json shows Sastasha has 3 coffers (mid 1, mid 2, boss); consistent with the local Garland rows. No HP or fight text there. Gamer Escape not tried (Cloudflare; memory note).
OPEN: HP of every boss outside Sastasha; phase thresholds and enrage for all (the dungeon bosses have no timeline anywhere local: they fall back to 改編 rotation, auto-attack plus abilities on Action recast); death-to-clear trigger; which of several placements is the fight body (Void Soulcounter 3, Ichorous Ire 4; Kottos/Gyges legacy base 107/112 vs BossMod base 14460/14537 disagree, so `baseAgreesWithBossMod=false` there); Ifrit coffer/drop rows (Garland id 56 is another duty, not used); Ifrit phase triggers (cactbot sync texts 0x0A29/0x0A2A, content not read); nail add count/positions (add placement 4126281 at 0,0,0 is a layout stub).

## Ran
- `python -I -B -X utf8 build.py --out stage/...` then checker: `{"issues": [], "checked": {"names": 248, "actions": 47}}`.
- Tests (staging tree via E28_* env): 9 OK. Also re-checked after `git apply` into an empty scratch dir: checker 0 issues.
- Not run: .NET, any server, the game, run-suites, tools/job_audit/check_enemy_names.py (does not read this folder). Nothing seen in the client.
