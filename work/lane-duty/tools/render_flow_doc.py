"""Render work/lane-duty/duty-flow.md (hand text + the generated flow table of CFC 4). Run: python -B work/lane-duty/tools/render_flow_doc.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")
BASE = Path("D:/Download/remake/work/lane-duty")
sys.path.insert(0, str(BASE / "changed/work/original-client-run"))
import duty_flow as df  # noqa: E402

D = {c: df.load_duty(c, str(BASE / "changed/data/original-client/duties")) for c in (4, 2, 3, 56, 66)}
steps = df.build_flow(D[4])
rows = []
for s in steps:
    rows.append("| %s | %s | %s | %s | %s | %s |" % (s.phase, s.direction, s.name, ("%s" % s.opcode) if s.opcode else "-", s.status, s.tier))
tbl = "\n".join(rows)

counts = []
for c in (4, 2, 3, 56, 66):
    d = D[c]; k = d["counts"]
    counts.append("| %s (CFC %d) | %d | %d / %d | %d | %d | %d matched + %d layout-only / %d tables | %d | %d | %d (%d) |" % (
        d["duty"]["tcName"], c, d["duty"]["totalPlayers"], k["monsterGroups"], k["monsterPoints"], k["rooms"], k["eventObjects"], k["coffersMatchedToObservation"], k["coffersLayoutOnly"], k["observedLootTables"], k["popRanges"], k["bosses"], k["bossMechanics"], k["legacyOnlyUnverifiedGroups"]))
ctab = "\n".join(counts)

def texts(c):
    return "<br>".join("%d: %s" % (t["id"], t["text"].replace("\n", " ")) for t in D[c]["text"]["instanceContentTextData"])

md = f"""# Instanced duty flow (client-visible), lane-duty

Status: ENGINEERING CHECKS ONLY. Nothing here was run in the original client. Offline preparation; the live tree is untouched.
Labels: **documented** = opcode and layout recorded in the repo docs (MEASURED from the TC exe, or a repo builder exists); **reference** = only a community name or number is recorded (Kawari/Sapphire/ClientStructs; never official); **rules** = not a packet but a rules-host decision (implementation_choice or INFERRED sheet reading; 7 steps, excluded from the packet tally); **unknown** = nothing local backs it, listed on the measurement list (M1-M10), no layout is guessed.
Project differences from retail (AGENTS.md amendments, `implementation_choice`): the queue pops immediately, the party is filled with recruited AI members, no human multiplayer, coffers are awarded directly.
Specification in code: `changed/work/original-client-run/duty_flow.py` (`build_flow(duty)` returns the table below with payloads where documented; 44 checks in `test_duty_flow.py`).

## 1. What the repo documents (the only packet facts used)

| Fact | Where | Used for |
|---|---|---|
| PrepareZoning 474 (16 B) and InitZone 916 (112 B): territory @2, **instance u16 @4 only when flags & 0x80**, **CFC u16 @6**, PopRange @0xc, weather @0x10, flags @0x12 (0x80 instanced) | docs/original-client-travel-packets.md 3 (MEASURED 0x81fdf0) | zone into the instance and back (flags without 0x80) |
| Client answers 866 + 499 and CT 201; ACS 200 ZoneIn after it | same doc (MEASURED sender/handler; ZoneIn values REFERENCE) | load handshake |
| ObjectSpawn 786 (64 B): index, kind @1, targetable, hidden, base id @4, entity @8, layout id @0xc, event id @0x10, owner @0x14, gimmick @0x18, radius @0x1c, rotation u16 @0x22, **event state u8 @0x26**, args @0x2c/0x30, position @0x34 | docs/original-client-event-packets.md 2 (MEASURED reads) | doors, switches, coffers, exit object |
| ObjectKind numbers (Treasure 4, AreaObject 0xB) | same doc (REFERENCE enum; the 0xB branch is MEASURED) | coffer spawn kind (reference only) |
| PartyList 136: 8 entries of 456 B (+ header party id/leader/count) | docs/original-client-e3.md (MEASURED 0xa83a80); builder `e3_exp.p_party_list` | party rows for 4 or 8 members |
| Duty helpers: ACS 276 (slot 0..6, HasHelpers, DataId) and ACS 257 (Buddy index, entity); **7 helper slots**; ally subkind 9 predicates need an **instanced-duty director (type 0x8003)** | e3 doc (MEASURED handlers; party-row display UNPROVEN) | AI members as party |
| CFNotify opcode 388 (TW verified name); payload layout NOT documented | opcodes-tc-7.3.json, features.md | duty-ready prompt (reference) |
| UpdatePositionInstance 603 (40 B, likely), client position in instances | e3 doc (INFERRED) | movement in the instance |
| SystemLogMessage 488, ItemInfo/UpdateInventorySlot/CurrencyCrystalInfo for loot | inventory docs, items lane | coffer award |
| Duty Support window: ClientTrigger 2653/2654 (community names), availability list packet (Kawari `duty_support_information`, TC opcode unknown) | features.md, route.md | register (reference) |
| Sheet data (read): CFC, InstanceContent (TimeLimit 90 min dungeons / 60 min trials, WinBGM 18, BGM), InstanceContentTextData rows, ContentMemberType, DawnContent rows, EObj/EObjName, Treasure markers, TC Action rows | catalogue + this lane's data | content of each step |

