# class-ARC FINAL (弓術士 Lv5-30 class quests)

Verdict: **ready-data-only** (inert evidence register + checker; 0 quests become playable)

Codex version: none exists (work/codex/takeover2/class-ARC absent). Codex starter/advance ARC rows compared by the checker: 0 differences.

Review (REVIEW.md was missing; done here): patch = 5 NEW files only, no hooks, no switch; nothing loads register.json; no network/subprocess; names from sheets. Independent spot-check vs installed TC Quest sheet: 7 quest names (雙眼與單弓, 蕾伊・阿里亞珀的弓術訓練 x2 (65603/65670), 西爾瓦爾的弓術訓練, 射向黑暗之箭, 霧中的歧路, 毫無迷惘的眼瞳) all equal; the checker additionally verifies NPC, EObj and kill BNpcName rows. Tests assert real values (9 cases).

Patch: FINAL/class-ARC.patch (sha256 27c2cfb2467e241db06e840f05d6876a9cc2b07e99eff242db5f769d98b9cc23), unchanged from the lane's patch; re-verified against HEAD f61df076.
Files added: data/original-client/quests/e27-class-ARC/register.json; tools/e27-class-arc/{_common,build_register,check_class_arc,test_check_class_arc}.py
Hooks: none. Switch: none.

Playable after integration: **0**. All 7 quest records (65582, 65603/65670, 65604, 65606, 65607, 65612) blocked.
Capabilities needed: every quest needs eobj-interact (弓術用的靶子 skill-hit counter x6 Action 97, or wait-at-location / search objects) AND the EObj placements, of which 0 exist locally (npcs datasets hold none; Level rows type 51/45 only); 65604, 65606, 65607, 65612 additionally quest-battle (QB 6, 5, 4, 2/3). Kill steps (奧猴, 小食腐獸, 樹生蛞蝓, 兀鷲) are servable from legacy spawn groups (name binding INFERRED until a live check_enemy_names). Live questions 1-3 in STATUS.md.

Checks run (scratch, E27_ARC_ROOT = main tree read-only): `git apply --check` from repo root OK; real apply into empty scratch OK; check_class_arc.py `issues=0 notes=16 sheetChecked=True`, Codex diffs 0; test_check_class_arc.py 9/9 OK.

Conflicts with other lanes: none found (grep of all lanes' register.json/STATUS for these 7 quest ids: only gap-order-1 lists 65582 and 65606 and gap-order-4 lists 65582/65603/65612 as closed records in their own folders e27-gap-order-1 / e27-gap-order-4). Register each id from one lane only, after capability exists.
