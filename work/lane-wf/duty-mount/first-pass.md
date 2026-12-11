# duty-mount: first pass (unverified)

# Duty completion and mount actions: static analysis (2026-12-08, nothing run live)

Scope: exe copy `D:/Download/remake/work/original-client-run/game/ffxiv_dx11.exe` (image base 0x140000000), installed TC sheets, local Kawari / ClientStructs copies. No launch, input or network.
Labels: MS = measured statically (exe RVA or sheet row); REF = reference source, unverified for this build; INF = inferred; UNK = unknown.
Scratch (scripts, disassembly dumps, RVA index): `D:/Download/remake/work/lane-wf/duty-mount/` — start with `key_rvas.txt`; mount data in `mounts_with_actions.json`.

## Corrections to earlier lanes
- **0x40000003 is a screen fade, not a "UI event 0x5a".** 0x5a is a frame count passed to UIModule vfunc 0x490 (0x7529d0 → 0xe7f00, which divides by the frame rate) (MS for the call and division; "fade" is INF).
- **940 OpenTreasure +0/+4/+8 are not xyz.** They are three floats stored to Treasure+0x1a4/+0x1a8/+0x1ac (MS 0xa84b90 → 0x1633ef0). REF ClientStructs names: CountdownTime, CountdownStartTime, ClaimTime.
- **926 TreasureFadeOut identifies the chest by the segment source actor, not the payload** (MS: dispatch case 0x17c2947 passes r14d to 0xa84e40).
- **240 CreateTreasure only reads the item count and item ids when +0x28 has bit 0x4** (MS 0xa849c7).
- **AC 130 / AC 131 parameters are now MS:** p1 = InstanceContent row id, flag = (p2 == 1) (cases 0xa7d52c / 0xa7d55a → 0x18930a0 / 0x1892bb0; id ranges 1.., 10001.., 20001.., 30001.., 40001..).
- **Base InstanceContentDirector vtable is 0x21c7de8** (installed by ctor 0x1896480 at 0x189649c). In it, vfuncs 0xba8 / 0xbb0 / 0xbc0 are empty (`ret`) (MS). Which concrete subclass the 0x8003 factory builds for a type-2 dungeon is UNK; about 250 vtables carry 0x1895300, so subclass overrides are not excluded.

## Topic A — duty flow

### A1. Why the name in 「…」任務開始 is empty
- **Message id (MS).** The line is LogMessage 1531, raw `「<string(gstr 0x39)>」任務開始。`. The id is not hard-coded: the ICD copies the InstanceContent row (0xa8 bytes) to director+0xd88 (0x18949d5), then reads sheet index 0x90 (InstanceContentType) row = InstanceContent+0x9e into director+0xe30 (0x1894a4a). TC InstanceContentType column 0 is 1531 for types 1–7, 9–13, 17, 19, 20 and 7100 for type 8. The commence branch shows it at 0x189538a → 0xb58670.
- **Name parameter.** gstr 0x39 is global text parameter index 0x37 (55), "Content Name" (REF ClientStructs MacroDecoder list; the index arithmetic `add r8, 0x37` is MS). It is written in exactly three places (MS):
  1. ContentDirector ctor tail 0xb5b40c–0xb5b508,
  2. Director::SetTitle 0xb55ad0,
  3. the Director dtor 0xb55530 (clears it).
