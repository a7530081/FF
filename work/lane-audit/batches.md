# Proposed implementation order (large batches)

Written 2026-12-07 by the offline audit lane (`work/lane-audit/`). Inputs: `coverage.json` (140 functions, every named MainCommand and GeneralAction row), `unhandled-from-logs.md`, the local MSQ order (`data/original-client/catalogue/msq.json`, Ul'dah start branch) and `data/original-client/opening/uldah-chain.json`. Order = how soon a player who creates a character and follows the Ul'dah main story from level 1 meets the gap. Each batch is a set of functions that share packets and systems, sized for one agent round, and verifiable by one zero-input live batch (`work/e16/live-batch.ps1` style: TESTAID drives, frames prove). **OWNER** marks the items a zero-input batch cannot prove (a human must click or press); they go on one owner checklist per batch.

Already in flight elsewhere (do not duplicate; fold their results into Batch 1 verification): E18 world name (lobby_b.py default 4033 巴哈姆特) and Sprint (bridge_front `_sprint_action` + Program.cs `Sprint`), lane-gauges (job gauges beyond THM/BLM). At the time of this audit: E18 world name ran live (lobby log `world=4033`, status `run-live-log-only`, no frame reviewed); E18 Sprint has no live log line yet (code only); e18-gla / e18-cnj logs show non-THM ACTIONREQ traffic (GLA 6 with `gla.fast_blade cast-completed`, CNJ 60) but 0 ActorGauge sends.

## The Ul'dah level 1-15 path, and where it breaks today

| when | what the player does (local MSQ data) | what happens today (coverage key) |
|---|---|---|
| 0 min | create a GLA/PGL/THM in Ul'dah, log in | world name: before E18 Gilgamesh; E18 default 4033 seen in lobby log, no frame reviewed (`login.world_name`, run-live-log-only); spawns in 130 at the aetheryte, **opening 182 skipped** (`login.opening`) |
| 0-10 min | opening cutscene, 66130 歡迎來到沙漠之都, 66104-66106 冒險者入門 (attune, Adventurers' Guild) | not playable: territory 182 not served, quests never offered |
| 1 min | walk around, press Sprint, look at the HUD | Sprint did nothing when last pressed (owner, e14-t3); E18 handler unproven, no live log line (`move.sprint`); GLA/PGL gauge missing (`hud.gauge_other`); guide pop-ups suppressed (`login.howto`) |
| 2-15 min | talk to NPCs, accept and turn in quests by clicking | real click path unverified; accept/turn-in only by test aid (`quest.talk`, `quest.accept`, `quest.complete`) |
| 5 min | 65719 如何加入咒術士行會 / GLA/PGL guild join | blocked (`quest.guild_join`) |
| 5 min | attune aetheryte, use the aethernet, set home | menu opens (owner frame); aethernet click path fixed in code only (`travel.aethernet`); set home by click unverified |
| 10 min | /bow, /wave at NPCs (emote steps in early quests: INFERRED, not checked per quest) | no emote echo (`social.emote`) |
| 10-30 min | fight in 141/140 as GLA/PGL (melee), drink a potion, right-click a buff, Tab-target | non-THM player combat unverified (`combat.other_jobs`, `combat.autoattack`); potions (`inv.use`), remove buff (`combat.remove_status`), own target choice (`combat.targeting`) ignored |
| 20 min | buy gear/potions from a merchant, equip a quest reward | shop code only (`eco.shop`); equip works (owner frame), quest EXP missing (`char.quest_exp`) |
| Lv4 | 66131 → 66207 (hand-over), 66086 大霸王樹下 (quest battle), 65839 (2 hand-overs), 65843 礦石狂 | hand-over gated off (`quest.handover`), quest battles absent (`quest.battle`), 65843 missing BNpcName 575 spawn data |
| Lv9-10 | 65856 (hand-over + quest battle), 66159 前往地平關, 140 quests, class quests Lv10, guildleves (Lv10 unlock: INFERRED from general knowledge, not checked in local sheets) | same blockers; guildleves absent (`eco.guildleve`) |
| Lv14 | 65872 / 66087 (quest battles), 66088 王宮的晚餐會, 66064 海都與森都 → airship to Limsa and Gridania (66209/66210) | quest battles absent; **airship/ferry travel absent** (`travel.ferry`); 128/129/132/133 have NPC files but no MSQ path |
| Lv15 | 65781 挑戰沙斯塔夏之人 → 天然要害沙斯塔夏溶洞 (CFC 4) with Duty Support | `OF_DUTY` default off, director/doors/boss/coffers unknown (`duty.support`, `duty.instance`) |
| Lv16-20 | Tam-Tara (CFC 2), Copperbell (CFC 3), Ifrit (CFC 56), Grand Company 66216-66218, chocobo | duties as above; GC, chocobo companion, retainers absent |

## Batch 1 — "First ten minutes on the default path": self-actions, HUD pushes, owner reports (Lv1, no event system needed)

Shared machinery: client 473/ClientTrigger decode in `bridge_front.on_client_ipc` → rules message → Effect/StatusEffectList/ACS/ActorGauge back; PlayerSetup/InitZone pushes at login.

1. World name: confirm E18 (lobby log already shows world=4033; still needed: frame of the character list and the server info bar, and PlayerSpawn home/current world matching the same TC World row).
2. Sprint (Action 3 → Status 50, 60 s recast, 10/20 s): finish E18; also accept it from `/generalaction 衝刺` and the hotbar.
3. Job gauges for every starting class and its job (GLA/PLD, PGL/MNK, MRD/WAR, LNC/DRG, ARC/BRD, CNJ/WHM, ACN/SMN/SCH, ROG/NIN): lane-gauges result, one ActorGauge family per job, fed from rules resources.
4. Item use: 473 type 2 (potions, food, teleport tickets later): rules consume one from `clientInventory`, apply the ItemAction status/heal, answer Effect + 835 stack + recast; refusal = ACS 700. Currently every 473 that is not travel goes to the combat path.
5. ClientTrigger answers: CT 104 remove own buff (StatusEffectList refresh), CT 105 (measure first: candidate cast cancel → rules `cast-cancelled` + ACS 700), CT 3/4 player target → rules target preference for the auto-cast (the human's selection wins for the next intent), CT 1 weapon state mirrored (cosmetic).
6. Non-THM player combat proof: GLA and PGL characters started next to a monster (the e16-gla run spawned in town 130 and cast 0 times): melee stand-off, auto-attack (`AutoAttack.cs`) as the player, combo actions.
7. New-player guides: replace the blanket `--howto-seen 1` with stored per-id seen state from CT 306 (rules save) so a new character gets the TC tutorial pop-ups once.
8. Mount unlock bits (PlayerSetup) and mount speed (MountSpeed/TerritoryType rows → the quest-completion bits the client reads; measure which), weather (WeatherChange 233 from TC weather rates, per territory on zone-in and on the Eorzea weather period).
9. Logout / return to title: answer the client's logout request so the countdown finishes (measure the TC opcode first; REF LogOut 8 B).

Zero-input verification (one batch): login frames (world name), ACS 0x750 native-queue trick (already used for Return id 6 in e15-a3) to make the client send its own 473 for Sprint (id 3) and for a potion (type 2) → status icon + speed/HP frames; gauge frames for GLA/PGL/CNJ/ARC runs with `--start-near-monster`; WeatherChange frames; mount guide frame after login. **OWNER**: right-click a buff (CT 104), cancel a cast (CT 105), Tab/click a different enemy (CT 3), press Sprint and drink a potion from the hotbar, log out to title.

## Batch 2 — "Story start by real clicks": opening zone, Talk-driven quest loop, shops (Lv1-5, the event system)

Shared machinery: 766 Talk / EventStart / EventPlay* / 710 return / EventFinish + 792 release, SceneRun (`scene_flow.py`), rules QuestHost/ShopCatalog, inventory transactions for rewards and purchases.

1. Serve the opening: territory 182 (and the Ul'dah opening director/cutscene, M1 flags measured in e16-m1, M3 fade-out move), so a new character starts there and 66130 → 66104/66105/66106 (attune + Adventurers' Guild) → 66131 play from the client's own NPCs.
2. Make SceneRun the default for quests whose scenes are fully mapped (today `OF_SCENES_NEW=1` only; e16-q1 proved the Talk route with a test aid but quest-op = 0, i.e. no accept): accept, talk steps, kill steps, turn-in with reward choice, quest EXP (G8), NPC appear/disappear by quest state (despawn gap).
3. Class guild join dialogue (65719 and the GLA/PGL equivalents) → class quests Lv1/5/10/15 (65881/65882 for THM; job-quests.json for the others).
4. Emotes: CT 500 Emote → server echo (REF ActorControl emote) so animations play, and quest steps that need an emote at an NPC (994 "Emote?" start event, INFERRED) complete.
5. Aetheryte click path end to end: attune message, aethernet choice (fixed in code after the owner got stuck), set home point `[1]`, then Return (needs home) and Teleport from the map (fee, cast bar frame still missing).
6. NPC shops: buy, sell, buyback from the merchant menus (`shops.json`, `OF_SHOP_REPLY`), gil and bag update, refusal for not enough gil / full bag.
7. Journal window content check (398/503) and the recommended-content list.

Zero-input verification: TESTAID `travel evtalk <ENpcBase> <handler>` drives the same Talk route for each NPC of 66130 → 65882 in order, with frames of the quest window, tracker, reward chat and EXP; a shop purchase via an `evtalk` to a merchant followed by the menu return; `travel aethernet` / `sethome` / Return through the native queue. **OWNER**: click one quest NPC, one merchant, the aetheryte (attune + aethernet + set home), do /bow at an NPC, open the journal (J).

## Batch 3 — "Lv4-15 story blockers": hand-over, quest battles, city-to-city travel, missing spawn data

Shared machinery: event hand-over window (M2), instanced InitZone for quest battles (the same director/instance packets the duties need), travel events.

1. Hand-over (M2): measure the answer carrier (710 or the 147 family) and remove the event item; then ungate 66207, 65839, 65856, 65866, 66155.
2. Quest battles 66086 大霸王樹下 (Lv4), 65856 (Lv9), 65872 / 66087 (Lv14): instanced territory from `data/original-client/quest-battles/` (101 files), NPC allies from the battle data, simple director (start/win/fail), return to the field. Add the missing rules `quest-battle` case (`link_diff.json`: the front's scene_flow sends it, the rules drop it).
3. 65843 礦石狂: add the BNpcName 575 spawn placement (with placement evidence per AGENTS.md) and the non-UI8 counter.
4. Airship / ferry / chocobo porter events (66064 海都與森都 → 66209 / 66210 / 66212 / 66214): Talk to the attendant → event menu → zone change to Limsa (128/129) / Gridania (132/133); check those territories' NPC flows.
5. Guildleves (Lv10, 理符) if the owner wants them; otherwise mark out of the story path.

Zero-input verification: TESTAID quest grants to each quest's start, then `evtalk` through the hand-over window and the battle entry; frames of the battle territory, win banner, return. **OWNER**: one hand-over by hand (drag the item), one quest battle played manually.

## Batch 4 — "First dungeons with an NPC party": Duty Support (Lv15-17)

Shared machinery: Duty Support window (CT 2653/2654 REF, DawnContent list), CFNotify 388, instanced InitZone (verify `OF_DUTY` path), director (ContentDirector, objectives, timer), EObj doors/walls, boss arena, coffers and loot window, leave/exit, NPC party list inside the instance.

Sastasha (CFC 4, 65781) → Tam-Tara (CFC 2) → Copperbell (CFC 3); turn `OF_DUTY` on by default once Sastasha is playable end to end. Zero-input verification: TESTAID `/say duty start 4` path with frames per room; **OWNER**: open the Duty Support window and register.

## Later batches (outline)

5. Lv17-20: Grand Company (66216-66218, seals, rank), chocobo companion and saddlebag, retainers (Lv17: INFERRED, not checked in local sheets), Ifrit (CFC 56), hunting log and achievements (CT 1002/1011 candidates), challenge log.
6. Equipment depth: gear sets, repair/durability, materia, glamour/dye/plates, desynthesis, item sort, class change by weapon/soul crystal (rules-approved only).
7. Travel depth: flight on by default after 66060 (E17 code), dive, pillion, aether currents window, FATEs and level sync, treasure maps.
8. Larger duties: 8-player trials/raids, 24-player alliance list, Trust, duty finder roulettes.
9. Crafting and gathering, Gold Saucer/Triple Triad, housing, seasonal events, collections (orchestrion, mount/minion guides). Market board and PvP stay out of scope (single player) unless the owner wants an adaptation.