Everything else (Duty Finder window requests, director init/vars/timer/objective packets, EObj state change, duty-complete banner, coffer open/loot window, leave command, alliance list, wipe) has **no local source**: it is `unknown` below and on the measurement list.

## 2. The sequence (generated from `build_flow(cfc 4)`; other duties differ only in data)

Columns: phase, direction (S2C server to client, C2S client to server, rules = rules-host decision, no packet), step, opcode, status, tier.

| phase | dir | step | opcode | status | tier |
|---|---|---|---|---|---|
{tbl}

Order and reasons:

1. **Unlock.** The MSQ quest named in the catalogue (`INSTANCEDUNGEON0` parameter, meaning INFERRED) makes the duty selectable; `ContentFinderCondition.UnlockQuest` is empty for all five duties. Where the client keeps the unlocked bit is unknown (M9).
2. **Register.** Duty Finder or Duty Support request (unknown opcodes, M1). In this project the rules host answers at once (no wait) and decides the party. CFC 66 has no DawnContent row, so the client's Duty Support window cannot list it; its entry path must be the Duty Finder (or an NPC event) with server-side recruitment.
3. **Commence.** CFNotify 388 (name verified, layout unknown, M2). Fallback if the client shows no prompt: zone at once.
4. **Recruit.** 4 players: 1 tank, 1 healer, 2 damage (sheet T1/H1/M1/R1 per party); 8: 2/2/4 (sheet T2/H2/M2/R2); 24: three parties of 8 (sheet T1/H2/M3/R2 per party). Members are present only for the duty. 7 helper slots (ACS 276) and one PartyList cover 8 members; 24 needs alliance list packets that are not recorded (M8).
5. **Zone.** PrepareZoning + InitZone with flags 0x80, instance id (implementation_choice: counter starting at 1), CFC id. The arrival PopRange is unknown; the position used by `duty_flow` is the INFERRED entrance marker of each data file (`entrance`: the instance-content `LGBEventRange` EventRange marker, which sits beside the shortcut object and about 900 m from the exit object; EObj 2000182 for the trials); all PopRange candidates stay in `layout.popRanges`; M4). Time limit has no InitZone field in the doc.
6. **Director.** Everything here is unknown (M3). Known inputs: time limit (sheet), the four linked InstanceContentTextData ids and the whole text range between them (TC text, verbatim, listed in section 3), `ContentDirectorManagedSG` / `ContentTodo` / `ContentDirectorBattleTalk` rows (raw values stored; only CFC 66 has ManagedSG rows). Until a director object exists, the e3 predicates for ally subkind 9 may refuse heals/targeting (documented risk).
7. **Rooms.** Monsters through NpcSpawn 198 by BNpcName row (data `monsterGroups`); doors/switches as ObjectSpawn with named EObjs; state change packet unknown (M5). Retail room gating is not recorded: implementation_choice = server proximity trigger on the room box.
8. **Boss.** Combat packets are documented. The arena lock and boss lines are director behaviour (unknown). Boss defeat is ActorControl category 6 plus despawn (documented).
9. **Clear.** Banner and win music (sheet WinBGM 18 for all five; banner packet unknown, M3). The exit object (EObj 2000139, TC name 退出點) is in the layouts.
10. **Coffers.** Treasure markers exist in the layouts (treasure row = `NonpopInitZone`, INFERRED; matched to AkuTrack Treasure rows by position: 7 + 7 + 7 + 0 + 1; the remaining markers (Sastasha 96/97, Tam-Tara 13/14, three in Copperbell, Thornmarch row 299, both Ifrit rows) are layout-only: they may belong to the sibling territory that shares the bg, or to an inactive layer set, so do not spawn them without a further check). ObjectSpawn kind 4 is a reference number; open and loot packets are unknown (M6). Single player: direct award (implementation_choice), pool = observed loot tables (community observation, item ids only, not drop rates).
11. **Leave.** Exit EObj interaction is a generic event (documented machinery); the confirm dialog rows are TC text rows 1-4 ("要離開〔…〕嗎？", "單獨離開", "全體離開", "取消"); the answer opcode and the Leave Duty command are unknown (M7). Retail leaves automatically after a timeout (not in any local source).
12. **Return.** PrepareZoning + InitZone to the saved launch location, flags without 0x80 (documented). The existing `FieldWorld.QuestBattle` `Launch` field is the model for the saved location.
13. **Reward.** First clear and rewards are rules events (sheet columns INFERRED: clear exp/gil, boss exp). Visible parts use the existing exp/gil/item packets.
14. **Failure.** Wipe: reset the encounter and revive members at the room entrance (implementation_choice; no local source for retail wipe or restart behaviour). Timeout: unknown packet (M10).