- **What the ctor does (MS).** It reads the current ContentFinderCondition id from global 0x29113d4 (GameMain 0x290d328 + 0x40ac), loads sheet 0x1dc (ContentFinderCondition), copies 0x7c bytes to director+0x4d0, and copies the row name into director+0x358. It then sets the global parameter **only if `[LocalPlayer 0x2918af0]+0xf4 == *(director+0x338)`**, i.e. the local player's EventId equals the director's handler id (EventId is the REF name for GameObject+0xF4).
- **CFC id source (MS).** InitZone handler 0x81fdf0 passes word +6 to 0x5d2a50, which stores it at 0x5d2a96 unconditionally (not gated by flag 0x80).
- **The CFC id was present in the failing run (MS, log).** `D:/Download/remake/work/e16/live/e19d-xdir-1796697588.out` line 34: InitZone bytes `00000c0401000400…0200 8000` = territory 1036, instance 1, CFC 4, flags 0x80. CFC row 4 name = 天然要害沙斯塔夏溶洞.
- **So the empty name is the EventId condition (INF from the MS facts).** In InitDirector 0xb49810 the factory call (0xb49937, runs the ctor) comes first and SetEventId(local player, handler) (0x855f30 at 0xb49982) comes after. Unless the player already carries the handler id, the ctor skips the name.
- **Who else writes object+0xf4 (MS, callers of 0x855f30):**
  - character spawn apply 0x8899cc: reads common-spawn +0x40. `zone_c.p_player_spawn` writes 0 there.
  - ActorControl category 105 (case 0xa7bfba): SetEventId(source actor, p1).
  - ObjectSpawn 0xa84777; CreateTreasure +0x20 (0xa849af); TerminateDirector 0xb6a389.

### A1b. Duty timer
- **Timer state (MS).** 0x40000001 calls 0xb58d10(this, p1, 1): director+0xd48 = p1 seconds + a constant, flags +0xd84 |= 4 and bit 3. Max time = vfunc 0xa20 = word[director+0xe0c] × 60 = InstanceContent+0x84 (TimeLimitmin; row 1 = 90).
- **Rest of the commence branch (MS):**
  - ScreenImage via table 0x21c8aa0[idx × 0x15 + type]: type 2 gives rows 3 / 4 / 5 / 102 for idx 0 / 1 / 2 / 3. Row 3 = image 120021 with jingle 8 (the 「開始！」 banner).
  - UIModule vfunc 0x3d0 event 0x16 {2, p1} → two agents (AgentModule+0x468 gets state byte 2; +0x9c8).
  - The banner and message block is skipped when CFC+0x76 bit0 is set (director+0x546); CFC 4 has it clear.
- **Which addon draws the timer: UNK.** The screenshot `D:/Download/remake/evidence/original-client/e19d-xdir-090.png` shows only a collapsed 「任務情報」 header. Whether the timer needs objective text / DirectorVars or just an expanded list is not determined (INF: it sits in that list).

### A2. 0x40000002 vs 0x40000003
Argument mapping (INF, consistent with 0xb6a8e0): ACS 109 {handler, category, a1, a2, a3, a4} → handler(this, cat, a1 = r8d, a2 = r9d, a3 = [rsp+0x70], a4 = [rsp+0x78]).

| Category | What the handler does | Label |
|---|---|---|
| 0x40000002 (0x1895449) | Stops the timer (0x1896f30). Shows ScreenImage idx 1 (type 2 → row 4, image 120022, jingle −1) unless InstanceContent+0xa7 bit1 is set (row 1: clear). If a1 ≠ 0, calls BGM setter 0xb57c90(a1) — the same setter the 0x80000001 SetBGM path uses (0xb5b8d4). Then vfunc 0xbb0(a2), empty in the base vtable. | MS |
| 0x40000003 (0x1895490) | Stops the timer. If a1 == 1: UIModule vfunc 0x490 (0, 0x5a, 1) and director timer slot 3 for 3000 ms. No banner, no BGM. | MS; "fade" INF; what slot 3 fires UNK |
| 0x40000005 (0x1895517) | Clears timer-running bit, resets member state (0xb583b0). If director word +0x78 is 0xFFFF or 6: vfunc 0x490 (2, 0x3c, 1); otherwise sets [this+0x18]+0x15b = 1. | MS; branch meaning UNK |
| 0x40000006 (0x18955a3) | **Sets the timer to a1 seconds**, shows ScreenImage idx 3 (row 102, image 120024, jingle 8), stores a2 → +0x1fc0 and a3 byte → +0x1fde, UI event 0x16 {3, a1}. | MS |
| 0x40000004 | Sets the timer to a1 without a banner. | MS |
| 0x4000000f | Sets the timer to a1 (not running), vfunc 0xbc0, slot 5 for 3000 ms. | MS |

