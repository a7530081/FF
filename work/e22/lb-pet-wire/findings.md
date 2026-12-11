# LB gauge and pet/summon wire: findings (2026-12-08, read-only research)

Labels: VERIFIED-LOCAL (file + evidence), REFERENCE (public/community, from local copies or memory, not checked in the TC client), UNKNOWN.
Headline: NO packet, ActorControl category, ClientTrigger command or addon-update layout for the LB gauge, pet spawn link, pet bar or chocobo is recorded in docs/ or work/. Only the building blocks below are verified.

## 1. Party Limit Break gauge (display)
VERIFIED-LOCAL
- Client has the addon names `_LimitBreak` (3 copies, exe offsets 0x1ff2598, 0x208d768, 0x2114c10) and `LimitBreakGaugeDisp` (0x1fe14f8) in work/original-client-study/ffxiv_dx11.exe (single byte search this session). No xref/handler read yet.
- Gauge fields are NOT in the job-gauge wire: opcode 987 (16 B, payload[0]=ClassJob) in data/original-client/gauge-wire.json is per-job gauge only (PLD Oath etc).
- Action rows: ActionCategory 9, PrimaryCostType 11, recast 0 for all 31 LB rows; ClassJob columns 28-30 = LB1-3 (work/lane-rotations/derive/lb-pets/limit-breaks-notes.md, limit-breaks.json; docs/job-data-pipeline.md l.62,78,82). PrimaryCostType 11 is the gauge cost, "presumably the party LB gauge, not verified".
- Project server side already has a gauge model (src/Reimagined.Combat/LimitBreak.cs, docs/server-v31.md "Limit break"): that is rules only, nothing is sent to the client.
- docs/original-client-features.md l.158,169: "Limit Break is a client bar plus ActionRequest", UNTESTED.
REFERENCE
- FFXIVClientStructs UIState.cs (local copy work/original-client-study/web/cs/UIState.cs l.52): `LimitBreakController` at UIState+0x10C70 in retail (TC offsets differ; e3 doc found -0x10 shifts on Character). Fields (memory): CurrentUnits, BarUnits (10000/bar), BarCount.
- Retail names (memory, unverified): a dedicated ActorControl/ActorControlSelf category sets the LB values (Sapphire/Kawari "LimitbreakStart/Active/Pvp/Update" family, params = units, bar count, gauge-visible flag); the `_LimitBreak` addon reads UIState. None exist in the local Kawari copy (work/original-client-study/web/kawari_d6b7f9b actor_control.rs has no LB category).
UNKNOWN: which ACS/AC category (or opcode) writes the gauge; param layout; how the addon is shown/hidden (instance flag vs gauge-visible); whether 7.3 TC moved the controller.
Cheapest route: ACS handler table is already decoded (work/original-client-study/e3_acs_live.json maps category -> handler RVA; default handler 0xa811a4-table, 0x73d entries). Find the handler that stores into UIState+0x10C70(-/+shift): search for writes near the `_LimitBreak` string xrefs, or probe by sending candidate categories live.

## 2. LB use request
VERIFIED-LOCAL
- ActionRequest 473 (32 B) layout MEASURED: u8 exec@0, u8 type@1 (1 Action, 2 Item), u32 action@4, u16 seq@8, u64 target@0x10, u32 arg@0x18, sender 0xa709c0 (docs/original-client-e3.md E3.5; position variants 117/115).
- Reject = ACS 700 {p2 type, p3 action, p6 seq}; honour = Effect echoing seq. Client casts locally via UseAction (original-client-play.md l.46).
- LB uses the same ActionRequest with Action ids 197-208 etc. (ActionCategory 9): REFERENCE-level assumption (features doc says "bar plus ActionRequest"). Whether the client even lets UseAction fire without the gauge being filled client-side (UIState) is UNKNOWN: probably the client refuses locally if its gauge is empty, so gauge wire (section 1) gates LB use.
- Never observed live: no log in repo shows an ActionRequest with an LB action.