## 3. The five duties (data files `changed/data/original-client/duties/cfc-N.json`, names verbatim from TC sheets)

Choice of duties: the first three MSQ dungeons by main-scenario order (catalogue `msq.json` order 78, 80, 82), the first 4-player trial (order 92), the first 8-player MSQ trial (order 225; the 8-player Hard primals come only at Lv50 later in the chain). Note the TC sheet marks 伊弗利特討伐戰 as a 4-player duty (ContentMemberType row 2).

| Duty | Players | Groups / points | Rooms | EObjs | Coffer markers: matched to an observation + layout-only / observed loot tables | PopRanges | Bosses (BossMod mechanics) | Legacy-only unverified groups |
|---|---|---|---|---|---|---|---|---|
{ctab}

Placement evidence tiers (kept separate per AGENTS.md): placement = Sapphire 3.3 legacy export (`legacy_layout_candidate`) cross-checked against AkuTrack observed names/bases per territory; model = BNpcBase, shown per group and not joined to ModelChara here; EObj/coffer/PopRange/exit = client LGB markers (`client_layout`); AkuTrack rows are observation tier.
Copperbell (CFC 3): the legacy 3.3 bases of the bosses differ from the observed ones (Kottos legacy 107 vs observed 14460, Ichorous Ire 948-951 vs 14448 with 怒水露滴 14449, Gyges 112 vs 14537; base 9020 is a helper actor). 6 legacy groups whose names were never observed in territory 1038 (居格斯的隨從, 岩壁, 淬火魔石精, 烈火彈怪, 爆破榴彈怪, 篩石魔石精) are marked legacy-only and must not be placed without a check.
Thornmarch Hard (CFC 66): no encounter file, no baked scene cache; `planmap.lgb` of f1fa (read from the nj4h96 scenes JSON) has an empty BattleNPC layer, 1 map range, 2 treasure markers (rows 228 and 299), 2 EObjs (exit and an unnamed 2000182). The king and seven courtiers are known only from observed BattleNpc names (base 14620-14627). Placement is a gap.

### InstanceContentTextData (TC text, verbatim; first line = linked objective/boss ids; the linked ids are INFERRED labels)
- 天然要害沙斯塔夏溶洞: {texts(4)}
- 地下靈殿塔姆・塔拉墓園: {texts(2)}
- 封鎖坑道銅鈴銅山: {texts(3)}
- 伊弗利特討伐戰: {texts(56)}
- 善王莫古爾・莫古XII世殲滅戰: {texts(66)}