- **So the clear banner and music come from 0x40000002 with a1 = BGM.** ScreenImage 4 has no jingle, so the fanfare must be the BGM argument. InstanceContent row 1 +0x88 = 18 = `music/ffxiv/BGM_System_WinLoop.scd` (MS sheet); `cfc-4.json` WinBGM is also 18.
- Other categories were read only at first-block level (0x40000007–0x40000014; dump `f_1895300.asm`).

### A3. Treasure coffer
**240 CreateTreasure, 112 B (MS 0xa84920 unless noted):**

| Offset | Use |
|---|---|
| +0 | Treasure base row |
| +4 | entity id |
| +8 | layout id |
| +0xc | u16 rotation |
| +0xe | spawn index |
| +0xf | item count (read only with +0x28 bit 0x4) |
| +0x10 | event state (0x855fc0) |
| +0x11 | kind → obj+0x200 |
| +0x12 | → 0x856040 (visibility, INF) |
| +0x14 | → obj+0x1a4 |
| +0x18 | f32 → 0x1633cd0 |
| +0x1c | → obj+0x1ac |
| +0x20 | handler id → SetEventId |
| +0x24 | → obj+0x204 |
| +0x28 | flags: bit0 not targetable; bit1 → obj+0x9c bit 0x20; bit2 items present; bit3 → +0x1fc \| 0x20; bit4 → +0x1fc \| 0x40 |
| +0x2a / 2c / 2e | u16 packed position |
| +0x30… | u32 item ids × count |

- **940 OpenTreasure, 24 B (MS):** +0x10 = entity (lookup 0xa3a2f0); +0 / +4 / +8 floats → obj+0x1a4/+0x1a8/+0x1ac. First time: flag bit0 set, open routine 0x1633590, state = 1.
- **926 TreasureFadeOut, 8 B (MS):** chest = segment source actor; sets flag 2 and state ≥ 3. Payload is not consulted.
- **334 (0xa84e70 → 0xa3c790, loot manager 0xa3xxxx):** reads +0 u32 (slot key, compared with 0xE0000000), +4 u8, +8 u32, +0xc u32, +0x10 u16, +0x14 f32, +0x18 f32, +0x1c u8, +0x20 u32 (MS reads). Field meanings and the rest of the layout are UNK. 338 / 696 / 307 / 970 were not decoded.
- **Client open request (MS):** client opcode **383 (0x17f)**, payload +0 u32 = Treasure object +0x78 (entity id, REF name). Sent by 0xa3a3c0 from the treasure interact path 0x1633a9d when in range; the object then gets flag 0x10. A second sender 0xa3ba70 takes the id in edx. REF Kawari: OpenTreasure {entity_id, pad 4}.

### A4. Leave duty
- **CT 819 (0x333) from 0xb570e0, p1 = u8 (MS).** Five callers pass 0: 0xa1002b, 0xbdfbbe, 0x1674ae3, 0x1909afd, 0xbe1007. 0xa2a617 passes a variable byte (meaning UNK).
- 0xa1002b is case 10 of the yes/no dialog switch in 0xa0fee0, the same function that sends CT 200 {8}, CT 205 and CT 0x89c for other kinds (MS). That dialog kind 10 is a leave request is INF.
- **AC 101 TerminateDirector (MS 0xb6a270):** p1 = handler id; finds the director, calls vfunc 0x860(0), removes it, and resets the local player's EventId when it equals the handler.

### A5. Wipe / restart
See the A2 table: 0x40000005, then 0x40000006 with a1 = seconds to show.

### A6. What the code does today (read from source)
`D:/Download/remake/work/original-client-run/duty_flow.py` is a stale spec; the live path is `duty_director.py` plus `bridge_front.py` 2264–2365.
- `_dsend` sends every packet with the default source (the player), so 926 never finds the chest.
- 940 is test-aid only; the real coffer flow is 240 → 926 after 6 s, so the chest never plays its open.
- Client opcode 383 is not in `zone_c.CLIENT_HANDLED` and has no handler.
- `restart()` sends a1 = 0.
- `p_open_treasure` sends position xyz in the float slots.
- `p_player_spawn` writes 0 at common +0x40.
- CT 819 is already forwarded to the rules as a leave.
- `DutyHost.cs` has no packet knowledge; its "coffer" op is index-based.

