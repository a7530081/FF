# open-materia lane: 2.0 魔晶石 (unlock quests, 鑲嵌, 精煉度 / 精製)

Result: data + inventory + 2 DISABLED quest candidates + checker. Nothing is registerable (`register: []`): the unlock effect (GeneralAction grant) and the meld / extract wire are not served anywhere. Nothing was run in the client or a server.

## Files (patch `open-materia-0001.patch`: 12 NEW files under `data/original-client/e27-open-materia/`; `git apply --check` from repo root: OK, rc 0)
- `build_open_materia.py` (read-only on TC sheets via tools/job_audit/local_excel.py + data/story + npcs; `--out` default = its own folder; env REPO_ROOT, TC_EXD), `check_open_materia.py` (43 checks, OK), `register.json` (empty register + `held` reasons).
- `materia-table.json`: Materia sheet, 33 non-empty rows, grade items with TC names, values, BaseParam names (e.g. row 7 信力 / BaseParam 6 信仰, 12 grades 壹..拾貳, values 1,2,3,4,6,16,8,24,12,36,18,54).
- `meld-rate-tables.json`: MateriaGrade (12 rows) / MateriaJoinRate (10) / MateriaJoinRateGatherCraft (10) / MateriaParam (33) raw columns; cross-checks: MateriaGrade cols 2..9 == JoinRate rows 0..9 and JoinRate == GatherCraft (both true).
- `item-materia-slots.json`: Item source col 86 (MateriaSlotCount) and bool col 87, item ids grouped (17,624 items; slot histogram 0:31791 1:4454 2:12191 3:165 4:16 5:584).
- `general-actions.json`, `addon-texts.json` (141 TC UI strings), `unlock-quests.json`, `npc-services.json`, `candidates/66174.json`, `candidates/66999.json`.
- Switches: none. No code reads the folder; the candidates carry `enabled:false, registered:false, live:false`.

## What the original requires (MEASURED: TC Quest sheet via data/story/quests, decoded Lua data/story/scenes, npcs/<territory>.json)
| id | TC name | Lv / class | issuer -> target | previous | grants |
|---|---|---|---|---|---|
| 65808 | 生命、魔晶石，萬物的答案 (MSQ) | 19 all | 敏菲利亞 1005116 @212 -> same; deliver 敏菲利亞的短劍 to 繆塔米克斯 1001425 @141, return 鑲有魔晶石的短劍 | 66110 | gil 215, 武器箱（18～21級）; journal: 學習魔晶石鑲嵌 (already in playable.json, hand-over) |
| 66174 | 情感培育之力 | 19 所有職業 | 斯維因布魯斯 1001426 @141 (123.3,31.0,-384.9), accept+report | none | 1級黑暗物質 x3, GeneralAction 14 精製魔晶石 (+ UNLOCK_IMAGE_MATERIA 246, HOW_TO_01 97) |
| 66175 | 情感傳遞之力 | 19 能工巧匠 (cat 33) | 芙・霍芭絲 1001427 @141, accept+report | 66174 | GeneralAction 12 鑲嵌魔晶石 (UNLOCK_IMAGE_MATERIA_EQUIP 247, HOW_TO_01 98) |
| 66176 | 禁忌鑲嵌 | 25 所有職業 | 繆塔米克斯 1001425 @141; todo 0 "在繆塔米克斯附近鑲嵌魔晶石到裝備上" (pseudo listener 5010000, uint8A 19, area Level row 4333204 radius 202), todo 1 report | 66175 | gil 5157, GeneralAction 13 鑲嵌魔晶石II (UNLOCK_IMAGE_MATERIA_FORBIDDEN 248, HOW_TO_01 99) |
| 66999 | 情感凝聚之力 | 19 所有職業 | 酷酷薩姆 1001428 @141 -> 繆塔米克斯 | 65808 | gil 227, UNLOCK_MATERIA_TRANSMUTATION 211 (screen image only) |
Out of lane (pointers): 65688 情感化解之力 (分解 GA 5), 66998 天球的光芒, 65897 大器晚成, 67633 生命、精選，另一個答案.
NPC services (npc-services.json): 魔晶石師傅 x3 (1017620 @129, 1017621 @131, 1017619 @133; SwitchTalk 2032029 default 593356, after 66174 593357; CustomTalk 721253 `CmnDefMateriaMeld_00357`); 繆塔米克斯 (DefaultTalk 590483, CustomTalk 721070 `CmnDefMateriaSlot_00174`, 721071 `CmnDefMateriaSlotTalk_00175`, 720980 `RegWilMaterialize_00084`); 酷酷薩姆 (CustomTalk 720981 `RegWilMateriaCatalysts_00085`, 721172 `RegWilReduce_00276`).
Terms (Addon, verbatim): 精煉度 = spiritbond; 精煉度 100% is needed for 精製魔晶石 and it returns to 1% afterwards (Addon 398, 4410, 4415); meld uses 鑲嵌成功率 / 鑲嵌觸媒 / 鑲嵌費, 禁忌鑲嵌 failure loses the materia (4479, 4480), melding needs 能工巧匠 (4454), 受魔晶石孔數量所限 (4455).
Sheets involved: Quest, GeneralAction, Materia, MateriaGrade, MateriaJoinRate, MateriaJoinRateGatherCraft, MateriaParam, Item (cols 85-87), BaseParam, Addon, ENpcResident / CustomTalk / SwitchTalk.

