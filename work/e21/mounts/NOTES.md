# E21 mounts: mount actions research notes (2026-12-08)

Output: `work/e21/mounts/mount-actions.json`, produced by `work/e21/mounts/gen_mount_actions.py`. Run it with `python -I -B -X utf8`. It is deterministic: two runs gave the same sha256. Sources are read-only. Nothing in this folder was checked in the client.

## 1. Sheets and columns (TC 7.3 export `素材提取/named_tables/exd`)

Index convention: `exh` is the EXH column-definition index (SaintCoinach / `tools/story/_msq_schema` "src"). `phys` is the position after sorting by (offset, type). That is what `tools/job_audit/local_excel.py` calls `Column<N>` when no schema is given. Do not mix the two: MountAction is exh 38 but `Column20` in local_excel.

The generator pins every name to (exh, type, offset) and asserts it against the local EXH. Names come from EXDSchema `latest` (https://raw.githubusercontent.com/xivdev/EXDSchema/latest/Mount.yml and .../Emote.yml, fetched 2026-12-08). Where the pinned pack copy (commit 6a5085f) uses a different name, the output records it as `pinnedName`.

### Mount (451 rows, 324 named)

| field | exh | type@offset | meaning / evidence |
|---|---|---|---|
| Singular | 0 | str@0 | TC name, verbatim |
| ModelChara | 8 | i32@28 | MEASURED client read +0x1c (docs/original-client-travel-packets.md) |
| MoveControl | 9 | u16@48 | REFERENCE |
| RideBGM | 17 | u16@50 | BGM row. BGM exh 0 = file, e.g. Mount 6 -> 262 `music/ffxiv/BGM_Ride_MagitekArmor.scd` (consistent with the name) |
| Icon / UIPriority | 30 / 31 | u16@52/54 | REFERENCE |
| MountAction | 38 | u16@56 | MEASURED client read +0x38. Row in MountAction |
| Order | 29 | i16@66 | MEASURED +0x42. PlayerSetup bit index. Eligible = Order != -1 and ModelChara != 0 (MEASURED 0x89b200 / 0x9e3060) |
| FlyingCondition | 10 | u8@68 | MountFlyingCondition row. 319 of 324 named rows are non-zero; Mount 1 = 2 |
| FlyingMoveVfx | 14 | u8@72 | the pinned commit calls it **IsFlying**, but the values run 0..7 (316 rows = 1). It is a MoveVfx link, not a flag |
| GlideVFX | 15 | u8@73 | REFERENCE |
| MountCustomize | 16 | u8@74 | MountCustomize row (per-race scale/camera; 171 rows) |
| ExtraSeats | 37 | u8@81 | seats = 1 + value. 233 真月魔導鯨 = 7 (8 seats), 34 大陸行鳥 = 1 |
| IsEmote | 24 | bit1@84 | REFERENCE name. 292 of 324 true. Meaning unverified |
| IsAirborne | 39 | bit3@84 | 92 true: fat moogle, whales, the 8-seat whale... Most likely "hovers when idle", **not "can fly"** (see §4) |
| ExHotbarEnableConfig | 40 | bit4@84 | 52 true. Agrees with MountAction != 0 on 316 of 324 named rows. The 8 disagreements are all non-eligible variant rows (103, 128, 147, 149, CHL 368/378/404/405). INFERRED meaning: "this mount shows its mount-action hotbar" |
| UseEP / IsImmobile / HideHeadgear | 41 / 43 / 47 | bits | REFERENCE |
| whistle / dismiss sounds | 18 / 19 / 20 | str@16/20/24 | SE names (WhistlePath, `_only` variant, DismountSCDPath) |

The JSON evidence block lists every field with exh, phys, type and offset.

### MountAction (86 rows)

Action0..5 = exh 0..5, u16@0..10, each an Action row. There are 117 distinct Action ids. In each pair, the ActionCategory 12 「坐騎」 row belongs to the named, player mount. The category 8 「任務」 twin belongs to an unnamed quest/duty-only Mount row (for example MountAction 1 vs 6/7, 13/14). The category 3/4 魔導 rows (1128/1129, 7619-7622, 8624/8625, 26231-26233) belong to unnamed or non-eligible rows (17, 289, 103, 128, 272).

### Action fields used per mount action

The local `tools/job_audit/schemas/Action.yml` and its validated Unknown28 adaptation are pinned as (exh, type, offset):

- Name 0
- ActionCategory 3
- AnimationStart 5 (an ActionCastTimeline row; that row's exh 0 is an ActionTimeline)
- AnimationEnd 7 (an ActionTimeline). The Key is resolved, e.g. 2434 -> 1752 `mount_sp/d0002/mon_sp001`.
- ActionTimelineHit 8
- Cast100ms 37, Recast100ms 39
- CooldownGroup 40 (75 for almost all mount actions; 58/60/76 on a few), AdditionalCooldownGroup 41, MaxCharges 42
- CastType 27, EffectRange 28, Range 14
- CanTarget* 15-19, TargetArea 21
- CanUseWhileMounted 65: true only on the CHL cosmic mounts. The name is REFERENCE.
- Omen 53, VFX 6

All of these are emitted per action.

### Emotes while mounted

Emote exh 8 (bit0@38) is **UsableWhenMounted** in EXDSchema latest; the pinned commit calls it Unknown1. 117 named emotes have it set (list in `summary.emotesWhileMounted`). Upstream also says EmoteCategory 3 (expressions, 29 rows) is usable everywhere, and that ActionTimeline[4] (exh 5) is the "mounted/swimming/diving" timeline. Both are REFERENCE only and not measured in the client.

Caveat: the upstream latest field list is not in TC physical order: it puts Icon second and adds Patch. The bit names are therefore aligned by bit position within byte 38 only. Weak support for the alignment: 113 of the 117 flagged emotes have a non-zero ActionTimeline[4] (the mounted timeline).

## 2. Counts and obtainment

- 324 named rows, 316 eligible.
- 60 named rows have a MountAction row; 52 of those are eligible.
- 315 named rows have an unlock item (Item exh 30 -> ItemAction exh 4 Type 1322, exh 5 Data0 = Mount row. 1322 is Sapphire `ItemActionMount`, REFERENCE).

Sources per named mount (a mount can carry more than one; this run has none with two):

| source | mounts | rule |
|---|---|---|
| store | 70 | the unlock item is in `data/original-client/store/catalogue.json` with verdict sell or sell-gift |
| quest | 30 | the unlock item sits in a TC Quest item column: Reward exh 1452..1458 (when ItemRewardType exh 1451 is 1, 3 or 5) or OptionalItemReward exh 1480..1484 |
| other | 28 | the catalogue excludes the item as keep-original-source (community-only) |
| unknown | 196 | duty, achievement, vendor or event route; not resolved here |

Starter chocobo: **Mount 1 專屬陸行鳥**. Quests 66236/66237/66238 (我的專屬陸行鳥, all three grand companies) have Reward0 = item 6001 陸行鳥笛, which unlocks Mount 1. This is a sheet-backed join, so it supersedes the earlier "name-only" note in `data/original-client/travel/mounts.json`. The QuestRewardOther 17 claim in `quests/unlocks.json` was not reproduced: Quest exh 1505 == 17 on 0 rows, and QuestRewardOther 17 reads ？？？？.

Mounts with actions per source:

- Quest: 6 魔導裝甲 (Quest 70058 超越幻想，究極武器 -> 6008 魔導裝甲認證金鑰; ARR MSQ, in scope), 62, 99, 106, 194, 250, 302, 320, 326, 336, 396.
- Store sell: 4 古卜, 68, 69, 84 胖莫古利, 214, 269, 274, 294 大大柴, 364, 386, 397.
- Other: 234.
- The rest are unknown. Of the 52 eligible mounts with actions, 11 are quest, 11 store, 1 other and 29 unknown (`summary.eligibleWithActionsBySource`).
- The catalogue's `held` key covers only hairstyle and orchestrion; no mount items are held.

Multi-seat example: 233 真月魔導鯨, 8 seats.

## 3. Client request and server response

| step | finding | level |
|---|---|---|
| Summon mount | 473 ActionRequest type **13**, id = **Mount row**. Mount Roulette resolves locally and calls `UseAction(13, mount)`; the server only ever sees type 13 | MEASURED (docs/original-client-travel-packets.md §Mount Roulette; front `travel_packets.classify_action_request`). Sapphire `ACTION_KIND_MOUNT = 0xD` handles it as Action 4 cast, then the mount; Kawari `ActionType::Mount` = 13 likewise |
| Mount **skill** (MountAction row) | expected as 473 type **1** (normal action), id = the **Action row** (category 12 坐騎) | **INFERRED**. Neither Sapphire nor Kawari has a mount-skill action kind; both route type 1 into the generic action path. No live capture: no ACTIONREQ in local logs carries any of the 117 ids |
| Ground-targeted mount skills (TargetArea = true: 2434 魔導加農砲, 4592, 10020, 7619, 7621, 8625, 29385-29388) | likely the position request (op 117 `C_ACTION_POS`, decoded by `e3_exp.decode_action`), not 473 | INFERRED from TargetArea plus Sapphire `selectGroundActionRequest` |
| Reply | Effect 872 from the rider: action id = Action row; Kawari `spell_id` / Sapphire `Action` = the animation id, which equals the action id for actions (Kawari server/action.rs line ~497); src_seq = the request seq; anim lock 0.6; zero effect entries (the actions have no target effect). The client then plays the row's AnimationEnd (ActionTimeline) itself | REFERENCE (Sapphire EffectPacket1.h, Kawari action.rs). The local precedent is sprint `r_sprint_result`: an Effect with src_seq is MEASURED to work in this client |
| Recast / animation / cast bar | **Client-local.** When the owner presses a key, the client runs UseAction itself. It produces the cast bar, animation and hotbar cooldown, then sends 473 (MEASURED: docs/original-client-play.md §E4 step 3 and "GCD 轉圈由用戶端自己的 UseAction 產生"). For sprint, the server sent only the Effect, and the hotbar showed the 60 s recast (e18-v1, screenshots 52/80). The client also silently drops a press while the group has more than 0.5 s left (0x8a5de0). So no server recast packet is expected for an owner-pressed mount skill. The server packets for recast are REFERENCE only and not tested here: Sapphire ActorControlSelf **0x11 ActionStart** `{cooldownGroup, actionId, recast/10}`, and the optional `--e3-recast acs16` experiment in e3_exp.py line 397. Mount skills use CooldownGroup 75 | client-local recast MEASURED for sprint and GCD; not yet seen for group 75 |
| Refusal | ACS 700 `{0, 1, action, 0, 0, seq}`, as the sprint refusal does | local precedent; untested for mount skills |
| Cast-time mount skills (4067 / 4917 充電 2.0 s, 42037 2.0 s, 42019 4.0 s, 9982 1.5 s) | ActorCast to everyone, then the Effect after the cast | REFERENCE (Sapphire Action::start) |

**What the front does today:** `bridge_front.on_action` sends type 13 to `_travel_action` (summon). A type 1 that is not sprint/teleport/return/item falls through to the combat rules as `request` or `confirm`. A mount skill would therefore reach the rules, which most likely refuse it as an unknown ability; the front then answers with ACS 700. There is no mount-skill branch yet. Mount-skill request/response is not implemented in the front.

## 4. Open questions / not verified

1. The real 473 shape for a mount skill (type 1 vs another kind; 473 vs 117 for TargetArea rows). Needs one live capture while mounted on 魔導裝甲 or 古卜.
2. Whether the client gates the mount hotbar or UseAction on anything the server sends. For example, Teleport needed "learned" (e14-t2), and ExHotbarEnableConfig's meaning is INFERRED.
3. Recast display for CooldownGroup 75 (ACS 16 index 74 vs ActionStart 0x11).
4. Flight capability: `data/original-client/travel/mounts.json` uses canFly = IsAirborne. IsAirborne is true on 92 rows, and Mount 1 is false even though retail chocobos fly, so that mapping is probably wrong. I did not edit it (another lane owns it). Flight is more likely governed by FlyingCondition plus zone/aether-current state. The front's 503 already adds the MountFlyingCondition quest (66060) for flight (docs/original-client-play.md, flight row).
7. The `quests/unlocks.json` OtherReward 17 claim was not reproduced. Either that claim or the exh 1505 pin (taken from the build_msq schema) is wrong; the item-column join makes it moot for Mount 1.
8. Process note: the early exploration probes read the pinned pack `.yml` files without `-I`. The final generator reads nothing from work/world-evidence-pack and runs no code from it.
5. IsEmote, Unknown12/13/14/20, UseEP and the exact effect of the Emote UsableWhenMounted bit and expression categories in this client: REFERENCE names only.
6. The retail acquisition route for the 196 "unknown" mounts (duties, achievements, vendors) is not resolved. MountTransient text is included per mount as a lead.

References: EXDSchema latest (URLs above); xivdev/EXDSchema pinned copy in work/world-evidence-pack (data only); Sapphire (local copy `work/world-evidence-pack/v2/research_completion/rewards_scripts/sources/Sapphire`: ActionHandler.cpp, MountAction.cpp, EffectPacket1.h, Common.h ActionKind/ItemActionMount, CommonActorControl.h ActionStart 0x11); Kawari (https://codeberg.org/redstrate/Kawari; local copy `.../combat_stats/repositories/redstrate__Kawari`: core/src/ipc/zone/client/action_request.rs ActionType, servers/world/src/server/action.rs); consolegameswiki Category:Mount actions https://ffxiv.consolegameswiki.com/wiki/Category:Mount_actions (found, not used as data).