## Topic B — mount actions

### B1. Client mechanics
- **Sheet reads (MS).** Mount getter 0x7f5320. Mount+0x38 = MountAction row (getter 0x7f5400), whose 6 × u16 Action ids are scanned by IsMountAction(mount, action) 0x8aadb0.
- **Mount actions are ordinary ActionType 1 actions inside the client (MS):**
  - category gate 0x89d8e4 / 0x89f1f0 in 0x89d640 and 0x9ad84b (Action+0x22 == 12 坐騎) require the action to be in the current mount's list (player+0x678);
  - GetActionStatus 0x8a0f20 has a further branch for Action+0x2c == 0x19 (0x8a1602);
  - on mount change, 0x8673e9 clears a queued mount action.
- **Auto-use (MS, new).** 0x897a85–0x897b23: when mounted and Mount+0x54 bit 0x40 is set, the client itself calls GetActionStatus(type 1, MountAction.Action0) and then use-action 0x8a7a80. No named mount has that bit (2 unnamed rows only).
- **Wire request: INF.** Nothing mount-specific was found, so it follows the normal type-1 path (473; 117 for TargetArea rows). The hotbar press itself was not traced to a send.
- **Counts (MS sheets, recounted independently; matches `data/original-client/mounts/mount-actions.json`):** 451 rows, 324 named, 316 eligible (Order ≠ −1 and ModelChara ≠ 0), 60 named with a MountAction row, 52 of those eligible. The 451 in lane-flight is the row count including unnamed rows.
- **Seats (MS):** Mount+0x51 ExtraSeats; named totals 1 seat × 305, 2 × 11, 4 × 7, 8 × 1 (233 真月魔導鯨).
- **Flying (MS):** Mount+0x44 FlyingCondition: 1 on 318 named, 0 on 5, 2 on Mount 1.
- **Diving:** no per-mount dive flag found; lane-flight's dive gate 0x1721100 tests no Mount field. Per-mount dive capability: none found / UNK.
- **Ride BGM:** Mount+0x32 is read at 0x865e52 inside the mount setup function 0x865dbc (MS). That the client starts it without a server packet is INF.

### B2. Emotes while mounted (MS, 0x5e3f40 CanExecuteEmote)
- If mounted, **Mount+0x54 bit 0x02 must be set** (0x5e4149), else the emote is refused. 292 of 324 named mounts have it.
- State function 0x5e4f40 returns 3 when mounted; per-state check 0x5e4490 state 3 requires **Emote+0x26 bit0** and uses the timeline at Emote+0x14. 117 named emotes have the bit; 113 also have a timeline.
- Permission row 0x61 is checked against the character mode (0xc876c0).
- Send is unchanged: 0x1851150 → CT 500, or CT 501 for emotes 50 / 51 / 88.
- A further Emote+0x26 bit 0x20 gate depends on condition index 43 (global 0x295b8bb) or mode 6 with status 0x10f; the name of condition 43 is UNK.
- The 32 named mounts that refuse all emotes (bit clear): 25 胖陸行鳥, 44 遊行陸行鳥, 82 初代胖陸行鳥, 101 阿里達烏斯, 164 巨鯰魚神轎, 177 黑色胖陸行鳥, 193 魔法飛床, 204 建築7號, 218 弓鮫, 224 加百列α, 232 雪人, 233 真月魔導鯨, 241 加百列III號機, 248 建築06S號, 252 巨鯰魚金轎, 269 猴面雀爸爸, 284 輔助機602, 290 不明飛行物體？, 300 魔法雨傘, 301 魔法陽傘, 310 青磷氣球, 312 黑傑克號, 320 新生鳳凰, 324 魔法兒童床, 327 方舟, 330 糖豆犀牛, 349 獨輪車S1, 360 黑暗羽衣, 362 風火鍋, 372 惡魔板, 374 雪人裝扮, 382 飛梭C9.