## What the server already has (MEASURED by grep)
- Quest engine for plain accept+report quests (65808 served via hand-over only with OF_QUEST_ALLOW_HANDOVER=1); `ClientQuests.FrontServedCapabilities` = guild-join, scene-zone-move, hand-over, cutscene.
- Unlock-link mask in PlayerSetup (zone_c.py:150-156, links 1 and 4 only) and ACS 41 `{link,1}` (bridge_front.py:1246, used only for MountSpeed and dive); HowTo-seen bits (zone_c.py:143).
- `inventory_packets.item_info` already carries materia u16[5], grades u8[5], spiritbond u16 (inventory_packets.py:117-127; layout MEASURED-STATIC, encoding of the materia ids INFERRED, never tested live).
- SwitchTalk plays scene 0 as a plain talk (event_flow.py:118-137, INFERRED). CustomTalk is in SCENE_UNSAFE_KINDS (not traced). docs/original-client-features.md:146 lists "Materia meld / extract" as UNTESTED, "RequestMateriaMeld" a community name.
- Nothing for: GeneralAction grants, melding, extraction, spiritbond accrual, catalysts, crafter classes. `data/original-client/opcodes-tc-7.3.json` has no materia/meld entry (grep 0).

## Exact gap list (capability / packet missing)
1. general-action-unlock: the reward scene of 66174/66175/66176 calls `LearningAction(ACTION_KIND_GENERAL, LOC_GENERAL_ACTION)`, `ScreenImage(UNLOCK_IMAGE_*)`, `HowTo(HOW_TO_01)`; no server code grants GeneralAction 12/13/14 (candidate UnlockLink 11/12/13) or answers these. Whether the server must send ACS 41 or the client sets it itself is OPEN. Today a finished 66174 would unlock nothing.
2. No playable.json / definitions entry and no `scenes/<id>.json` for 66174, 66175, 66176, 66999 (they are outside the 521 ARR-typed list); candidates cover 66174 and 66999 only.
3. 66175 (and so 66176) need a crafter (ClassJobCategory 33); no crafter class exists in the rules.
4. Meld / extract / catalyst windows: request and result packets unmeasured; CustomTalk 721253/721070/720980/720981 scene flow untraced; no item model for melded materia, 精煉度, 鑲嵌費, catalyst items.
5. 66176 listener 5010000 needs a "meld performed" event from the server.

## Evidence labels
- MEASURED: all table values (sheet col / row), NPC placements, quest fields, Addon texts, GA rows (checker re-derives them).
- INFERRED: Item col 87 = IsAdvancedMeldingPermitted (type layout only; slots=5 items all have col87=0); GeneralAction col 4 = UnlockLink (傳送 4 / 返回 1 equal the Action rows' UnlockLink, so 12/13/14 -> 11/12/13 is by analogy); join-rate columns = 4 normal + 4 HQ rates; Item[g] pairs with Value[g]; scene numbers of the candidates (decoded Lua order).
- OPEN: Item 6938 (materia row 27 grade 2) is an empty row (no TC name); Item col 85 meaning (13 values); which MateriaJoinRate row belongs to which grade (12 grade rows vs 10 rate rows); spiritbond accrual rate; extraction result formula; 鑲嵌費; catalyst items; meaning of UNLOCK_MATERIA_TRANSMUTATION 211 and `RegWilReduce`; the TC term mapping of "精煉" beyond 精煉度.
- No external web source was used (all local; the 7.3 numbers themselves are the sheet values).

## Ran / could not run
Ran: build_open_materia.py (reads TC EXD read-only), check_open_materia.py against the real repo data (OK 43 checks), `git apply --check` from the repo root. Not run: .NET, game, any server, live client, tests of the front.
Live questions: does finishing 66174 unlock 精製魔晶石 without any server packet; what the 魔晶石師傅 CustomTalk 721253 opens; whether the server must send the meld result (ItemInfo materia fields) and which ClientTrigger carries the request.