For the trials the linked "objective" ids are boss speech lines, not objectives (Ifrit 2600-2605, Thornmarch 33800-33809).

### Puzzle and door objects with TC names (sheet-read names, layout positions in the data files)
- Sastasha: 藍珊瑚 / 紅珊瑚 / 綠珊瑚 (2000213-2000215), 隱藏開關 (2000216), 暗門 (2000217), 沾有血污的筆記 (2000212, 2001548, 2001549), 舷梯門, 船長室的門, 海人門, 處罰室的門, keys 船長室的鑰匙 / 海人門的鑰匙 / 處罰室的鑰匙, 奇怪的漣漪 x4. The objective texts 打開珊瑚機關 / 開放暗門 / 尋找海盜船長 / 獲得海人門的鑰匙 describe the order. BossMod names the same EObjs (BloodyMemo, CoralFormation, InconspicuousSwitch); the puzzle logic itself has no source (none).
- Tam-Tara: 邪教念珠 (2000057), 邪教寶珠 x4, 封印結界 (2000060); objectives 獲得邪教念珠 / 破壞邪教寶珠 / 解除封印結界.
- Copperbell: 6星司火藥 x7, 爆破裝置 x3, 引爆點 x3, 新型爆破裝置, 小鑰匙 x2, 被封住的門 x2, 升降機的操作杆 x9; objectives 6星司火藥 / 清除B4區坑道的落石 / 清除E1區再開發坑道的落石 / 到達E2區再開發坑道.
- Ifrit: 退出點, 傳輸乙太 (2007454; an aether transfer object, use unknown).
- All: 捷徑 (shortcut, 2000700 / 2011343) exist in the three dungeons; its checkpoint behaviour is unknown.

## 4. Boss mechanics: with and without a source

See `bosses.md` (generated). Summary: for the 11 BossMod modules of these duties there are 86 action-to-caster rows (BossMod, community, Global commit 6e74941cb3, unverified for TW); the TC Action sheet confirms each action row (verbatim name, cast, recast, range, omen; the BossMod comments agree with the TC cast times on every row spot-checked: Hydroball 3.5 s, Charged Whisker 3.0 s, Mind Blast 5.0 s). **No source exists** for phase thresholds, order and timing of actions, target selection, add counts, enrage, or the retail script: these are `none`. Bosses without any module (奧克塔韋爾, 衛月祭司 in Tam-Tara) have no mechanic table. A minimal 改編 script per boss is proposed in each data file (`bosses[].adaptedScript`), labelled as adapted, with its inputs and the choices that are implementation_choice.

## 5. Measurement list (nothing below may be guessed)

""" + "\n".join("- **%s** %s. How: %s." % m for m in df.MEASUREMENT_LIST) + """
- **M11** Whether layout EObjs (doors, switches, coffers) are created by the client without a server ObjectSpawn (events U1) - decides whether 786 is sent for them at all.
- **M12** Whether the duty director must exist before the party rows (ACS 276/257, PartyList 136) show NPC members.
- **M13** Which TerritoryType/InstanceContent column makes the client treat an instance as a duty (InitZone 0x80 alone, or also a director).

## 6. Gaps recorded

- No per-monster AI, timeline or phase source exists locally (evidence pack: BossMod gives actions and shapes only; ACT evidence covers none of these territories).
- Arrival point, door/wall states, line-of-death, checkpoints, leave timer, wipe handling: unknown.
- Item names of the coffer pools are not joined (item ids only); coffer pools are observed candidates, not drop rates.
- Rooms are named by encounter layer names; TC place names are attached where a MapRange box contains the room centroid (INFERRED box semantics): only 2 of 6 Sastasha rooms and 1 of 4 Tam-Tara rooms got one.
- Thornmarch Hard placements; `ContentTodo`/`BattleTalk` rows are empty for these duties.
- `tools/job_audit/check_enemy_names.py` was not run (it checks the live generated sources; run it after the data is merged and the runtime builder uses these files).
"""
(BASE / "duty-flow.md").write_text(md, encoding="utf8")
print("ok", len(md))