### B3. Mounts with actions (MS sheets; TC names verbatim)
All actions are ActionCategory 12 坐騎 unless marked. "Not eligible" = Order −1 or no model (quest / variant rows). All have 1 seat except 84 胖莫古利 (2).

| Mount id | Name | Ride BGM row | Actions (Action id, name) |
|---|---|---|---|
| 4 | 古卜 | 121 | 2437 噴嚏 |
| 6 | 魔導裝甲 | 262 | 2434 魔導加農砲; 2435 魔導光子砲 |
| 19 | 兵隊火蛟 | 121 | 2436 烈火吐息 |
| 20 | 月桂冠古卜 | 121 | 2437 噴嚏 |
| 21 | 魔導裝甲丙型 | 262 | 2434; 2435 |
| 48 | 騎乘系統 | 121 | 3506 低壓電流 |
| 59 | 雙塔尼亞 | 319 | 4976 空戰機動 |
| 62 | 魔女掃帚 | 330 | 4592 清掃魔咒 |
| 68 | 莉維亞專用魔導裝甲 | 331 | 2434; 2435 |
| 69 | 尼祿專用魔導裝甲 | 331 | 2434; 2435 |
| 84 | 胖莫古利 | 396 | 6324 莫古莫古迴旋 |
| 86 | 孢雲棉花糖 | 319 | 6297 絨毛散播 |
| 91 | 浮空系統 | 319 | 3506 |
| 99 | 星芒熊 | 319 | 10020 禮花筒 |
| 103 | 尼祿專用魔導裝甲 (not eligible) | 331 | category 4: 7619 魔導加農砲; 7620 魔導光子砲; 7621 魔導加農散彈砲; 7622 高功率魔導加農砲 |
| 106 | 彩蛋系統 | 319 | 7600 陸行鳥玩偶 |
| 128 | 捕獲的魔導裝甲 (not eligible) | 121 | category 4: 8624 魔導脈衝; 8625 魔導雷電 |
| 136 | 鬼蝠魟 | 319 | 10014 吸引 |
| 146 | 魔象 | 319 | 4586 踩踏 |
| 147 | 力氣大的魔象 (not eligible) | 319 | category 8: 4585 踩踏 |
| 148 | 真獅鷲 | 319 | 4584 突風 |
| 149 | 真獅鷲 (not eligible) | 319 | category 8: 4583 突風 |
| 164 | 巨鯰魚神轎 | 570 | 11500 喊口號 |
| 167 | 輸送系統 | 895 | 3506 |
| 168 | 護送系統 | 121 | 3506 |
| 194 | 小惡精靈・阿里曼 | 330 | 17391 恐怖視線？ |
| 200 | 毛爾波爾 | 731 | 19275 微微臭氣 |
| 201 | 豬大仙 | 319 | 18188 鼻吸 |
| 214 | 王孔雀 | 638 | 20064 開屏 |
| 215 | 水蛇大人的罐子 | 319 | 20031 驚奇光 |
| 223 | 矮人戰車 | 319 | 20122 砲擊 |
| 234 | 伊甸 | 804 | 23345 亞永恆吐息 |
| 250 | 極地熊 | 319 | 24276 冰花 |
| 252 | 巨鯰魚金轎 | 570 | 11500 |
| 253 | 金蛇大人的罐子 | 815 | 20031 |
| 269 | 猴面雀爸爸 | 638 | 28302 家族活動 |
| 274 | 仙子豬大王 | 895 | 18188 |
| 285 | 月面躍動機 | 895 | 31117 躍動舞步！ |
| 287 | 河馬車 | 895 | 29385 祈禱色粉：紅色; 29386 ：黃色; 29387 ：藍色; 29388 ：彩虹色 |
| 294 | 大大柴 | 638 | 29463 吼叫; 29464 搖尾; 29465 失落 |
| 298 | 繆・繆咻 | 895 | 29719 咔啦啦雷電 |
| 302 | 幻象閃電 | 895 | 29720 禮物幻影 |
| 320 | 新生鳳凰 | 358 | 34738 新生之炎 |
| 326 | 托加爾 | 20011 | 36059 撫摸 |
| 336 | 皮蒂 | 895 | 33269 彩蛋幻影 |
| 342 | 小鳴鼠 | 895 | 40113 亮刀 |
| 347 | 外勤機 | 895 | 40109 哭泣表情; 40110 生氣表情; 40111 混亂表情; 40112 悠閒表情 |
| 356 | 酒桶仙人掌怪 | 895 | 42057 威猛酒桶仙人掌怪 |
| 358 | 海牛 | 895 | 37174 與水共舞 |
| 361 | 黑暗領域 | 20110 | 42019 地板消失 |
| 364 | 動力裝甲 | 20175 | 42151 開心信號彈 |
| 368 | CHL P-0005 (not eligible) | 0 | 42036 胡蘿蔔槍; 42037 強力胡蘿蔔加農砲 |
| 378 | CHL W-0001 (not eligible) | 0 | 42071 鏟刃衝鋒; 42261 氣動粉碎機 |
| 381 | 擬鳥枝 | 895 | 39506 幻煌光 |
| 385 | 高機動型動力裝甲 | 20175 | 42151 |
| 386 | 輪式鏟裝車 | 20175 | 42152 提示燈 |
| 396 | 南瓜行者 | 330 | 44519 先搗蛋再給糖; 44520 先搗蛋又搗蛋 |
| 397 | 蓬鬆絨毛貓 | 638 | 45193 伸懶腰; 45194 舔爪; 45195 哈氣 |
| 404 | CHL P-0006 (not eligible) | 0 | 44920 強力吸取器; 44921 拖曳光束 |
| 405 | CHL W-0002 (not eligible) | 0 | 44923 改良版鏟刃衝鋒; 44924 電漿鏟刃衝鋒 |