## 3. Pet spawn
VERIFIED-LOCAL (docs/original-client-e3.md E3.2-E3.3, work/original-client-study/e3_scan_subkind.py)
- NpcSpawn (TC 198, 656 B, scrambled; handler 0xa71480): spawn index +0x7e, SubKind +0x82, owner +0x54. "The pet/owner skip only applies to subkind 2". Object kind is at +0x90, subkind +0x91 on the character object.
- Kind 2 / subkind 5 = enemy, subkind 9 = NpcPartyMember (used for AI allies; party-list row NOT produced by subkind alone).
- Segment source must be the NPC id; packet target = player.
REFERENCE (local copy kawari_d6b7f9b/src/ipc/zone/server/common_spawn.rs l.22-30): BattleNpcSubKind None0 Part1 Pet2 Chocobo3 Enemy5 NpcPartyMember9; ObjectKind 9 = Companion (separate object kind, not BattleNpc).
UNKNOWN: what the client does with subkind 2 + owner (which pet-owner linkage: owner@+0x54 is likely enough for nameplate/target; "SetPetEntityId"-style ACS for pet bar/UI is unverified); pet HP/party-list display; despawn on zone (DeleteActor 706 verified for NPCs).

## 4. Pet command / hotbar
VERIFIED-LOCAL
- exe strings: `PetAction` x3 (0x2057978, 0x2057988, 0x205d4c0); `_ActionBarEx`, `_ActionBar09` present; no `PetHotbar` string. (Pet bar in retail is hotbar type "pet" in the normal action bar/ _ActionCross; no dedicated addon string found.)
- Sheets (TC exd at D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd): Pet 52 rows, PetAction, PetMirage, Buddy (2), BuddyAction (8), Companion (568). Derived in work/lane-rotations/derive/lb-pets/pets.json + pets-notes.md: Pet columns 9-14 = PetAction command ids (1 recall, 2 follow, 3 move, 4 stay, 5 attack, 6 wait, 7 autonomous, 8 assist) [column meaning INF]; pet-side Action ids in columns 1-8; SMN pets 23-34, 40-46 etc.
- Pet commands are player actions (e.g. SMN 25799) or PetAction ids sent via ActionRequest (type value for PetAction: REFERENCE Sapphire/ClientStructs ActionType 10? unverified).
- work/lane-rotations/derive/lb-pets/build_pets.py CLIENT_COMMON explicitly records: "pet hotbar/pet command bar S2C/C2S packets and the PetAction usage message (opcodes not recorded anywhere in docs/ or work/)".
REFERENCE (memory): retail has ClientTrigger commands for pet commands and ACS categories to set pet params/action-bar replacement; names/ids unverified.
UNKNOWN: everything about the wire. For auto-casting pets the server can ignore the bar: spawn the pet NPC, make it act through server Effects (ActorCast/Effect with source = pet id), skip bar UI.

## 5. Chocobo companion
VERIFIED-LOCAL
- Sheets: Buddy 2, BuddyAction 8 (stances), plus Companion 568 (minions); BuddySkill/BuddyRank/BuddyItem noted in pets-notes.md.
- exe has many `Chocobo*` strings (69) and `Buddy*` nameplate color options (55); Buddy UI array (9 x 0x3F0 at 0x2941ab8) is the duty-helper/Trust list, filled by ACS 276/257 (original-client-e3.md l.112-116) - NOT the chocobo.
- Kawari player_setup.rs (REFERENCE): chocobo data lives in PlayerSetup companion_* fields (rank, stars, SP, color, name, def/att/heal rank, barding masks, equipped head/body/legs); Sapphire ZoneDef l.957-1061 same fields.
UNKNOWN: chocobo spawn (BattleNpc subkind 3 per Kawari enum vs ObjectKind 9 Companion = minion), its summon/dismiss command, stance command wire.

## Recommended next probes (cheap, in order)
1. Static: find xrefs of `_LimitBreak` strings (0x1ff2598 region is an addon-name table: look at the table index, then which agent/HUD function writes it) and the ACS handler storing to UIState +0x10C70; use e2_xref.pkl / e8_vt*.py helpers.
2. Live (local client, owner-run): send NpcSpawn subkind 2 with owner=player and observe target/nameplate; try ACS categories around the handler found in (1) for the gauge.
3. Skip pet bar; drive pet actions from the server via Effect packets with the pet as source (same path as AI allies/monsters).

Evidence scripts this session: one byte-pattern search of work/original-client-study/ffxiv_dx11.exe (strings only); no files modified except this one.
