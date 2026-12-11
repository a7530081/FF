# Native client integration

## 黑魔的入場流派

城鎮引路人可預覽星極砲擊的火系爆發、靈極冰嵐的範圍控場，以及雷脈游移的持續傷害。三派的局內起手均為暴雪，抽選偏好另列。選取流派後可展開自己的職業等級與前置條件允許攜帶的所有入場能力，再按出發。伺服器以與入場相同的授予程序產生唯讀清單。30、58、100 級角色在風切採石場得到的 10、18、23 項能力各自與其預覽逐項相符。[星極砲擊](../evidence/client/builds/astral_artillery.png) · [靈極冰嵐](../evidence/client/builds/umbral_tempest.png) · [雷脈游移](../evidence/client/builds/thunder_weaver.png) · [三次入場實測](../evidence/client/builds/check.json)

## 熱鍵列的 MP 消耗

會消耗 MP 的法術在原技能圖示左下顯示當下費用。數字直接來自伺服器該角色的 `skillManaCosts`，與施法扣費共用同一個計算。免費觸發時顯示 0，永久無需 MP 的技能不加數字。游標停在技能上可看已取得等級的技能效果、當前消耗與 MP 不足提示。中央仍顯示剩餘冷卻。[台服遊戲畫面導覽](https://www.ffxiv.com.tw/web/intro/guide/game_manual/view/index.html) · [採石場技能列實拍](../evidence/client/hotbar-mp/hearts.png)

100 級黑魔道士在採石場從熱鍵列實際施法九次，圖示數字逐一對應扣款。火焰從持有靈極心的 800 MP 變為用完後的 1,600 MP，火苗大火焰為 0，絕望消耗當下剩餘的 8,400 MP。[逐次施法](../evidence/client/hotbar-mp/check.json) · [冷卻與 MP 同框](../evidence/client/hotbar-mp/shared-recast.png)

## 小隊列表

左上小隊列表依台服 `PartyList.uld` 放置，採用本機表內的背景、HP／MP 量條與原職業圖示。每位玩家在自己的畫面置頂，其他成員沿用隊伍順序。點隊友能指定手動治療及乙太步的對象，點自己則恢復自我治療；敵方目標繼續保留。角色單獨行動時預設收起列表，可在戰術設定更改，偏好依角色存於此台電腦。非戰鬥區域若開啟單人顯示，只列角色姓名及職業，避免以估計值填入 HP／MP。現階段列表提供活躍成員選取；戰鬥復活和原版完整的隊員狀態圖列仍待擴充。[台服遊戲畫面手冊](https://www.ffxiv.com.tw/web/intro/guide/game_manual/view/index.html) · [原始 ULD 部件](../evidence/client/controls/party-source.json)

同一名幻術士先在中央林區單獨狩獵，切換單人列表，之後加入另一位玩家率領的托托・拉克小隊。實機驗證兩位玩家及兩名 AI 在列、自己置頂、由名單指定隊長後用熱鍵施放療傷，並保留原本選取的豹尾花。[混合小隊實拍](../evidence/client/controls/party-list-mixed.png) · [單人開啟列表](../evidence/client/controls/party-list-solo.png) · [正式客戶端驗收](../evidence/client/controls/party-list.json)

## 角色外觀、持弓與換裝

台服 32 組初始創角選單現有 132 個臉型選項及 1,509 個髮型選項。各部族共用部分模型，實際有 858 個不同身形與髮型的組合。硌獅族每款髮型遵照原表的指定臉型。咒術士、幻術士、斧術士及弓術士均逐項載入，再於相容臉型上拍攝每款髮型。美容師另外有 1,338 個按身分計算、需取得或解鎖的選項，創角仍遵照台服原表排除這些款式。可先執行 `tools/engine_route/prepare_creator_hairs.py` 增量轉製，再以 `check_player_races.py` 重跑畫面；更新權威設定後 `verify_creator_hair_catalog.py` 比對選項與原始表。[全表驗收](../evidence/client/creation/all-creation-hairstyles.json) · [原表取得條件](../evidence/client/creation/tc-hairstyle-acquisition.json) · [中原男性 53 款](../evidence/client/creation/races/0/hairstyles.jpg) · [硌獅男性 36 款](../evidence/client/creation/races/24/hairstyles.jpg)

有九個創角選項的部分髮骨端點名稱在原生骨架中缺失，轉製時將該處權重接回同名詞幹的原生關節。貓魅族女性兩個部族共用髮型 123；該模型有 33 個髮絲頂點指向缺失的骨骼，此處從同模型距離最短的有效頂點取回權重，最大距離 3.61 公分。模型、材質及紋理均取自台服；原作髮絲物理尚待另行驗證。[逐項骨骼記錄](../evidence/client/creation/all-creation-hairstyles.json)

創角角色依台服 CharaMakeType 列分開組裝。每列使用對應性別的四件 Race 種族服、原始身體骨架、臉部及髮型的 EST 部分骨架，以及持武器的 ATCH 插槽。身形共用模型的部族仍會讀取不同材質，例如敖龍族的臉部、裸露皮膚與尾部鱗片。每個完成的組合會以咒術、幻術、斧術及弓術角色輪流播放動作，並核對每個選項的模型和骨骼綁定。[台服創角選單](../evidence/client/creation/tc-creation-identities.json) · [部族原始材質](../evidence/client/creation/tc-clan-materials.json) · [中原女性四職實拍](../evidence/client/creation/races/1/comparison.jpg)

創角近景的髮片會讀取原生法線、遮蔽、粗糙度及 MTRL 的透明裁切門檻。中原男性髮型 4 的門檻為 0.75。原生貼圖保留髮絲紋路，髮卡正反面的受光使用本作近似算法。對照圖固定同一角色、髮色、姿勢和鏡頭。[材質比對](../evidence/client/creation/hair-4-comparison.jpg) · [相同鏡頭的測量](../evidence/client/creation/hair-material.json)

弓術士起始武器為台服 Item 1889「風化短弓」。持弓時原生 `2bw` 插槽在左手，`qvr` 插槽將箭袋掛在背部。弓的 `atr_arrow` 原始網格提供箭身。強力射擊、直線射擊、毒咬箭及猛者強擊使用各自 Action → TMB → PAP；三種射擊會在 C043 時段隱藏弓上的箭，時段結束後重新顯示。C043 記錄的是移除屬性，對應到箭身的判斷取自已命名的模型部分及射擊時機。專屬弓弦骨架的連續形變仍待還原。[持弓／箭袋與時段](../evidence/client/starter-arc-source.json) · [九個 GPU 動作樣本](../evidence/client/starter-arc-motion/playback.json) · [台服弓術指南](https://www.ffxiv.com.tw/web/intro/guide/battle/bard/)

在原先中原男性外的 31 個創角選項，五件低階掉落外觀已用對應體型的 MDL 或原生 PBD 轉換。厚織背心、風切護衣、巡徑短靴及兩種首飾均能套用。另有 28 把武器與 2 面盾牌沿用原模型和各體型的武器插槽。共用武器會保留插槽的尺寸、位移與旋轉。已編譯的舊衣櫥共 243 件，其中 208 件的其他體型外觀仍待轉換；這些穿戴交易會保留該族既有外觀。重建腳本是 `tools/engine_route/prepare_race_gear.py`。[四個體型換裝比較](../evidence/client/creation/race-gear/sampled-equipment.jpg) · [31 列穿脫實測](../evidence/client/creation/race-gear/wearables.json)

## Combat controls and targets

At permanent level 50, both Thaumaturge and Black Mage receive 乙太步 (PvE Action 155) on entering a run. Select a living party member in 戰術 → 隊員目標. With AUTO off, pressing the hotbar icon before selecting anyone opens the picker. The tactics action and the hotbar each send the chosen member's ID to the authority. A valid use moves the caster to the ally, preserves the selected enemy, and starts the native 10-second recast. The authority checks Bind, a 25-metre range, geometry and line of sight. [Taiwan job guide](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/) · [Local source audit](../data/jobs/blackmage-source-audit.json)

When the Central Shroud practice spear's 鬥氣波動 hits the player, the HUD adds the native TC Status 13 icon next to the player's name. The practice duration is five seconds. The visible countdown follows the authority's start and expiration ticks and disappears when the status ends. A GPU run with a new Conjurer saw all five seconds, the original 48 × 64 HD artwork and the empty HUD slot after expiry. Run `python tools/engine_route/check_player_bind.py --render` to repeat the walk and local encounter. [Native icon](../evidence/client/status-icons.json) · [Rendered hit](../evidence/client/controls/player-bind-active.png) · [After expiration](../evidence/client/controls/player-bind-cleared.png) · [Authority and HUD observations](../evidence/client/controls/player-bind.json)

The GPU check used an isolated level-50 Black Mage career and four player sessions in a live duty. The Black Mage used the tactics button and the hotbar to follow the same player to two distinct positions. Both command results carried Action 155, preserved a living enemy target and started 600 ticks of personal cooldown. The same check passed headless, and the two-owner Cure test still passed with the shared recipient picker. [Rendered results](../evidence/client/controls/aetherial-step.json) · [In-game party picker](../evidence/client/controls/aetherial-step-party.png) · [Cure regression](../evidence/client/controls/battle-hud-headless.json)

The AUTO button next to HP toggles the current character's automatic combat. The same control in the field toggles engagement by proximity and remembers that preference across travel. An illuminated green indicator means enabled. A hollow gray indicator means disabled. With AUTO off, click a learned skill icon to use it. The native action-bar gear opens burst policy and manual actions, including the healing recipient. The centered number on a skill tracks its recast. A cast readout appears while the character is casting. The two-owner check covers both AUTO directions, repeated clicks, field persistence and casting Cure on the selected ally. [Control checks and screenshots](../evidence/client/controls/battle-hud.json)

The target gauge shows the selected enemy's name and current/max HP. Its right side shows the enemy's locked cast target while it winds up and the current highest-enmity character between attacks. Their HP follows the combat snapshot. The collapsible enemy list supports selection during hordes. The client uses the local TC TargetInfo and EnemyList ULD rectangles. Positioning and display colors are adapted for this client. [Official TC screen guide](https://www.ffxiv.com.tw/web/intro/guide/game_manual/view/index.html) · [Source regions](../evidence/client/controls/target-source.json) · [Two-owner field-horde captures](../evidence/client/controls/target-hud.json)

Each enemy-list row reports that enemy's enmity toward the viewing player. The TC `EnemyList.tex` atlas supplies all four original 24 × 24 symbols in `enemylist.uld` part list 2. Indices 0 through 3 contain a green circle, yellow upward triangle, orange downward triangle and red square. Red identifies the authoritative enmity leader. A special attack that targets someone else can change the target bar while each player's enemies retain their personal enmity symbols. Missing threat data or a missing viewer entry leaves the symbol blank. [TC screen guide](https://www.ffxiv.com.tw/web/intro/guide/game_manual/view/index.html) · [Official Lodestone guide](https://na.finalfantasyxiv.com/uiguide/know/know-hud/hud-name.html)

The server supplies the current enmity amount of every living participant for each hostile enemy. The standalone client changes to yellow at 50% and orange at 75% of the leader's amount. These two breakpoints adopt a player's observed estimates. The official guides describe enmity and the red indicator without specifying numeric cutoffs. The regression check uses four independently authenticated characters, with two tank players alternating Tomahawk and Heavy Swing against the same dungeon enemy. Run `python tools/engine_route/check_enmity_list.py --render` against the rebuilt Release server. [Player observations](https://na.finalfantasyxiv.com/lodestone/character/14271618/blog/4314699/) · [Recorded values and four screenshots](../evidence/client/controls/enmity-list.json)

Reproduce with `python tools/engine_route/check_combat_controls.py --render` and `python tools/engine_route/check_target_hud.py --render` using a current Release server build. Each command starts its own loopback server and uses new accounts in a disposable save.

## Town journals and source cinematics

From a starting city, use **任務日誌** or **J** to see the next main scenario, currently tracked objective, chapter list, completed quests and class quests. The contact view names the original NPC and territory. Source dialogue is expandable. The town guildmasters also accept hand-ins in person. Finishing a quest with a playable excerpt starts the scene. **Esc** skips it and **已完成** allows replay. The authority checks source NPC IDs, progress, class requirements and combat objectives on every command. Unlocks and class study belong to the selected character.

Each of the twelve story chapters has a playable excerpt. The three starting cities use their own quest, CUTB, character skeleton, PAP gestures and TC quest dialogue. Eleven further excerpts cover 2.5, 3.0, 3.1, 4.0, 4.2, 5.0, 5.3, 6.0, 6.4, 7.0 and 7.3. These bind the C048 subtitle and C010 body gesture of the same original CUTB actor to the corresponding ENpcBase character and PAP animation. The background uses a native loading illustration for a territory named in that CUTB. Camera composition and reading time are adapted for the standalone client. Most indexed scenes still await conversion, including their original camera timelines, lip sync and voiced audio. See the [rendered chapter and replay checks](../evidence/client/story/client-render-check.json), [chapter source bindings](../evidence/client/story/chapter-cinematics.json) and [city source bindings](../evidence/client/story/guild-cinematics.json).

Run `python tools/engine_route/check_story_play.py --render` after building the Release server. The check creates a disposable save and starts a loopback authority. It plays through three real opening hand-ins and tests the remaining chapter replays with an in-memory journal history.

## Ul'dah town on the original territories (2026-12-04)

Ul'dah-born characters now walk the full Steps of Nald (TerritoryType 130, bg w1t1) and Steps of Thal (131, w1t2) instead of the cropped 11 x 15 m district. `TerritoryTown.gd` streams the converted scenes (`TerritoryStream.gd`), collides with the baked PCB collision through a GDScript port of the authority's mover (`TerritoryCollision.gd`) and keeps SafeTown's interface, so the town menu, gear room, journal, duty entry, residents and close-ups work unchanged. Limsa Lominsa and Gridania still use SafeTown. Pipeline and port details: docs/territory-pipeline.md, "Client integration".

- **Entry.** Normal flow (session, character creation or selection, town). A loading screen covers the town until the collision pack is indexed (worker thread) and the cells within 96 m are attached; the 130 loading screen lasted 1.5 s in the first rendered runs and 8.6-15.1 s in r2-r5 and the Toto-Rak rerun (character creation to playable 9.6-16.5 s); the increase is unexplained (other agents' builds and Godot runs shared the machine, not measured). A first visit to 131 took 0.65-8.0 s, later switches 0.02 s.
- **Position source.** The authority's `state.territory`: `town-move` input, local prediction on the same collision rule at 4.5 m/s, reconciliation to `territory.self`. The authority decides exits: 130 <-> 131 transfers to the paired PopRange, the 2377075 exit enters Western Thanalan (140) (since 2026-12-05 the authority's seamless field world, `state.world`; Main has no presentation for it yet and shows the dungeon page, see gaps) and returns at PopRange 2377077, and the 141 exit (2377056) is refused (`destination-not-built`, hint "前往中薩納蘭（尚未開放）"). The client changes scene when `territoryId` changes. Without `state.territory` the client walks locally with its own ExitRange trigger.
- **Spawn.** The authority's spawn, world (-47, 4, -136) (SafeTown local (0,0,5) through the district frame). The client earlier spawned at the plaza aetheryte PopRange 3693863; that is no longer used with the authority.
- **Stations.** Quest, gear and route residents stand at the authority's station points (SafeTown points through the district frame; not original NPC placements) and open with E when the authority reports `inRange`. The aetheryte menu (explore, horde) opens within 6 m of the original plaza crystal (LVD_aetheryte_01, about 100 m from the spawn); the authority's aetheryte point next to the spawn has no crystal and is not used.
- **Others.** Other characters in the territory are drawn from `territory.people` through `SnapshotBuffer`.
- **Camera.** Orbit camera with occlusion against the collision (ray from the character's head) and a ground clamp to the floor below the camera; the resident close-up uses the same occlusion.
- **Music.** `NativeMusic.enter_territory` on entry and on every transfer, `update_listener` every frame, `leave_territory` on leaving; BGM 44 by day at the spawn.
- **White polygons.** `lod_dummy*.mtrl` surfaces are hidden (`hide_lod_dummy`); before/after shots in evidence/territories/w1t1/lod-dummy/ show the white quad gone and the wall behind it.
- **Toto-Rak.** The default route streams the original f1r1 scene and loads its collision when the route view carries the f1r1 binding; enemies and companions are drawn at the snapshot `y`, the own character on the floor near its authoritative `y`.

### Verification

Rendered (Godot window, isolated local authority on port 17433, `tools/perf/Run-TerritoryTownCheck.ps1`, `tests/client/TerritoryTownCheck.gd`): one character per exit created through the normal flow, scripted walks along exported A* node routes driving Main's own `_move_in_town` (input to the authority plus prediction), each leg starting from a fresh character at the authority spawn. Final run `evidence/territories/w1t1/town-client-r5/check.json` (+ screenshots; server Release built 2026-12-05 00:56 from the same CharacterMover as the client port), no problems reported:

- Exits: 7 of 7 with the expected outcome and no stuck segment. Five 131 transfers arrive 0.0 m from the paired PopRange (0.055 m for 2377064), each followed by a walk back into 130. The 140 exit hands over to the seamless field world (territory 140, w1f1) and `field-leave` returns 0.0 m from PopRange 2377077. The 141 exit is refused with the hint.
- Music BGM 44 at the spawn and after every transfer. Quest, gear, route and aetheryte stations open with the authority's `inRange` (station menu screenshots), the journal opens, the camera eye is clear at the plaza, another character created through the API is drawn moving.
- Toto-Rak entered with `thm.foundation` from town: f1r1 streamed, collision ready 1.4 s after `enter`, own drawn y within 0.039 m of the authority. The r5 screenshots were taken before the f1r1 base pack (which holds the terrain plates) attached and show no floor; the rerun `town-client-r5-totorak` waits for it: base attached 8.6 s after `enter` (1.6 s in a standalone stream), after which the floor is drawn (`totorak-before-base.png`, `totorak-walk.png`).
- Prediction error against the authority: steady held direction median 1.7 cm, p95 3.9 cm, max 0.12 m; scripted route steering median 0.27 m, p95 0.59 m.
- Frame times (vsync off, RTX 4090, 1440x900): walking medians 7.4-11.5 ms, p99 9.5-17.7 ms per route, 0-1 hitches per route except the 140 leg (3 hitches, one 7.96 s frame when Main falls to the dungeon page for the unpresented field world); no hitch during a cell attach while walking; entry 1 hitch (68 ms) in a frame that also attached a cell, but the attach itself took 0.8 ms (every hitch frame with an attach spent under 1 ms attaching; the 180-250 ms frames in the reset phases are character creation); Toto-Rak walk median 6.1 ms, p99 16.9 ms.
- Drawn feet against the pack floor: median 0, p99 0.1 mm, 24 of 38k samples above 5 cm, all on the stair landing below the route station (world about (-48.2, 5.0, -144)), where prediction was briefly 1 m off the authority (max 1.0 m). The same 1.0 m maximum occurred in r3, r4 and r5 (3 of 3 runs with the current mover rule) against 0.13 m in r2: reproducible and new with the rule change.

**2026-12-05 reruns, r6 and r7.** Both used the server Release build of 02:16, the shared `LoadingCover`, the stair predictor fix and the field client. Neither reported a problem: 7 of 7 exits, all stations, music, and the Toto-Rak f1r1 route.

- **141 exit.** The authority now enters the seamless field w1f2 (141) through the 2377056 exit instead of refusing it. The client hands over to it with the generic bound-territory loader. The check leaves at once; the 141 field itself is not checked.
- **Town load.**
  - In r6 no other Godot process was running at the start. The 130 cover was down 3.1 s after creation and the character was playable 4.0 s after creation. The first 131 visit took 9.3 s.
  - In r7 another agent's Godot client was running. The cover took 8.7 s, playable after 9.4 s, and the first 131 visit 2.9 s.
  - So the 8.6-15 s of r2-r5 follows load from other processes on the machine (the loader's worker tasks compete with them), not a client regression. A run with nothing else on the machine has not been possible.
- **Leaving a field mid-load.**
  - In r6, leaving the 141/140 field right after the hand-over froze one frame for 9.0 s and 4.5 s. Freeing the stream waited for every queued cell build behind the process-wide build lock.
  - Fix: `TerritoryStream.retired` makes queued and running tasks skip their remaining builds. In r7 the largest frames on those legs were 248 ms and 351 ms.
- **Stair landing.** The drawn-feet probe still reports 1.0 m on the stair landing (9 samples above 5 cm in r6). This is the centre probe during the mover's ring hold, plus the one-tick lead over the 1 m drop described above.
- **Toto-Rak.** The duty loads behind the cover (`totorak-before-base.png` shows the cover text over black). Base attached 6.5 s after entry, collision 0.63 s. The walk screenshot shows the floor with a telegraph decal lying on it. Decal height against the floor was not measured numerically, and the enemy snapshot `y` was 0.0.

Run history: `town-client-r2` (old mover rule, fixed walker) also passed all exits and stations; `town-client-r3` used the new client port against the pre-change 23:08 server build and timed out on the 141 leg and on exit 2377068 at (-16.72, 8.0, -111.27), next to the known snag (-17.46, 8.01, -111.28), with route prediction error median 0.70 m: client and authority rules disagreed. `town-client-r4` (rebuilt server) fixed both and exposed the seamless-field hand-over and a Main bug (a legacy Toto-Rak scene built for an empty route was reused for the f1r1 route; fixed in `_load_dungeon`). Earlier `town-client`, `town-client-services*`, `town-client-debug1`, `town-client-trial2` and `town-client-auth-trial1..4` are trial runs; their prediction figures (0.6-0.9 m) were inflated by a walker bug (the scripted input used a near-zero frame time) and auth-trial2/3 ended in the TerritoryStream crash fixed since. Station opening was flaky before the 3 s `inRange` wait (gear failed in 2 of 4 runs); it passed in r2, r4 and r5.

Engineering: `tests/client/TerritoryCollisionCheck.gd` (port equivalence, 0 of 15,760 mismatches per territory), `tests/client/TerritoryLodDummyCheck.gd`, MotionSmoothingCheck and MotionIntegrationCheck pass (rerun after the last Main.gd change). TownPassageCheck skips Ul'dah (no gate corridor; covered by the town check). ClientRunCheck, check_duty_builds and TownOriginCheck walk to the route point along `TerritoryTown.path_to` and accept territory music; they were parse-checked only, not rerun against the full town. check_town_district, check_duty_clear, check_player_jump, check_town_daylight and the PerfProbe town phase were not touched or rerun.

### Known gaps (what still looks or behaves wrong)

- Station residents are at the authority's SafeTown-derived points, not original ENpc placements. The route point (-47, 4.1, -147.9) is on a floor the walk graph does not connect to the spawn; it is in range only from a stair landing 0.98 m away, and the conversation close-up there looks into a wall. ENpc/EObj models of the original town are not placed.
- Prediction under scripted steering stays at median 0.27 m (direction changes every ~0.1 s, so reconciliation waits); a steady held direction is 1.7 cm. On the stair landing below the route station prediction and the authority disagree by up to 1 m for about 20 frames. Cause (2026-12-05, `work/territory-client/stair-repro/`): not a port difference (the GDScript mover equals C# there). The mover holds the character on the 0.15 m support ring for a few ticks, then drops it off the ledge with a 0.185 m down-resolve push: 1 m in y and 0.25 m in XZ in one tick. `LocalPredictor` extrapolated that discontinuity (including y) and pushed the blend below the floor. Fixed client-side: with a collision mover the predictor no longer extrapolates the authority's vertical velocity or any horizontal velocity above 0.2 m per tick. Simulated worst error 1.7/2.5/3.3 m -> 1.05/1.08/1.11 m at 1/2/3 ticks latency (6 ms frames); the remaining ~1 m is the inherent one-tick lead over a 1 m drop. The 1.0 m `floorErr` of r3-r5 is the check probing only the centre during the ring hold. Rendered result: r6/r7 still show 1.0 m `floorErr` and about 1.04 m prediction error on the landing for a few frames. The visible maximum is unchanged; what remains is the mover's single-tick drop itself. The authority's known snag at (-17.46, 8.01, -111.28) on the route to exit 2377068 stopped auth-trial1 and r3 (client stuck at (-16.72, 8.0, -111.27)); it did not stop r2, r4 or r5 (hit in 2 of the 5 runs that walked that route; r3 ran a newer client mover against an older server build, auth-trial1 had matching builds).
- Client prediction requires the server Release build to carry the same `Reimagined.Geometry.CharacterMover` as `TerritoryCollision.gd`. A mover change without a server rebuild and a re-export of the port vectors breaks prediction and exits (r3).
- Western Thanalan 140 (r4/r5 state): Main had no presentation for the seamless field world and showed an empty dungeon page, with a single 7.4-8.0 s frame at the switch (`_load_dungeon` with an empty route). Superseded on 2026-12-05 by the field presentation below ("Seamless field 140"); the 8 s frame is gone with it.
- The authority's aetheryte station point is next to the spawn without a crystal; the client opens the aetheryte menu at the original plaza crystal instead (about 100 m away).
- Lighting is the old town sun/sky/fog set-up, not native lighting or weather; no doors, VFX, water shader or emissive crystal; draw calls are high (see the streaming loader section).
- Toto-Rak on f1r1 had no loading cover in r5 (the party stood over empty space for 8.6 s). Since 2026-12-05 every bound territory (f1r1, w1f1) loads behind the shared `LoadingCover` (see "Seamless field 140"); a rendered Toto-Rak rerun with the cover is listed there under what was and was not rerun. Many floor surfaces fall back to an untextured material (183 fallback surfaces; white in a standalone render `evidence/territories/f1r1/lod-dummy/after-top.png`, flat olive under the dungeon fog in game): a scene pack or material issue to trace in the pipeline. Traced and fixed on 2026-12-05 in `NativeBgMaterial.gd` and routed through `TerritoryStream.gd` the same day, see "BG material variants" below (standalone renders only; the game client was not rerun).
- Toto-Rak: (r5 state; since 2026-12-05 decals take the collision floor near the server's warning height, `_decal_height`) telegraph decals were drawn at local y 0 and could sink into or float above the original floor; the own-character height was checked only on the arrival floor (enemy snapshot y was 0.0 in every run); the arena reads dark green under the old Toto-Rak environment; door states are not modelled. Duty entry in the check uses the `enter` command, not the route station button.
- Not exercised in the rendered check: mounts in town, the town-entry camera, story cutscenes and the conversation close-up at each resident.
- Textures decoded by TerritoryStream are cached process-wide and never released.
- No human playtest. This is not a complete town.

## BG material variants (2026-12-05)

Details, census and evidence: docs/territory-pipeline.md, "BG material variants", "Colour convention" and "TerritoryStream integration".

- **What changed.**
  - `NativeBgMaterial.gd` has `classify(source)`, `build(source, loader)`, `fallback(source, old, albedo)`, `variant_keys()` and `warm_shaders()`. One `VARIANT_CODE` shader is compiled into 12 variants (layer mode × vertex paint × alpha test), created once and shared, with one ShaderMaterial per source material.
  - The rules come from the installed bg.shpk/bgprop.shpk bytecode: one layer unless `b616dc5a` selects the vertex-alpha or height blend, additive vertex paint for `4f4f0636=bd94649a`, and alpha test at `29ac0223` for `a9a3ee25=72aaa9ae`. bgprop is drawn like a one-layer bg.
  - The legacy squared `CODE` is removed.
- **Colour convention.** The adapter no longer squares the albedo.
  - The store holds the native encoded texels.
  - The native shader's square is its decode to linear, and this gl_compatibility set-up already decodes ALBEDO, lights it and encodes the result: a lit 0.5 reads 0.255 / 0.502 / 0.686 at light 0.25 / 1 / 2.
  - Squaring therefore decoded twice. Flat lit quads with real textures match the single-decode value within about 0.04 when plain and come out at about half when squared.
  - The vertex-paint and layer formulas stay in the shader's own encoded space.
  - Today's dark brick walls in the town were this double decode; the tan surfaces the user has seen were already plain. No light or exposure change is needed (exposure 1.0).
- **Where it is live.**
  - `TerritoryStream.gd` (Ul'dah 130/131, the fields, Toto-Rak f1r1) and `NativeBgMaterial.apply()` (NativeScene: SafeTown Limsa/Gridania, QuarryScene, TrialField, the legacy Main scene).
  - The TerritoryStream diff is confined to material code. Height-blend normal maps load uncompressed RGBA8 from the PNG under the process-wide texture cache with key `path|rgba`. `retired` and the texture cache are unchanged.
- **Standalone results through TerritoryStream itself** (`tests/client/BgColourConventionCheck.gd`, `evidence/territories/bg-variants/colour/`; not the game client):
  - Fallback instance-surfaces in the loaded area: w1t1 4,761 → 37, w1f1 3,476 → 5, f1r1 847 → 3. The remainder is water/river neutral, crystal diffuse and verticalfog hidden.
  - The town keeps its look with the brick walls in the same tan as the pillars, and is slightly brighter (luma .34 → .38 at the arrival). w1f1 looks as before. The Toto-Rak white floor disc is gone.
  - Texture memory after load: w1t1 98.9 → 125.7 MB, w1f1 57.3 → 237.2 MB (6 uncompressed height maps 83.9 MB), f1r1 42.0 → 44.7 MB.
  - Largest per-frame attach, over all runs with 4–8 Godot processes listed: w1t1 2.3–4.8 → 3.2–7.0 ms, w1f1 4.0–18.2 → 2.5–8.3 ms, f1r1 0.9–3.4 → 5.1–9.6 ms. On f1r1 the first cell after the first draw also spiked to 60–120 ms in two of four runs. The 2 ms budget is checked between groups.
  - The first draw of the variants compiles once per process: 37–254 ms with a warm driver cache, up to 1.27 s cold.
  - The plain w1f1 wide view shows teal patches under thinned foliage. They are terrain-plate vertex paint (bluish vertex RGB) drawn by the confirmed native formula, not water.
  - w1t1 stream flight: before-then-after pairs gave p95 12.0 / 12.6 → 16.0 / 16.6 ms, but the reversed pair gave 15.5 → 16.0 ms. The regression is therefore not confirmed: other agents' Godot instances varied between runs. No hitches and no problems in any run.
- **For the client agent.**
  - The first-cell compile spike is expected to fall behind `LoadingCover`; that was not checked in the client.
  - API changes in `TerritoryStream.gd`, which matter for any subclass or override:
    - new stats `heightTexturesLoaded` and `heightTextureBytes`;
    - new signatures `_bg_materials(folder, sources)` and `_fallback(old, folder, uri, sources)`;
    - new functions `_sources(folder)` and `_height_texture(path)`;
    - removed `_opaque_fallbacks` and `_shader`;
    - `NativeBgMaterial.CODE` is gone.
    `bg_fallback_opaque` still works.
  - Seamless 140/141 hand-over: w1f1's field-only variants first compile when the field streams in. Without a cover that is a hitch of about 60–250 ms warm and over 1 s cold (unverified).
  - CRLF line endings in `NativeBgMaterial.gd` once silently broke every variant. `variant_shader()` now normalises line endings and pushes an error if its defines are missing.
  - `evidence/territories/w1t1/lod-dummy/` frames were overwritten by a rerun with the new materials.
- **Still on fallback.**
  - water.shpk and river.shpk: no albedo map exists; drawn as a labelled neutral tone.
  - crystal.shpk: drawn as ColorMap0 diffuse; the native shader adds a cube environment reflection.
  - verticalfog.shpk and lightshaft.shpk: not drawn.
  - The anti-tiling key `36f72d5f` is drawn without its noise.
- **Unverified.** The game client was not run, and there is no comparison with the original game. The NativeScene consumers become brighter and were not rendered. Distant foliage thins under the 0.5 alpha test.

## Seamless field 140 (Western Thanalan, w1f1) and the loading cover (2026-12-05)

The authority's seamless field world (docs/server-v31.md, "Seamless open field: Western Thanalan 140") is drawn on the existing combat page. There is no field page and no page switch when a fight starts. Main code: `_in_world`, `_world_route`, `_load_dungeon` (generalised to any route with a `collision.bgName` whose packs exist: f1r1 and w1f1), `_world_monster_rows`, `_refresh_world_ui`, `_leave_world`, `_dungeon_predict_move`, `_decal_height`; new `LoadingCover.gd`; `EncounterView.extra_rows` / `preload_keys`.

- **Hand-over.** When `state.location` becomes `field` with `state.world`, the client builds the route `world` with `collision {bgName: w1f1, territoryId: 140, origin 0}` (combat frame = FFXIV world metres) and the place name from `/api/adventure` fields. It streams `territories/w1f1/scene` through `TerritoryStream` and loads the w1f1 collision for prediction. The town is freed when the page changes.
- **Loading cover (`LoadingCover.gd`, shared by town, field and bound duties).** The cover goes up on every scene change and stays up until the collision is indexed and the base pack plus every cell within 96 m of the arrival are attached (`LoadingCover.cells_ready`; the town uses the same rule). Behind it, the stream focus is the authority's position, not the drawn actor, which may still carry town coordinates. Movement input is held (zero move streamed). On a world arrival the client also sends one zero move, meant to stop a town walk continuing into the field. Its effect is unconfirmed: in t6 the first arrival still lay 1.8 m west of the PopRange (see the findings). Bound duties (Toto-Rak f1r1) go through the same cover, so combat is not shown before the floor exists. Each cover logs `{title, seconds, cellsAttached, reason}`.
- **Plates in cells.** The w1f1 pack was rebuilt with terrain plates moved into the 128 m streaming cells (docs/territory-pipeline.md, "Plates in cells"; load 320 m, unload 420 m). The base pack is 15 groups and 46k triangles.
- **Movement.** Own character with the same prediction as the dungeon (`LocalPredictor`) and the w1f1 `TerritoryCollision` mover (`_dungeon_predict_move`). Orbit camera (right-drag, zoom, reset) with collision occlusion and floor clamp; default offset (0, 3.6, 7.2). Companions and monsters move through `SnapshotBuffer` at snapshot `y`.
- **Monsters.** `state.world.monsters` (listed within 70 m) are drawn as idle entities through `EncounterView.extra_rows`. Engaged ones come from `state.combat` with the same ids. Models come from `state/conversion-cache/territory-monsters/w1f1/enemies.json`, merged into the existing model lookup and preloaded on loader threads behind the cover. Names are taken verbatim from the authority (TC BNpcName). The initial facing is the server's. Idle, move and death clips play where converted; `MonsterHitReaction` is not enabled.
- **Combat in place.** Targeting a monster (`target`) starts the fight where it stands. The existing auto-casting presentation, target bar, numbers and spell chain run unchanged, and the page stays the same.
- **Music.** On the field, `NativeMusic.enter_territory("w1f1", 140)` runs once per arrival, when the cover is down and the own actor stands within 3 m of the authority. `update_listener` then runs every frame with `world.inCombat`.
- **Leaving.** The field button "返回烏爾達哈" sends `territory-leave`. It is hidden in combat. Within 12 m of an exit a hint names the destination ("（尚未開放）" for unbuilt ones, "（戰鬥中無法離開）" in combat). Walking into ExitRange 2369965 returns to 130 at PopRange 2377077 through the authority.

### Verification (rendered, `tests/client/TerritoryFieldCheck.gd`)

The check runs with `tools/perf/Run-TerritoryTownCheck.ps1 -Script TerritoryFieldCheck.gd`, on private port 17437, against an isolated authority. Output goes to `evidence/territories/w1f1/<label>/check.json` plus screenshots.

The flow is:
1. Normal character creation.
2. Walk the exported route to the 2377075 gate.
3. Hand-over.
4. Walk to the nearest passive monster, target it and wait for the kill.
5. Walk across cells.
6. Leave with the field button.
7. Walk out of the gate again and back in through the field ExitRange.

Field walks use an A* path over 0.5 m mover edges walked in 0.075 m authority-tick steps (`field_path`). They send through Main's own `_send_move`. If the authority stops making progress, the walker backs off and re-plans around the stop point.

`field-client-t6` (server Release built 02:16 after the 02:05 server change; no other Godot process at the start or the end; other agents' dotnet processes were running). Every step passed. The only reported problem is the music range mismatch below.

- **Gate and hand-over.** Gate walk 43 s. The cover came down 7.8 s after the hand-over on the first arrival (27 cells attached) and 2.6 s on the second.
- **Companions.** Three companions (MRD, CNJ, ARC, from the 02:05 CompanionPlanner) were drawn on both arrivals. 11 monsters were drawn.
- **What a player sees** (screenshots in the run folder, checked by eye):
  - `arrival.png`: the gate plaza of Western Thanalan under the town sky, with the party of four.
  - `monster-fight.png`: the target bar (星點栗鼠 95/95, enmity on the player) during the fight. The monster itself is out of the default camera frame behind props.
  - `cells-end.png`: the ladybug model standing on the terrain with its plate 花甲蟲 95/95, continuous terrain to the horizon, and the ability-choice drawer open.
  - The log line after engaging reads "敵方增援出現" (the dungeon wording).
- **Fight.** The idle chipmunk m140.3926382 (BNpcName 262, m0002 b0002 v2) was drawn with its model and the authority's name, fought in place (0 page changes) and killed in 30 s by the level-1 party. Clips: move and death.
- **No attack clip.** The authority emitted no `enemy-telegraph` or `enemy-attack-resolved` for the engaged monster during the 30 s fight (`enemyEvents`: spawned, defeated, removed). The binding's `defaultRelease` `cbbm_atk1` therefore had nothing to play. Whether field monsters attack at all is a question for the server; t5's ladybug fight (15 s) played no attack either.
- **Cell walk.** From (435, 157) to (352, 102), all 7 legs reached with no re-plan, crossing the x = 384 and z = 128 cell boundaries. Cells went from 30 to 33; none dropped or unloaded.
- **Leaving.** Leave by the field button: back in town 0.14 s after the press. Walk back from the arrival PopRange into ExitRange 2369965 in 2.5 s; the character arrived in 130 at (-171.65, 13.99, -14.04).

Frames (vsync off, RTX 4090, 1440x900):

| Phase | Median | p99 | Max | Notes |
|---|---|---|---|---|
| Hand-over (behind the cover) | 8.8 ms | 15 ms | 34 ms | |
| Page-switch frame (in the gate-walk phase) | | | 548 ms | Behind the cover, first visit only; second hand-over max 33 ms. Not profiled. 335-540 ms in t2-t5. |
| Cell walk | 20.2 ms | 28.4 ms | 177 ms | 1 hitch, no cell attach in it; largest attach 0.86 ms |
| Approach | 15.8 ms | 22.7 ms | | |
| Fight | 18.3 ms | 25.4 ms | 65 ms | |

- Prediction on the field walks: median 0.13 m, p95 0.55 m (scripted steering at every waypoint).
- Drawn feet against the floor: p99 1.6 cm, max 0.26 m.
- t5, the same route stopped by a mover dead stop, had a 2.8 m feet/prediction error for 4 frames at a 3 m ledge drop near (417, 92, 168).

Memory (Godot monitors):

| | Texture | Static | Video |
|---|---|---|---|
| Town | 532 MB | 554 MB | 573 MB |
| Field arrival | 1003 MB | 782 MB | 1062 MB |
| After the cell walk | 1093 MB | | 1157 MB |
| Back in town | 1084 MB | | |

Textures are never released (process-wide cache, see the streaming notes). No cell unloaded: the 120 m walk stays inside the 420 m unload radius, so unloading in the field is not exercised.

Run history:
- **t1:** first arrival. The walk back through the exit worked from the arrival point.
- **t2-t4:** the walker sent unawaited `_command("move")` calls every few frames. These queue on the single move lane, so the authority executed directions from seconds earlier: it sent east and moved west. Their walk and prediction figures (prediction median 0.63 m) are artifacts and are not cited.
- **t5:** the first run on `_send_move`. Both ways out worked. The original westward cell route stopped at an authority mover dead stop at (386.10, 83.45, 161.44).
- **t6:** follows the t3 authority trail instead.

Fixes that came out of these runs:
- **Listener position.** t1 found the music listener using the actor's town position; the listener now waits for placement.
- **Second-arrival music.** t2-t5 found the second arrival silent (base 1036) although the authority reported range 4083218.

### Findings for the server / shared code (reported, not patched)

- **MapRangeBGM cylinder size differs between client and authority.** `TerritoryMusic.contains` treats the unit cylinder as radius 0.5 (docs/territory-music.md, assumed). `FieldWorld.FieldMusicRange` and the ExitRange code use radius 1. The arrival PopRange (461.61, 95.874, 158.4) is at local radius 0.504 of zone-in range 4083218, so the client says outside and the authority says inside. The first arrivals matched only because the leftover town move carried the character 1.8 m west, to local radius 0.42, before the first evaluation. Every second arrival stands exactly on the PopRange and stays silent: t6 reports this as its only problem (client '' against the authority's 4083218). Which scale is right is not verified against the native volume. Two things point to the authority's radius 1 as the likelier one. The client's own ExitRange test in `TerritoryTown.gd` also uses the [-1, 1] unit volume, and exits trigger where the authority says. A zone-in-only range that excludes its own zone-in PopRange, as radius 0.5 does, would never apply. Changing `TerritoryMusic` would alter every territory's music, so it is left to the music owner. The check now records the client and authority range per arrival and reports a mismatch.
- **Mover dead stops on w1f1 slopes for player-driven input.** These still reproduce on the 02:16 build. The server's "Mover snag fix" validates walk-graph edges at 0.075, 0.05 and 0.02 m steps, but free player steering off the graph still hits stops. Reproduction:
  - `work/territory-client/snag-repro/snag_probe.py <url> t5-trail.json` against the Release server follows the t5 authority trail and dead-stops at the first point below.
  - `Snag3.gd` and `Snag5.gd` (headless Godot, w1f1 rcol) show the same on the port.

  The port gives the same result as the authority at each point:
  - Walking at 4.5 m/s (0.075 m per tick) the authority dead-stops at (421.27, 93.82, 169.52) heading (-0.87, -0.49) and at (422.25, 94.19, 168.56) heading (-0.99, 0.14), and stays stopped while input continues.
  - The stop depends on the step length: at the first point 0.05 m and 0.02 m steps pass and 0.075-0.1 m steps stop.
  - Walking west from (430, 158.4), the authority slides to (423.03, 160.52) and stops.

  A player at walking speed meets these. The client cannot work around them.
- **An engaged field monster did not attack during a 30 s fight (t6).** `combat.events` held only spawned, defeated and removed for it, with no `enemy-telegraph` or `enemy-attack-resolved`. The contract gives every placement a `field-strike` with a 3 s recovery. t5's 15 s fight also played no attack clip, but its events were not recorded.
- **The authority carries the town move across the transfer.** The first field arrival lands about 1.8 m west of the PopRange (459.8 instead of 461.61) in every first arrival of t1-t6. The cause is unconfirmed: it was not seen on t5's second arrival, and the client's zero move did not remove it in t6. It may be the 24-tick move keep-alive.
- **The authority has no "client loading" hold.** The field ticks behind the cover (monsters roam, an aggressive monster could engage).
- **`state.mode` is absent in field state.** The documentation says "field"; the client keys on `location` and `world`.
- No path or route helper exists for automated walkers.

### Not yet done / known gaps

- No cell unload has been seen in the field.
- The first-visit page-switch frame (0.55 s, behind the cover) is not profiled.
- Field lighting is the town sky and Ul'dah fog, not native.
- Mounts in the field: presented since the 2026-12-05 client round (see below).
- No attack clip has been seen.
- Original NPCs, doors and water are not in this round.
- Textures are never released.
- Field monster walk and idle switching: the move clip started 62 times in the 30 s t6 fight (`buffer.moving` toggling), which may show as stutter. Not inspected visually.
- The 141 exit now enters the seamless field w1f2. There is no `territory-monsters/w1f2` cache, so its monsters have no converted models, and its pack is not plates-in-cells. Only the hand-over was run.
- Not exercised: WASD and right-drag orbit in the field (all walking was command-driven), telegraph decals on field slopes (no field telegraph was emitted), cell unloads, a before/after memory comparison for plates-in-cells, and the field check after the `retired` change (r7 covers hand-over and immediate leave only).
- The legacy duties without a bound collision have no asynchronous cover.
- No human playtest. This is not a complete field.

## Field loose ends and no-chore UI (2026-12-05, client round)

Evidence: rendered runs `evidence/territories/w1f1/cl-field-6` (THM, full), `cl-field-gla-1` (GLA), `cl-field-141b` (141 exit), `cl-mount-1` (seeded career, mount), `cl-field-4/5` earlier passes; `tests/client/TerritoryFieldCheck.gd` extended (options `--job=`, `--exit-territory=141`, `--mount` with `--token=`/`--character=`; runner `tools/perf/Run-TerritoryTownCheck.ps1 -Job -ExitTerritory`). Scripted input in a rendered client, not human play; frame times of runs that overlapped another Godot are not judged.

### Part A
- **Music cylinder.** `TerritoryMusic.contains` uses radius 1 (as `FieldWorld.FieldMusicRange`). Client range and authority range agree at the 140 arrival (461.61, 95.874, 158.4) in `cl-field-4` and `cl-field-6`; `TerritoryMusicCheck` oracle changed to radius 1. The box and y extent are still +-0.5 in the client while the server uses +-1 (not confirmed relevant).
- **Neutral wording.** A monster joining a field fight reads 魔物加入戰鬥 (seen in `cl-field-1/monster-fight.png`). The authority has no distinct "joined" event kind; key on one when it appears.
- **Walk clip flicker.** `EncounterView`: stop hold 350 ms, clip hold 450 ms, loop mode on move/idle clips, `clip_stats`. Full run: worst monster 10 walk starts in about 4 minutes, 45 monsters counted (before: 62 in 30 s). Check feature "field monster walk clips are not restarted repeatedly". Not inspected by eye as animation.
- **Fight camera.** `FightCameraAssist.gd`: if the camera was untouched for 4 s when a fight starts, yaw eases (max 75 deg/s) until the target is within 22 degrees; ends on any right-press, drag, wheel, middle click, Home; never moves while the player holds input. Rendered: target 3.1 rad off (behind) -> framed, `assist: true`, yaw moved 2.47 rad; touched case (wheel 0.9 s before): `assist: false`, yaw unchanged. Mid-fight yield is covered by code only.
- **Mounts.** `WorldMounts.gd`: `world.self.mountId` and `companions[].riding` drive the existing mount scene, seat bind and clips. Rendered on a seeded career (mount quest 66049 done): leader and 3 companions on mount 15, mount moves with the character (drawn vs authority 0.05 m), dismount clears. Not provided by the authority: the companion's own mount id (the leader's is reused), `mountCallCompletesAt` is set but there is no summon call, flight shows as ground mount.
- **Real input.** Check feature "real input (town / field)": W relative to the camera (cosine 1.0 in both), right-drag turns yaw 1.08 rad and the next W heads 1.04-1.09 rad around, wheel changes zoom. Town and field.
- **Ready.** `territory-ready` is sent once when the cover comes down (`Main.ready_log`, accepted in the 03:10 scratch build). The 02:16 Release DLL answered `unknown-command`, so rebuild the Release server before using it.
- **Monsters of other fields (141 and the other converted territories).** `EncounterView` already merged every `territory-monsters/<bg>/enemies.json`; now `enemies-*retry.json` replaces the first conversion of the same model (w1f1 giants). `index.json` is not read (its entries only carry directories). m0153 and m0020 meshes are hidden, the name plate kept: gap, their look comes from effects that are not bound (counter `EncounterView.placeholder_hidden`). Rendered 141: the authority lists no monster there (no `spawns.json` for w1f2 yet, `territories/w1f2/spawns` missing), so `cl-field-141b` uses FIXED rows (`Main.test_monster_rows`, a check hook) of the 19 w1f2 models plus the two placeholders: 21 drawn, 19 meshes shown, 2 placeholders hidden. One large model in the picture renders as a black silhouette (not identified). Server-side spawns for w1f2 are needed before the 141 field has monsters.

### Part B (client, no-chore)
- **Choice drawer.** With `autoPickEnabled` (default) the choice is a 340 px strip at the top right: 選擇能力, a countdown ("8 秒後由推薦構築代選　按 1・2・3 改選") with a bar, three quick buttons "1 火焰 / 2 中暴雪 / 3 雷電", 重抽, 展開詳細, 自動選擇 · 開. It does not block movement or targeting (`blocks_play()` false). Key 1-3 selects at once (`select`); after 8 s one `resolve-choices {includeNewest:true}` is sent (retry after 3 s, at most 3). 展開詳細 pauses the countdown and blocks play; 自動選擇 sends `auto-pick {enabled}`. Auto-pick off shows the cards open without countdown. Rendered on a FIXED offer (town page, state stream paused) in `cl-field-gla-1` and `cl-field-6`: key 2 sent the second ability, one resolve at 8.0 s, toggle emitted false, manual mode blocks play. Not exercised: a real run's offers.
- **Job HUD cues** (`JobHudCues.gd` in `JobHud`): gauges from `resources` (all but the ones the older HUD draws), effect chips from `effectStatuses` (native status icon when bound, else TC name), a weave line from `animationLockUntil`/`nextCastAt`, a combo line from `comboLast`/`comboUntil` (names from the catalog `comboAfter`). Rendered with FIXED fields on the page of `cl-field-6/hud-*.png`: 獸魂 60/100 on the shared bar, 動作鎖定 0.5 秒 then 可穿插能力技 GCD 剩 2.3 秒, 連擊 重劈 → 凶殘裂 剩 12.8 秒. These lines share one row and read crowded. The field HUD (update_field) shows none of them, and a level-1 field combat actor has no gauge, oGCD or combo; a real in-run HUD was not captured this round.
- **Gauge art gap.** No original gauge art is bound except jobhudblm0/1. Every gauge in `JobHudCues` is drawn with the shared bar and label (kit TC name from `data/jobs/curated/<job>.kit.json`); jobs checked: WAR (獸魂), PLD (忠義) have kit names; a resource without a kit name shows its id and is listed in `cues.gaps`. No art was created. Hotbar slot of 狂暴 shows the text fallback 狂 (icon not bound).
- **GLA at creation.** The creation list has GLA selectable (rendered, `creation-gla.png`: selected by click, preview job GLA). The preview and the field body use the c0101 stand-in without the sword (no converted creation scene for GLA): newly built stand-in, replace when the scene exists.
- **Last build/route.** Town menu and `DutyBuildChoice` preselect `buildByJob` / `routeByJob` (code and parse only; not rendered).

## Standing NPCs, talk and quest-scene interpreter (2026-12-05, client round 3)

Evidence level: rendered Godot runs against the scratch server DLL (03:10 build) on private port 17555; **the talk itself ran on a local hook (`main.talk_hook`), not on the authority**. Rendered stills: `evidence/territories/w1f1/cl-npc-4/` (check.json feature "standing NPCs and quest 66130 scenes (local hook, not the authority)", `otherGodotAtStart` 0). Parse-only: `evidence/story/scene-interpreter-parse-check.json`. Legacy-scene frames: `evidence/territories/bg-variants/legacy-frames/`. No human playtest; no quality claim.

### Standing NPCs (`TerritoryNpcs.gd`, `Main._update_npcs`)
- Source `data/territories/npcs/<bg>.appearance.json` (w1t1, w1t2, w1f1, w1f2); every placement with an appearance is drawn at its position, yaw and `heightScale * scale`, streamed with the territory: placements within 55 m are requested on loader threads (3 pending at most, nearest first), one instantiate per frame inside a 4 ms attach budget, placements beyond 80 m are freed (scene released with the last user). Scenes are loaded lazily by path; a missing or failing scene is logged once and the placement is skipped (`missing` counter), so another agent can rebuild them under the same paths.
- Clip: the manifest `clip` of the appearance (humans `idle`, non-human `cbbm_id0` / `cbnm_id0`), looped; the AnimationPlayer is found by the scene meta or by search. Pose NPCs carry their own appearance key and play the same field.
- Name plate: TC name, with the title on a second line; a null name draws no plate (some manifest rows have `name: null`). Plates are screen-constant size (`fixed_size`) and hidden beyond 28 m (the first version scaled with the world and filled the view at 2 m).
- Pop conditions (layer sets, festival, weather, time) are **not interpreted**: the server does not tell the client their state, so tier 1, 2 and 3 placements are always drawn.
- Numbers (cl-npc-4, town w1t1, walking Ul'dah from the spawn to Wymond, then the sand pit to Momodi and 5 extra NPCs): 72 attached in total, 61 drawn at the peak, 22 freed, 0 missing, 50 distinct scenes cached at the end, slowest single attach 25 ms (the first 16 at the spawn 0.4-4.1 ms each). Memory entries are in `check.json` (`memory`, entries `npc-spawn`, `npc-wymond`, `npc-momodi`). Frame times of the NPC walks are **not judged** (other Godot instances ran at the start of earlier attempts; the final run had none but the numbers were not compared against a baseline).
- Stills: `npc-wymond.png`, `npc-momodi.png`, `npc-extra-sword.png` (armoured NPC 2464057 with sword at the hip), `npc-extra-chocobo.png`, `npc-extra-moogle.png` (postman moogle 4172477 drawn behind pots, hovering as the converter note says), `npc-extra-monster.png` (m0059), `npc-extra-doze.png` (1001678). The lying NPC (1001658) lives in w1t2 (131) and was **not captured** (the NPC phase only visits w1t1). The doze NPC is seated among tables and is hard to see because the player stands in front of it; ground offset: native y 7.77 vs world 3.77 (town origin shift), no float or sink was measurable from the still. The framing puts the player 2.2 m from the NPC, so close-ups of the posed NPCs remain open.

### Talk interaction
- Key F (nearest drawn NPC within 3.5 m) or a click on an NPC (`TerritoryNpcs.pick`) calls `Main.talk_to(instanceId)`. The server contract (talk to instanceId -> scene ids, scene-result command) is not published; until it is, `Main.talk_hook` (a Callable returning `{quest, scene, rewards}`) drives the check. **Everything shown in the cl-npc-4 run used that hook; no server talk command exists in this client yet.**
- What the server must provide: a talk command with the instanceId returning quest id + scene numbers, the scene's returned value (offer accepted / reward taken) back through a scene-result command, and the pop-condition state when conditions are to be honoured.

### Scene interpreter (`SceneInterpreter.gd`, `SceneWindow.gd`)
- Reads `data/story/scenes/<questId>.json` (vocabulary `vocabulary.json`). Presented kinds: talk, system_talk, yes_no, menu, quest_offer, quest_reward, wait, fade, turn, position, walk_in, walk_out, bgm, cutscene (subtitle sequence from `data/story/cutscenes/<id>.json`; absent file: skipped with a log line), return. Unknown kinds are skipped and counted; `ret#N` conditions and `not`/`and`/`or`/comparisons are evaluated; player-state conditions that cannot be evaluated are counted as unparsed and the step is run (treatment recorded in the report: `unparsedConditions`).
- Speaker name only when resolved, otherwise blank (system text, quest 66130 scene 2 shows no speaker).
- Conveniences: advance by click, Space or Enter; auto-advance toggle (A) with a pace slider; skip scene (Tab). Yes/no, offer and reward are never skipped or auto-answered.
- Quest 66130 run (rendered, local hook, keyed from F in front of the NPC): scene 0 (offer, window title 任務, accept / not now, accepted), scene 1 (Wymond, 37 steps run, TC text with speaker), scene 2 (system lines 任務開始！), scene 4 (cutscene subtitles of Momodi, played at Wymond's station by the check), scene 5 at Momodi (reward window 任務完成 with 金幣 103, then two system lines). Stills `q66130-s0-ask-1.png`, `s1-line-1/2`, `s2-line-1/2`, `s4-subtitle-1/2`, `s5-ask-1`, `s5-line-1/2`.
- Window shell (round 4): see "Quest windows with the game's own art" below.
- Bug found and fixed in this round: the scene window's full-rect anchors were applied without offsets (`set_anchors_preset`), so the window sat off-screen with zero size. It is now `set_anchors_and_offsets_preset`; the first driver also looped on an unanswered choice (hundreds of stills), so the driver now caps asks and falls back to emitting the answer.
- Parse-only over all 1,035 quests (`SceneParseCheck.gd`, nothing played): 25,407 scenes, 403,725 steps; 280,138 steps are of presented kinds, 122,876 recognised but not presented, **711 unknown steps** (jmp 315, script_function 372, until_jump_back 24); 1,359 distinct player-state conditions are not evaluated (top: race / tribe expressions, `for loop`); 1,428 cutscene steps, 51 without a cutscene file; 6 talk steps without text.

### Quest windows with the game's own art (round 4; `UldArt.gd`, `SceneWindow.gd`)

Evidence (rendered, local hook, `evidence/territories/w1f1/cl-npc-7/`): `q66130-s0-ask-1.png` (offer), `q66130-s1-line-1.png` (Wymond line), `q66130-s2-line-1.png` (system line, no speaker), `q66130-s4-subtitle-1.png` (Momodi subtitle, project style), `q66130-s5-ask-1.png` (reward), `q65590-s7-yesno-ask-1.png` (yes/no), `q66001-s2-menu-ask-1.png` (menu). Predecessor runs `cl-npc-5/6` showed a reward-row overlap in the result window, fixed before `cl-npc-7`.
- `UldArt.gd` reads `data/ui/uld/<name>.json` and the standard-resolution PNGs under `state/conversion-cache/ui/quest-windows/<name>/` (no `_hr1`; the viewport is 1440x900 and windows are drawn at scale 1). It draws Image and NineGrid nodes (partsType 0 sliced, partsType 1 nine parts) from the node data, with flips, scale and alpha; text, buttons and rows are built by `SceneWindow` at the node positions.
- Talk (dialogue line): frame = part 2:0 (a guess for a normal NPC line, **unverified**), name plate part 1:0 as a nine-grid (node 12) drawn only when there is a speaker, speaker text at node 2 (white 18 px with outline), body at node 3 (black 18 px, line spacing about 28), next-page arrow part 1:1 (meaning **unverified**) on non-last pages. The auto/skip controls are a small project-style strip under the window, outside the original frame.
- Quest offer = JournalAccept, reward = JournalResult: Journal_Frame border pieces, Journal_Detail body, separators, ButtonA buttons (node 44 / 45, labelled 接受 / 取消; reward 完成 / 取消), reward slot = IconA_Frame frame with the count; title is the quest name, body the first TC journal line of the quest data, reward the gil from the quest data. Cancel in the reward window shows it again (the reward is not declinable). The quest-type icon, level badge and close button are not drawn (run-time parts / not wired).
- Menu and yes/no = SelectString: WindowA frame (normal plus 50% selected overlay) with ListItemA rows. **Yes/no is a substitute layout built from the verified SelectString parts, not the original window**: SelectYesno has no ULD in the local data (gap recorded in `docs/ui-windows.md`).
- Still differs from the flat reconstructions / the original: no timeline states (hover and blink are my own tint and the row art swap), the project font instead of the game font, text colours chosen by me for the two journal windows (ULD colours are stored odd), the detail-panel components (1009 / 1005, the grey reward bar, scrollbars, tooltip) are not built, the Talk body text sits on the ragged left edge of the box because node 3 is at x 62 and the frame at x 68 exactly as in the data (the original timeline may move the frame), the SelectString title strip and close button are not drawn, the reward slot has no item icon (gil has none in the data), the window is centred and not placed by the original alignment (bottom for Talk, 150 px above the screen bottom).

### Other items in this round
- Weave and combo cues (JobHudCues) are on separate lines (VBox). Seen in `evidence/territories/w1f1/cl-field-7/hud-weave-open.png` (weave line "可穿插能力技 GCD 剩 2.2 秒" above the combo line "連擊 重劈 → 凶殘裂 剩 12.7 秒").
- Music: the box/y extent is +-1 as in the server (`TerritoryMusic.gd`, `docs/territory-music.md`, `TerritoryMusicCheck.gd` green).
- Black silhouette models in the 141 fixed-row frame: m0027 (b0002 v0001) and m0178 (b0001 v0002). Cause: their converted ORM texture has red channel (occlusion) ~ 0, which Godot renders black. Recorded as a monster-conversion pipeline gap; the client did not recolour them.
- Legacy NativeScene consumers after the BG material change (`tests/client/LegacyBgFramesCheck.gd`, rendered with a plain sun rig, not Main's lighting): SafeTown, Quarry (copperbell forecourt) and TrialField (66585) each show mid-tone surfaces; nothing looked blown out in these three frames. Only one frame each from one camera position.
- Regression runs on the new stream (rendered): `cl-town-3` (TerritoryTownCheck) no problems; its predecessor `cl-town-2` reported two timeouts (exits 2 and 3 did not transfer to 131) that did not recur. `cl-field-7` (TerritoryFieldCheck full): one problem, "real input (field)" first W moved 0 m (second W 5.2 m, cosine 0.99); the rerun `cl-field-8` had no problems (exit 0), so the first-W failure did not reproduce and is treated as a flaky first press under load, cause not found.
- First-draw shader compile: in the field check the cover phases (`enter` 684 ms, `gate-walk` 355 ms, max frame times) fall inside the LoadingCover and the first 60 frames after it lifts stay at or below 23 ms. In the town check the territory-switch frames of the 141 and 140 exits are single frames of 593 ms and 227 ms recorded without cover/territory fields (the switch frame itself); the frames after are 35, 24 and 6 ms. Whether the cover was up on that frame is not recorded, so this is open; no extra warm-up was added (the stream already calls `BgMaterial.warm_shaders()`, which creates shader objects but does not prove the GPU pipelines are compiled). Dungeon entry: `dungeon-enter` max 370 ms with no cover flag recorded in that phase, also unresolved. Timings in these runs are not judged (other Godot instances present).

## Motion smoothing, prediction and camera

Authoritative state arrives over `ws://…/api/stream` (Bearer token on the upgrade, one state frame every 50 ms, newest frame wins). `StateStream.gd` reconnects with 0.5–8 s backoff and opens the replacement socket before closing the old one, because closing a stream leaves the field. The 0.2 s HTTP poll runs only while the stream is unhealthy. `ServerClock.gd` estimates the server tick rate and plays every other entity about 100 ms behind the newest snapshot (adaptive 6–15 ticks, extrapolation capped at 8 ticks, snap on teleports and scene changes). `SnapshotBuffer.gd` holds each companion, enemy and field person; walk/idle poses and facing follow the drawn motion. `LocalPredictor.gd` moves the own character from held input at the authority's speed (combat 4.5 m/s × `movementMultiplier`, field 3.7 m/s on foot, mount and flight speeds) and bleeds out disagreement with a 2 cm soft dead zone; errors over 2.5 m snap. Prediction stops when the authority stops: a finished or paused encounter (`combat.tick` not advancing while `serverTick` advances) predicts nothing, and an axis on which the authority makes no progress after the settle window (0.25 s, or the measured move round trip plus 0.1 s) is treated as blocked. `can_step(from,to)` is the hook for shared collision and still allows every step. `OrbitCamera.gd` is shared by town, field and dungeon: right-drag orbits (pitch −10°…80°) with the cursor captured and restored, the wheel zooms 2–25 m, Home or middle click resets, and untouched settings reproduce each scene's default framing. W always walks away from the camera. Enemy models of a route are loaded on worker threads when the dungeon or field zone loads, and the next music cues of the place are decoded on worker threads.

Rendered measurements with `tools/Measure-ClientPerf.ps1` (labels in `evidence/client/perf/`; baseline `run5-wksgc`, first pass `after1`, current `after6`). Player speed is the drawn per-frame step divided by the engine frame delta. The steady-window figure is the median coefficient of variation inside 0.25 s windows where the character keeps moving, so intended speed changes (cast slow 0.45×, stops, turns) do not count. Field walk: steady CV 0.004 (whole phase 0.015, mean 3.69 m/s), prediction error median 0.016 m. Dungeon walk: steady CV 0.008, error median 0.020 m, p95 0.030 m, maximum 0.34 m at a direction change, where the authority applies the turn about one round trip later. The whole-phase CV stays about 0.46 because the authority alternates 2.03 m/s (cast slow) and 4.5 m/s and the encounter ends during the phase. `after1` had a steady 0.309 m error and wall-clock CV 0.906 because prediction kept walking into a finished encounter. Town walk: steady CV 0.004; the camera never moved faster than walking speed per engine delta. On every dungeon-walk frame where the character moved, the camera moved too (0 of 1,340 frames still; baseline: 406 of 481 still). The stream stayed healthy for the whole run with zero reconnects and a ~100 ms playback delay. In `after3` the companion moved only at authority speed plateaus of 1.49, 2.97 and 4.5 m/s, with a within-plateau CV of 0.008. Its whole-phase CV of about 0.6 reflects these AI speed changes and stops. No enemy moved during any measured phase, so there is no rendered enemy-motion figure. Runs `after2`–`after6` ran without vsync pacing (median frame 2.2 ms although `vsyncMode` was 1, also with `-Visible`), so their frame times are not comparable with `after1` or the baseline; the motion figures above use the engine delta and are unaffected. The 0.35 s town-walk burst in `after1` (frame intervals 3.5–14 ms, process time under 1 ms, constant 0.0333 m step) kept the average rate (50 frames in 408 ms). Whether individual refreshes were repeated or skipped is not known; it did not recur in later runs, which could not check paced frame times.

Known limits: the field-combat phase of the probe measures an encounter whose `combat.tick` stays at 121 for the whole phase (also in the baseline), so it contains no live movement and its speed target cannot be evaluated. Field hunts run on the dungeon page and use the same combat prediction path that the live part of dungeon walk measures. Town frame P99 needs one run with vsync pacing. At a 0.35 s round trip the headless model shows one pull-back after each press (held-input CV 0.15), because reconciliation compares with the extrapolated authority rather than replaying unacknowledged input. The remaining main-thread spikes are interface construction: the first target HUD of a field hunt (14 ms) and the ability offer drawer (8–14 ms when it opens). Preloaded enemy models take about 2 ms at first appearance. The keyboard path (held keys and the measured move round trip) has only headless coverage; the rendered probe drives movement through commands. Human playtesting of the orbit camera and keyboard feel has not been done. The headless checks are `tests/client/MotionSmoothingCheck.gd` and `tests/client/MotionIntegrationCheck.gd`.

## Field travel and riders

The ladybug, wharf rat, star marmot and ground squirrel each have their original combat run and walking loop in their local animated scene. The three rodents share the TC m0002 movement set and retain their distinct bodies and material variants. The ladybug uses m0013. Both forward clips loop. The attack and death clips play once. See the [four rendered poses in two phases](../evidence/client/field/wildlife-locomotion.png) and [PAP hashes, playback lengths and bone comparisons](../evidence/client/field/wildlife-locomotion.json).

Each original TC field region has its own local terrain, geometry, enemy targets, noon light and fog. Godot builds an approximate sky gradient from the territory's noon fog color. Enter from the city panel, approach an enemy, engage and settle the encounter to return to the field. After the relevant quests, call a mount and open its seats to nearby players. Passengers follow the driver's ground movement and flight. Dismounting requires landing.

The driver and passenger on each supported mount use their seat-specific c0101 PAP, mount skeleton and EID bind point. The wagon uses all four original seat offsets. The GL-IS uses its own sidecar socket. Ground and airborne motion select the available take from that seat's file. Five isolated accounts exercised field combat and settlement, shared ground movement, flight and all wagon seats. The riding test seeded mount eligibility after validating natural fresh-character gates and a real solo hunt. See [field checks](../evidence/client/field/authority.json) and [native seat bindings](../evidence/travel/rider-sources.json).

The local game starts from `Play.cmd`. Character creation uses the authority's playable starting jobs and displays their TC birth city and starting skill icons. Selection loads the saved origin and the equipped starter weapon. The TC PlaceName rows are 51 for Ul'dah, 39 for Gridania and 27 for Limsa Lominsa. See `docs/adventure-progression.md` for routes and town progression. Earlier descriptions below record their historical integration state.

After the first non-final boss in a Roguelike run, the right-hand drawer shows the two intermission options and the server's deadline. 整備 awards a reroll and is the timeout default. 歷練 tracks the next encounter and rewards a surviving clear without an avoidable ground hit. A mid-run trial awards an extra ability choice. A trial against the final boss awards permanent job experience at settlement. The drawer displays the server's exact experience bonus before the choice, during the trial and on success. Movement and allied combat continue during the choice. A waiting level-up offer reappears when the choice closes. The result fits beneath the three ability cards. Fixed challenges and town screens hide the drawer. The local TC Action rows for 整備 (2876) and 心眼 (7498) supply the reused icons. The native texture hashes are in `tools/engine_route/evidence/ui/intermission-icon-export.json`; the control, click and layout checks are in `evidence/client/intermission/panel-check.json`.

The CNJ starter carries the Weathered Cane (Item1995) and MRD carries the Weathered War Axe (Item1749). Local ClassJob and Item rows resolve the weapon MDL and variant, then the IMC selects material 12 for the cane and 7 for the axe. The source mask excludes two optional cane parts and one optional axe part. Each actor uses the existing c0101 rig and the native right-hand socket. The source and capture records are in `evidence/client/starter-cnj-source.json`, `starter-mrd-source.json` and their motion folders.

Marauder uses the weapon-specific resident idle and movement PAPs. Native C010 events from Heavy Swing, Maim, Tomahawk, Defiance and Rampart select exact PAP clips. The client follows their source ranges at 30 frames per second, choosing the latest cue in an overlap. Maim switches clips during the swing. `evidence/client/starter-mrd-motion/playback.json` records seven GPU-rendered motion samples. The defender HUD reads the authoritative stance flag and uses the native Defiance icon. Full weapon trail, sound and original hit-timing parity require separate checks.

The Godot4.7.2 candidate is `src/Reimagined.Client`. It uses the actual HTTP authority contract. `tools/Check-Client.ps1 -Render -FullRun` starts an isolated loopback service and performs session → catalog → character creation → run entry → three reconstructed stages → choices → settlement → fresh run. Actual evidence is evidence/client/full-run.json with stage/choice/settlement PNGs. The latest pass took23.607seconds with five choices. This short engineering scenario does not establish real dungeon pacing or play acceptance. Test identities never overwrite the normal session file; saves stay under state/test-work.

Original actor scene, m0001 monster, Toto-Rak LGB/SGB and ten boss-near TERA plates load from ignored local conversion caches. NativeScene converts source row-vector matrices directly into Godot basis/origin and recenters the arena at (224,-39.29175,-144), sampled from horizontal original terrain triangles. No decorative substitute map is used. The static monster mesh has no bound animation yet.

The client prefers player-starter.scn, using verified starting apparel and THM scepter Item2055 on the native weapon socket. Native colorset/Index lookup now restores tan cloth and brown leather; mapped normal/ORM channels are included. Thirteen clips include distinct original Fire, Blizzard and Thunder release animations. This does not grant inventory or equipment stats. Full shader/appearance fidelity remains unaccepted.

Implemented controls: session resume, character listing/creation, THM/BLM career/build selection, server-state polling, WASD input, auto-cast and burst policy, supported tactical actions, live independent offers, reroll/exclusion/replacement and settlement commands. The expanded character creator uses the verified options and native art listed above.

Original ability icons now appear in effect/rank choice cards and job/tactical controls. The native black-mage gauge follows ULD hierarchy, image regions and rotations with authority-provided resource eligibility. Source TC job labels and tier limits are used. Fixed-state gauge evidence does not unlock anything for players.

Cast presentation uses explicit completion/cancellation events, including instant casts occurring between snapshots. New run IDs reset the event cursor. Original clip lengths determine playback holds. Reusable enemy presentation reads only verified animatedScene/animations bindings; absent bindings remain a visible gap. Stable instance IDs, source Action IDs, authoritative origin/target positions and timing fields are available for VFX routing.

Known gaps: no original town; original background material blending/lighting remains inaccurate; native skill VFX/audio now runs through the shared spell chain below and is partial (see its gap list); enemy animated-scene exports are being verified; broad arena geometry rather than native PCB collision; incomplete companion roles/target-destination UI; fixed screen dimensions; synchronous initial loading. Warning geometry remains an engineering overlay. Persistent combat restart, multiple rendered clients and human visual/gameplay acceptance are unproven.

Normal client tokens are private ignored local state. The client cannot grant XP, boss kills, skill ownership or damage. Do not silently replace saved users when authentication fails.

## Spell chain: cast, release, impact (2026-12-04)

Action rows from the job catalogs and encounter configs are presented by one chain in `SpellEffects.gd`
(rows with an older typed presenter keep it; see the gap list),
fed by `state/conversion-cache/vfx/actions/` (built by `tools/engine_route/prepare_action_library.py`).
`docs/skill-vfx-reference.md` describes the data and the interpreter. Per cast the client does this:

1. **Cast.** While the authority reports a cast, the caster plays the cast clips and the Action's cast
   effect plus the shared class cast effect follow the caster, looping on the particle's own loop range.
   The cast sounds named by those effects' emitters start at their source frames. The cast bar is the
   existing HUD bar. `cast-cancelled` removes the effect and silences the sound; nothing else is produced.
2. **Release.** On `cast-completed` the caster plays the take named by the release timeline, the
   release effects start at their TMB frames on the source bind point (weapon effect point or skeleton
   bind point), release sounds play at their frames, and effects with a Linear or Spline binder travel
   to the recipient's contact point, following both actors while they move.
3. **Impact.** The recipient-bound effects and recipient-track sounds of the release timeline, and the
   separate hit timeline, play on each struck recipient. The damage number, the enemy health shown on
   the nameplate and target bar, and the defeat animation wait for the Action's `impactFrame`
   (Fire and Thunder 29 frames = 0.97 s after release, Blizzard 17 frames = 0.57 s).
4. **Cleanup.** Each effect frees itself at its source length. Periodic damage shows its number only.

Main.gd carries three delimited `[spell-chain]` edits: shown health and events come from
`spell_effects.withhold(combat)`, and the release clip comes from `spell_effects.release_clip(...)`.
The authority, prediction, snapshot buffer and stream code are unchanged.

Check: `python tests/client/check_spell_chain.py --render` creates a disposable save and its own authority
on a free loopback port, enters Windcut Quarry, clicks the ordinary hotbar buttons and writes frames,
contact sheets and `report.json` to `evidence/client/spell-chain/<label>/`. It asserts that each stage
drew layers, that the projectile travelled from caster to target, that effects stayed on their actor,
that the number and the shown health waited for the impact frame within 100 ms, that each bound sound
played, and that an interrupted cast produced no release.

Second pass (2026-12-05), detailed in `docs/skill-vfx-reference.md` ("Spell chain, second pass"):

- **More of each effect is drawn.** Trails and lightning strips (Polyline), lines, lasers, discs, ground
  decals and decal rings are now built from the particle's own source numbers. The vertex layout of these types is inferred and listed in the reference.
- **Hit reaction.** When a damage number is shown on a monster, `MonsterHitReaction.gd` layers the
  monster's own `cbba_add_dmg_f` over its playing clip. No scene used by an enterable route has that clip
  converted, so in a fight this is currently only counted (`hitReactions`: `clip-not-converted|<rig>`).
- **Check.** `check_spell_chain.py` accepts a leading `~` on a spell to cast it as an unasserted
  prerequisite (for example `~blm.fire_shift:152,blm.despair:16505`), records whether the command left the
  client, the status line after the click, the authority's own reason when nothing was released, and the
  authority build. `tests/client/MonsterHitReactionCheck.gd` exercises the hit reaction on the converted
  field monsters in a standalone scene.

Known gaps: the hit reaction cannot play in any current fight and is unverified against the original;
damage numbers use a project label; distortion-only particles, random emitter ranges and emitter rotation
inheritance are not drawn; decals are flat and not projected onto terrain; only thaumaturge release takes
are packed, so other jobs' release animation is substituted or absent; archer, marauder, conjurer, Ley
Lines, Foul, Xenoglossy and Acid Mist still use their older presenters; enemy Action rows resolve in the
library but were not exercised in a rendered encounter; nodes and materials are created per cast and not
pooled.

Spell chain follow-up 2 (2026-12-05), detail in `docs/skill-vfx-reference.md` ("Spell chain follow-up 2"):

- Release takes: archer, bard, marauder, warrior, conjurer, white mage, gladiator and paladin rows (64) are exported from the PAP their Action timeline names and played through `NativeActionLibrary.release_clip`; thaumaturge `cast_release` is no longer borrowed for them. GLA/PLD need a starter scene in `Main.gd` `job_scenes` (client agent).
- Shared chain: Bloodletter 110 and Cure II 135 moved from their older presenters after a rendered A/B. The other typed rows stay.
- Monster hit reaction stays off: the converted additive clip is mis-decoded (peaks 85 to 180 degrees against every reference).
- The check tolerates another agent's Godot (timings not judged), waits 90 s for the library, grants ability gate quests before entry, and no longer treats a typed presenter's arrow node as a particle cue.
- Known: Meteor (limit break) has no authority command; Umbral Soul needs an out-of-combat actor; Flare Star needs a higher-HP target; MRD/GLA melee rows need the caster moved into range.
  (Update 2026-12-05: Umbral Soul, WAR, PLD 29 and GLA rows now release; Flare Star and Sheltron do not; the intermission panel overlaps the hotbar after a clear, see skill-vfx-reference follow-up 4.)

## Pending for client (spell-chain round 3)

- `state/conversion-cache/c0101/player-gladiator.scn` is built (sword only; shield unresolved, see gap-ledger). Main.gd needs one `job_scenes` entry, for example `"starter.gla.sword": "player-gladiator.scn"` (GLA starter item 1601). Main.gd was not edited by this task.
- Meteor / limit break server request (for the server agent): add a command `limit-break` and the client would send `{"kind":"limit-break","args":{"abilityId":"blm.meteor","targetId":<id>}}`.
- The server needs a party limit gauge and must accept category "limit" abilities outside the hotbar/loadout (they are excluded in JobData.cs today).

## Client follows the server's town and field state (2026-12-05, client round "cl-5")

Rendered checks (not human play): `evidence/territories/w1t1/cl-town-6/` (town, 0 problems), `evidence/territories/w1f1/cl-npc-8/` (Talk window, player-name token, GLA creation frame), `evidence/territories/w1f1/cl-field141-1/` (field 141 engagement), `evidence/territories/w1f1/cl-field-9/` (field 140). Click-through: `evidence/client/intermission-click/`.

- **Stations**: Momodi 1001353 (range 4), Papasu 1001310, 勞力士 1004417, chocobo porter 1001978 (2.5) and the aetheryte (8) take position, name, title and range from `state.territory.stations`; the prompt marker stands at the adopted original NPC. All five opened by walking in cl-town-6. Shards 33/34 come from `state.territory.aethernet`.
- **Aethernet**: SelectString menu in the Talk shell sends `town-aethernet {aetheryteId}`; an out-of-range refusal is one status line from the server `detail` (`Authority.last_reason`). 9 -> 33 -> 34 travel passed with prediction gap 0 m.
- **NPCs**: only placements in `state.territory.npcs` are shown (server-filtered streaming/nearest/pick); manifest supplies appearance. Posed doze (1001678) and lying (1001658) captured with joint measurements in cl-town-5/6 (`posed-*`).
- **Mode / join**: `_mode()` reads `state.mode`; `field-joined` shows a neutral join line.
- **Companion mounts**: `WorldMounts.gd` takes `mountId` per companion and plays MountCall per rider. Not rendered (needs a seeded career with the mount quest done).
- **Talk window**: frame and name plate use the node-10 scale (680x180 frame, plate (22.5,0,360,45)); name plate sits behind the speaker line; body text inside the frame (`TALK_BODY_INSET` = 0). The player-name token (`<29>` in scenes, `〔…〕` with rawHex EB 02 in tables) is replaced through `QuestText.gd` everywhere text is shown; JournalAccept shows the character name (cl-npc-8). That EB 02 / `<29>` is the player name is read from context, not from a published table.
- **Loading cover**: `LoadingCover` holds `WARM_FRAMES`=3 after load before lifting; check records `coverBefore/coverDrawn/loading` per frame. Dungeon entry hand-over frames (722 ms, 124 ms) are drawn under the cover. Long frames in town (services-walk 310-560 ms) are the check's own A* cost with no cover; long frames after a 130<->131 switch (posed-lying 824 ms, reset 190-300 ms) were uncovered and are NOT resolved (cannot tell check cost from a visible hitch). TerritoryStream material code untouched.
- **Field 141**: from the 130 gate into 141 (`-ExitTerritory 141`), one passive monster (星點栗鼠, BNpcName 262) was engaged. Event order from `combat.events`: field-engaged (tick 1235) -> player target-selected -> player cast-started thm.blizzard (1236) -> damage/enemy-defeated (1356). No companion cast/damage event precedes the player's first hit. Weak proof: the monster died to one cast within 2 s, so no later fight frame; arrival and idle name plate shots exist. In the 140 run a companion (arc.heavy_shot) delivered the kill; ordering there was not recorded.
- **IntermissionPanel**: `mouse_filter` IGNORE and `_release_mouse`; `tests/client/IntermissionClickCheck.gd` shows a hotbar click passing through with the panel visible (engineering check, not rendered in a real dungeon clear).
- **GLA**: `job_scenes` key is `item.1601` -> `player-gladiator.scn` (key format verified from evidence; the note's `starter.gla.sword` is wrong). Creation frame: `cl-npc-8/creation-gla.png` shows the body; the sword is only partly visible at the hand.
- **Not rendered**: field NPC in w1f1 standing (the NPC run captured town NPCs only), companion mount call, a field-fight frame in 141.

Switch to the server talk command (`npc-interact` + `scene-result`) is prepared in `Main._interact/_play_interaction/_send_scene_result` (interaction_log). What remains: the server must implement the command (it currently returns unknown-command); then the client's fallback to local quest scenes should be removed and one rendered run done with the server's `scenes`/`play`.

## Server rules the client must port (2026-12-05, server round; engineering only)

### Continuous step-down: port to `TerritoryCollision.gd`

The C# `CharacterMover` now steps down gradually. Full rule and measurements: docs/server-v31.md "Continuous step-down" and "Settle after stopping mid-descent". The predictor disagrees with the authority on every step-down steeper than 2 × the step until this is ported.

**Settings.** New `MoveSettings` fields `DescentSlope` = 2 and `DescentMaxDrop` = 1.5 m. They are exported in the vectors' `settings`.

**Drops the rule applies to.** In each substep, the ground may lie more than `moved × DescentSlope` below the feet but no more than `DescentMaxDrop` below. When the instant rule would land there (`TryLand`: push ≤ radius, floor within 0.1 m, no penetration):
- the feet go down only `moved × DescentSlope`;
- the result reports `grounded = false`;
- the rest of the drop follows in later substeps or moves.

**Drops that keep the instant rule.**
- Drops deeper than `DescentMaxDrop`.
- Landings that `TryLand` refuses.
- Any drop when `DescentSlope = 0`.

**Ramps and the walk graph.**
- Ramps up to 50° are untouched.
- `PcbDerivedWalkGraph.Flood` uses `DescentSlope = 0`.

**`Settle(feet, maxDescent)`.** Continues a descent when there is no input:
- down at most `maxDescent`;
- sideways at most `maxDescent / DescentSlope`.

A `Move` whose every substep is refused while mid-air settles in place by the requested share. A zero-length `Move` returns the feet unchanged and reports `Grounded` truthfully.

**Player loop.**
- While the last result had `grounded == false`, call `Settle(feet, DescentSlope × step)` every frame, including frames with input.
- Accept the whole change (Y and sideways).
- Never save or send a position while it is mid-air.

**Reference vectors, re-exported 2026-12-05** (`Reimagined.Geometry.Checks --export-vectors`):
- Files: `work/territory-client/{w1t1,w1t2,w1f1}-vectors.json`.
- Each move and walk step now carries `grounded`, and `settings` carries `DescentSlope` and `DescentMaxDrop`.
- Against the previous export, changed results per pack are:

| Pack | Moves changed (of 3,000) | Walks changed (of 24) | Ungrounded moves | Ungrounded walk steps |
|---|---|---|---|---|
| w1t1 | 25 | 7 | 2 | 10 |
| w1t2 | 27 | 7 | 2 | 5 |
| w1f1 | 20 | 0 | 3 | 0 |

`tests/client/TerritoryCollisionCheck.gd` was not rerun (no Godot launch in this round). It will report these changed results as mismatches until the port lands. It should also compare `grounded`.

### Adapted quest battles

The server rule is docs/server-v31.md "Quest battles (qb-adapt-v1)". What the client must handle:

**Launching a duty.**
- `npc-interact` can return `kind: "quest-battle"`.
- A `scene-result` reply can carry `result.battle`.

**Inside a duty.**
- The territory id is the battle's TerritoryType (270, 248 or 274) on the host scene's bg (`state.world.bg`). There are no exits and `travel` is null.
- `state.world.questBattle` holds the wave, the talk lines, the cutscene references (`play: battle-start / after-win`), the outcome and `returnAt`.
- Show the 改編 label.
- Show `nameStatus` for names that are not confirmed.

**Leaving a duty.** `quest-battle-leave` gives up the duty.

None of this is implemented in the client yet.

## Talk, journal and travel from the server (2026-12-05, client round "cl-6")
- Talk: click or F on an NPC sends `npc-interact`; the scenes named in `result.interaction` are played by SceneInterpreter/SceneWindow, then `scene-result` (skipped on cancel); `cancel-interaction` on decline. NPC `visible`/`pop` flags decide drawing; the pop reason is kept in `npcs.evidence()`. NPCs without an appearance manifest: name plate only, counted (`plateOnly`).
- Guide: `QuestGuide.gd` top-right tracker (objective, target, distance, 前往 G, 日誌 J), journal window (J), world marker from `story-goto`, travel offer buttons (aethernet/teleport/territory-go; fee text), the refusal reason shown verbatim. T opens the teleport list (SelectString shell, fee per row).
- Limit break: `LimitBreakHud.gd` under the party list: bar segments from `state.combat.limitBreak`, auto toggle, fire button + L when ready. Own style (no original gauge art bound).
- Name plates: `NamePlate.style` screen-constant (fixed_size), distance fade, cap when near.
- Checks: `tests/client/StoryE2ECheck.gd` via `tools/perf/Run-ClientCheck.ps1`; evidence evidence/story/e2e-0, e2e-1, evidence/territories/{s1t1,f1t1,s1f1,w1f3}/cl-pack-entry-1. Problems and unverified items: see docs/progress.md entry cl-6.

## Arrival, mesh surfaces, labels and verification (2026-12-05, client round "cl-7")

### 1. w1f3 arrival under the terrain: cause and fix
- Cause: stale-scene reuse on a field-to-field territory change (134 to 145). `Main._refresh` only reloaded the streamed scene when the page changed, so the new territory's party stood in the previous field's stream and collision. Not a server arrival, collision or origin fault.
- Fix: `Main._world_territory_swapped()` makes `_refresh` clear the combat actors and `field_lights` and reload the scene when the territory changes while the page stays "dungeon".
- Robustness: `Main._audit_arrival()` runs before `ready` is sent. If the feet have walkable collision within 3 m below, it passes. If only ground above is found (bad start), it toasts and asks the server once with `territory-go` (contract); the client never moves the character. Not exercised with a real bad start (none exists in the served packs).
- Real check: `StoryE2ECheck.arrival_check()` samples the collision under the feet and walks the rendered MultiMesh triangles at the player's column; ok only if walkable collision exists and a rendered surface is within 0.3 m of it. Replaces the y-change fall check. Run at arrival and 2 s later.
- Evidence (fresh entry, packs 128, 132, 134, 145): evidence/story/e2e-2/packs/check.json, all four ok (nearestRenderedDelta 0.0, walkable under feet). w1f3: feet (363.26, 29.39, -286.8), floor 29.39. Also evidence/territories/w1f3/cl-pack-entry-2.

### 2. MAX_MESH_SURFACES (TerritoryStream mesh code only)
- An ArrayMesh holds at most 256 surfaces. `_split_oversize_meshes` (before build) moves primitives beyond `MAX_SURFACES = 250` into sibling nodes named `__split<N>`; `_build_model` builds one mesh per part and `_task_cell` creates one MultiMesh per part. `_bg_materials`, `_fallback` and `_height_texture` were not touched.
- `tests/client/TerritoryMeshSplitCheck.gd` (headless): glTF primitives vs built surfaces. s1t1 8755 = 8755 (2 models split into 4 parts; before: 8660 built, 95 dropped), f1t1 4197 = 4197, w1t1 3498 = 3498. Real client logs of the s1t1/f1t1 entries: 0 MAX_MESH errors. Evidence: evidence/territories/s1t1/cl-pack-entry-2/mesh-split-check.json.

### 3. Dark arrival rooms (s1t1 128, f1t1 132): cause
Evidence: evidence/story/e2e-2/packs (frames 09-12, 18-21 and check.json lightVariants), evidence/territories/s1t1/cl-pack-entry-2.
- The arrival rooms sit in sun shadow and are interiors, with no interior lights: `TerritoryLights.CLIENT_TERRITORIES` is `w1t1, w1t2, w1f1` only. LayLight sidecars now exist for every served pack (tools/territory/export_lights.py, state/conversion-cache/territories/<bg>/lighting/lights.json), but they are not attached for the others.
- The ambient colour is near black in the served towns (as-is `0a0e16`, `080d11`, `191d1f`, ambient energy 0.42) and the floor luma is 0.003 to 0.004 as-is; ambient 1.0 does not help (0.003). The ambient is applied for Ul'dah only (`daylight.json` key `uldah`), the hand-set ambient does not light the shaded floor.
- With the sidecar lights hand-attached (debug variant v3): floor luma 0.52 (s1t1) and 0.49 (f1t1), so the lights are what is missing. They are over-bright and saturated when attached as-is (frame 12: yellow wash), so the range/energy conversion needs a pass before enabling.
- The WorldClock (other agent) was at night during the runs, which darkens everything further; compare at a fixed hour.
- Client/config matters done: none needed beyond the diagnosis (no client config reads the whitelist).

#### pending for lighting (for the agent that owns TerritoryLights.gd / WorldClock.gd; not edited here)
1. Extend the `CLIENT_TERRITORIES` whitelist (or drop it) so every pack with a sidecar attaches lights; towns call `attach` too (`Main._enter_town` currently attaches nothing for 128/132).
2. Apply the per-pack ambient/daylight, not only `uldah` (`apply_environment` key); s1t1/f1t1 arrival rooms need an interior ambient lift from the ENVB/LayLight data.
3. Hand-attached lights are over-bright (energy/range, saturated yellow wash at the arrival of 128); scale and clamp them, check against a Quicksand frame (evidence/story/e2e-2/seeded-warp 02/03: on vs off, off is black).
4. Interior sun shadow: with sun shadows off (frame 11 of evidence/story/e2e-2/packs) the walls become visible (moonlit blue) but the floor stays near black, so shadow is not the only cause.
5. The Quicksand frame with the lights off is pure black: interior ambient is zero there.

### 4. Labels and blocked reason
- The side panel header uses the served territory's PlaceName (`TerritoryTown.territory_name()`); the return button reads "返回<name>" with the name of the nearest served town by BFS over scene/markers.json exits (`Main._leave_destination_name()`, cached). Warp rows use the destination name (null becomes 尚未開放的目的地; warp-quest-required becomes 需先完成任務 N).
- `QuestGuide.blocked_line()` builds one short Chinese line from `state.quests.blocked` ({id, name, order, reason "ToDo N (text): cause"}), e.g. 主線在「大霸王樹下」暫停：任務戰鬥尚未開放. The full reason is shown once, as a muted "詳細：" line in the journal only.
- Overlaps fixed: the "請選擇" strip is placed against the scene window (below a centred window, above the talk window) and no longer covers the hotbar; the tracker hides while the draft panel is up; the journal pause header has a minimum height.
- Evidence: evidence/story/e2e-2/chain, seeded-warp (menus).

### 5. Verification runs (rendered, not human play)
- Seeded careers: tests/client/make_seed_career.py copies a career with completed quests/level/gil (refuses the server-v31 paths); runs use `Run-ClientCheck.ps1 -SeedState state/test-work/<dir>` with `--mode=seeded-kill|seeded-warp` through resume.
- (a) 141 kill objective: quest 65843, tracker 0/3, 1/3, 2/3 then "向瓦林報告"; three quest-layer 銀礦爬蟲 appeared on approach. evidence/story/e2e-2/seeded-kill.
- (b) Warp menus: lift attendant (維拉海爾姆) and airship desk (艾麗艾諾拉); the flight reached 132. evidence/story/e2e-2/seeded-warp 04-09.
- (c) w1f1 lights on vs off and Quicksand lights on vs off: evidence/story/e2e-2/seeded-warp 02/03/16/17 (Quicksand on lit, off black).
- (d) Plates: "銀礦爬蟲 / 223/223" readable but small (about 10 px) at 15 m.
- (e) Limit break: fired by hand (L) after the gauge filled naturally to 1/2; the server exposes no fill. evidence/story/e2e-2/limit-break.

### 6. Plate-only NPCs
- `TerritoryNpcs.manifest_due()` checks every 3 s whether data/territories/npcs/<bg>.appearance.json now exists; no hard-coded pack list. A manifest `heightScale` of null (most entries) is read as 1.0 (this crashed `_attach` 500 times before the fix).
- s1t1 entry after the manifests: drawn 16 of the placements in range, plate-only 1, hidden by population 10 (evidence/story/e2e-2/packs check.json step pack-128).