BGM file names: row 121 and 262 were resolved by the E21 notes (262 = `music/ffxiv/BGM_Ride_MagitekArmor.scd`); other rows are in `mounts_with_actions.json`.

### B4. What the server must implement
- **Request:** accept a type-1 action whose id is in the rider's mount's MountAction list; the current `_mount_action` already refuses others with ACS 700. The client enforces the same list before sending (MS).
- **Response:** Effect from the rider with the request sequence, plus ActorCast for cast-time rows (REF Sapphire / Kawari, as E21 implemented). Nothing new was measured for the response.
- **Recast:** the client's own UseAction handles it (INF, from the sprint precedent); a server recast packet is unverified.
- **Emotes while mounted:** no server gate is strictly needed, since the client refuses first. A server-side validity check would be Mount+0x54 bit 0x02 and Emote+0x26 bit0.
- **Ride BGM, seats, flight:** no new server work beyond lane-flight (INF).

## Patches
Proposals only — nothing was edited. All are for the lane that owns `D:/Download/remake/work/original-client-run/` and `D:/Download/remake/src/`.

## Patches, in priority order

**P1. Duty name — `zone_c.py` `p_player_spawn` (line ~170) and the duty zone-in in `bridge_front.py` `_duty_zone_in`.**
- Write the handler id ((0x8003 << 16) | InstanceContent row) at common-spawn +0x40 of the player's own spawn when zoning into the duty; keep 0 everywhere else.
- Basis: spawn apply 0x8899cc → SetEventId, and the ContentDirector ctor condition at 0xb5b4b6 (MS). That this fills the name is INF.
- Effect of a non-zero EventId before the director exists: UNK. Put it behind a switch (e.g. OF_DUTY_SPAWN_EVENTID=1).
- Alternative: ActorControl 105 {handler} with source = player. It only works if the player object exists and ACS 100 is processed after it; today ACS 100 is sent right after InitZone and queued by the client, so the order is not guaranteed.

**P2. 926 source actor — `bridge_front.py` `_dsend` / `duty_director.py` `Pkt`.**
- Add a `src` field to `Pkt`; `fade_treasure` sets src = chest entity; `_dsend` passes `src=` to `self.c.ipc`.
- Basis: case 0x17c2947 (MS). Today the fade can never hit the chest.

**P3. Coffer open flow — `zone_c.py`, `bridge_front.py`, `duty_director.py`, `DutyHost.cs`.**
- Add client opcode 383 to `CLIENT_HANDLED` and decode payload +0 u32 entity.
- Map entity → coffer index (`DirectorState.treasures[ent]['index']`) and send the rules `duty-op coffer {index}`.
- On the award: send 940 {three floats, entity at +0x10}, then 926 (src = chest) after the delay.
- `p_open_treasure(pos, entity)` → `p_open_treasure(entity, countdown=0.0, start=0.0, claim=0.0)`; the floats are timers, not a position (MS). 0 / 0 / 0 is INF for a direct award.
- `DutyHost` needs no packet change. Its coffer op should accept the index the front derives and refuse a repeat, so a second 383 on the same chest stays harmless.

**P4. Restart timer — `duty_director.py` `DirectorState.restart` and the caller in `_director_on_result`.**
- Send a1 = remaining seconds (track the commence time in `DirectorState`; subtract elapsed). 0x40000006 sets the timer to a1 (MS 0x18955a3); today it is set to 0.
- Fix the label: 0x40000005 / 0x40000006 arguments are not "0 per Kawari".

**P5. 240 flags — `duty_director.py` `p_create_treasure`.**
- When `item_count > 0`, also set bit 0x4 at +0x28, otherwise the count and ids are ignored (MS 0xa849c7).
- Update the docstring: +0x14 → obj+0x1a4, +0x18 f32, +0x1c → +0x1ac; +0x28 is a bit field (bit0 not targetable, bit1, bit2 items, bit3, bit4).

**P6. Clear variant — `bridge_front.py` `_director_on_result`.**
- Keep OF_DUTY_CLEAR_VARIANT default '2' (banner + WinBGM is 0x40000002; MS).
- Relabel 0x40000003 {1} as "screen fade + 3 s timer"; it is only for the fade-out before leaving or a cutscene, not the clear presentation.
- AC 130 / 131 {InstanceContent row, 1} stay as they are (now MS).

**P7. Docs / labels — `duty_director.py` header and `duty_flow.py`.**
- Replace "0x40000003 p1==1 → UI event 0x5a", "940 xyz + entity" and "926 entity @0 INFERRED" with the corrected facts.
- `duty_flow.py` still marks the director, clear banner, coffer open opcode and leave as UNKNOWN. Mark it superseded by `duty_director.py`, or update its M3 / M6 / M7 rows: M6 client open = 383; M7 leave = CT 819 {0}.

**P8. CT 819.**
- Keep forwarding to `duty-op leave`. Log p1; treat non-zero p1 as the same leave until measured.
- One of the six senders is dialog kind 10 in 0xa0fee0, the return / revive dialog function, so a leave can arrive while the player is dead.

**P9. Mount actions — `bridge_front.py` `_mount_action`.**
- No change required by static evidence; the list check matches the client's own gate 0x8aadb0.
- Optional: refuse while `ride_mount` is 0 (today a mount action with no mount passes). The client never sends that (MS gate), so it is only hardening.
- Optional data addition to `data/original-client/mounts/mount-actions.json`: per-mount `emoteAllowed` = Mount+0x54 bit 0x02, and per-emote `mountedTimeline` = Emote+0x14. Both are now MS as the client gate.

## Zero-input live measurements (ordered; one switch each)
1. **P1 A/B.** Enter cfc 4 with common +0x40 = 0x80030001 vs 0. Read the chat line 「天然要害沙斯塔夏溶洞」任務開始。 Also note whether CT 801 p1 changes and whether anything breaks before ACS 100 arrives.
2. **Timer.** After commence, screenshot with the 任務情報 list expanded (if it needs a click, that one is for the owner). Then send 834 DirectorVars with seq 1 and re-shoot, to see whether objectives or the timer need vars.
3. **Clear.** `director complete2 18`: expect the 通關 banner (ScreenImage 4) and BGM_System_WinLoop. Then `director complete3`: expect only a fade about 1.5 s long and something 3 s later; record what.
4. **Chest.** 240 with kind 0 / count 0, then 940 with src = player and floats 0. Check the lid opens. Then 926 with src = chest vs src = player; only the first should fade it.
5. **240 items.** count 1 + one item id, with and without +0x28 bit 0x4, to see whether a loot window or roll UI appears.
6. **Wipe.** 0x40000005, then 0x40000006 with a1 = 0 vs a1 = remaining seconds; compare the timer and the 再挑戰 banner (ScreenImage 102).
7. **Leave.** Log CT 819 p1 from the Duty Finder leave button (owner click) and from the death dialog.
8. **Mount skill.** Owner presses a mount skill on 古卜 (2437) and 魔導裝甲 (2434, ground target). Log the opcode (473 vs 117), type and id; this closes the one INF in Topic B.
9. **Mounted emote.** On an allowed mount (e.g. 古卜), /wave → CT 500 expected. On 胖陸行鳥 (25) the client should refuse and send no CT.

Owner clicks needed: opening the chest (sends 383), the leave-duty confirmation, mount skill presses, emote input.

## Unknowns
- **Concrete director subclass.** Which class the 0x8003 factory instantiates for a type-2 dungeon is not identified (about 250 vtables carry the same DirectorUpdate 0x1895300). The "vfunc 0xba8 / 0xbb0 are empty" result holds for base vtable 0x21c7de8 only.
- **Duty name fix is inferred, not observed.** The EventId condition is measured; that writing the handler id into the player's spawn makes the name appear is INF. Side effects of a non-zero player EventId before the director exists are UNK.
- **Timer display.** Which addon shows the duty timer, and whether it needs DirectorVars or objective text or only an expanded 任務情報 list, is UNK. The timer state itself is set by 0x40000001.
- **0x40000003.** What director timer slot 3 does when it fires after 3000 ms; that vfunc 0x490 → 0xe7f00 is a screen fade is INF (frames ÷ frame rate is measured).
- **Wipe branch.** Meaning of the director word +0x78 test (0xFFFF or 6) and of the [this+0x18]+0x15b flag in 0x40000005.
- **Other DirectorUpdate categories** 0x40000007–0x40000014 were read only superficially.
- **Loot packets.** 334's field meanings beyond the offsets read; 338 / 696 / 307 / 970 not decoded. Whether a chest with zero items needs any of them is UNK.
- **940 values.** What countdown / start / claim values retail sends; 0 / 0 / 0 is a guess for a direct award.
- **240 fields.** Meaning of +0x12, +0x24 and flag bits 1, 3, 4 at +0x28; kind values other than the 1 / 5 special case at 0x1634136.
- **CT 819.** Meaning of non-zero p1 (sender 0xa2a617), and which dialog kind 10 is in 0xa0fee0.
- **AC 105.** Used by retail for what, and whether it is safe on the local player mid-zone.
- **Mount skill wire request.** The hotbar press was not traced to a send; type 1 over 473 (117 for ground targets) is INF from the absence of any mount-specific path plus the type-1 validation and auto-use calls.
- **Mount skill response.** Required server response and recast packet remain REF only (Sapphire / Kawari).
- **Mount flag bit 0x40 at +0x54** (auto-use of Action0): set on 2 unnamed rows only; which ones and why was not looked up.
- **Emote gate.** Name of condition index 43 (global 0x295b8bb) and the Emote+0x26 bit 0x20 path.
- **Per-mount dive flag.** None found; not proven absent.
- **Ride BGM.** Only the sheet read is located; start/stop without a server packet, and any config toggle, are INF.
- **The user's question about ultracode** (whether it helps, where each item is stuck) is not something this static step can answer; it only supplies the duty and mount findings above for the parent to fold into that answer.
- **Nothing here was run live.** Every packet effect is a static reading.
