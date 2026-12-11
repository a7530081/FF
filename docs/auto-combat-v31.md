# V3.1 authoritative acquired-loadout combat

## 將玩家打法用於職業 AI

每條循環記錄實際擁有的技能、資源與連擊前置、適用敵數、隊友位置，以及哪些情況應該中斷。先測一般情況，再用同一個角色測一個會改變決定的情況。例如戰士在相同的雙目標戰鬥分別以充足與危急血量進入凶殘裂後的技能窗口，應看得到不同的下一擊。用施法事件、命中、資源與走位確認決定生效。新的轉職能力只在職業、永久資格和局內構築都允許時加入決策。

小隊測試至少區分誰操控移動、誰開啟 AUTO、誰是 AI。用一名玩家加 AI 測帶怪、走位與治療支援，另用獨立帳號測玩家換位、選敵與個人結算。已鎖定的敵技、移動時間、視線、治療詠唱及冷卻都保留，讓錯過時間窗口的結果反映在戰鬥中。

## 坦克帶怪與收隊

風切採石場的霸星蛛蠍剩餘 56% 生命時，在東、西兩側各出現一隻伴星蛛蠍。兩蠍出生點相距 7.60 公尺，採用本作野外近戰怪的追速 1.55 公尺／秒，抵達目標 1.15 公尺內準備近戰。以前一版配置對照，只有這兩隻增援的追速與停距有變動。黑魔三流派的 48 場單人測量留作該版基線。[副本設定](../config/dungeons/windcut-quarry.json) · [黑魔比較基線](../evidence/combat/build-comparison.md)

兩組隔離帳號各用咒術士的玩家欄、斧術士坦克、幻術士補師及咒術士 AI 搭檔，永久等級均為 10。經一般副本入口連打兩關，角色使用 AUTO；測試程式代替玩家送出選敵、抽選及結算指令。第一組讓輸出自由選敵，坦克在第 1,092 個 tick 抓住東蠍後往西蠍走了 1.80 公尺，第 1,116 個 tick 停車。兩隻活蠍最近相距 3.41 公尺，西蠍在下一發超壓斧前被玩家咒術士擊倒。第二組讓玩家指定首領，兩蠍自行靠近，最短相距 1.22 公尺。坦克同一發超壓斧命中首領與兩隻增援；當下兩蠍均存活並以坦克為第一仇恨，各有 5,500 點。[自由選敵場](../evidence/combat/tank-pull-quarry-free-target.json) · [指定首領場](../evidence/combat/tank-pull-quarry.json)

兩場的前庭敵人與第二關首領都保持配置座標。首領的環形震波、落石與橫風均有讀條和結算；兩場都擊倒兩名必要首領，玩家領取 6,540 永久職業經驗。使用 `tests/verify_quarry_tank_pull.py --leader-target free-selection` 或 `--leader-target boss-focus` 可重跑；新的紀錄會存入 `state/test-work/quarry-pull/`。抽選與隊友輸出時機會影響是否需要主動帶怪。[雙關驗收工具](../tests/verify_quarry_tank_pull.py)

拉怪途中若小怪脫離坦克並對補師或輸出產生正仇恨，AI 坦克在巡查周圍目標時會優先找回威脅補師的普通敵人。測試中，坦克以飛斧接回 12 公尺外的小怪。下一擊的仇恨已轉移，敵人先前鎖定補師的讀條仍然有效；補師與隊友需要處理已經發生的危險。其他坦克已接住的敵人沿用分工。[丟失仇恨與鎖定目標驗收](../evidence/combat-checks-v31.json)

中央薩納蘭三波怪潮的實際隊伍由一名真人角色與三名 AI 組成。隊長關閉自動戰鬥，斧術士三波都完成一次拉怪、停車及範圍攻擊。三次超壓斧分別擊中 2、4、6 隻敵人；同時持有正仇恨且鎖定坦克的敵人最多 6 隻。角色永久等級在隔離存檔設為 10。[三波伺服器座標與仇恨](../evidence/combat/tank-pull-field.json)

對使用正面扇形或直線攻擊的首領，持有仇恨的 AI 坦克會站到隊友另一側，維持近戰距離。站位需有視線，並避開現有地板與預警。對照測試中，同一個正面扇形在 AI 坦克站位後沒有打到後排；由玩家控制、維持起始站位的對照組，後排實際受到 160 點傷害。已鎖定的施放方向沿用原本預警。

本作的 AI 坦克先用傷害建立仇恨。已拉住身邊一隻會追人的普通怪時，若另一隻尚未拉住的普通怪在 5～15 公尺內、可見且補師能支援，坦克才會繼續靠近。坦克生命至少 60%，補師須在 18 公尺內、有視線、生命高於一半且 MP 至少 20%。到達 3 公尺內、補給條件消失或經過 4 秒時停下，留 3 秒讓敵人聚攏。地板與敵方預警優先迴避。上述距離與時間是本作的初版隊伍戰術參數。真人坦克的 AUTO 只接管技能，移動由玩家控制。

已習得超壓斧時，身周至少兩隻敵人可被範圍戰技命中才自動揮斧，傷害與仇恨逐隻結算。戰士的生命低至一半且已接好凶殘裂時，先以暴風斬完成連擊回血，再恢復範圍輸出。測試驗過能合拉的兩組怪、補師太遠、拉怪中途補師離開及真人自行走位；同一組兩隻敵人另比較戰士生命充足與危急時的技能順序。[權威戰鬥驗收](../evidence/combat-checks-v31.json) · [台服戰士職業指南](https://www.ffxiv.com.tw/web/intro/guide/battle/warrior/)

## 雷系的目標選擇

雷系 AUTO 依實際落雷位置選擇單體或範圍，計算尚未附上持續傷害或三秒內需更新的敵人。未指定目標時，可對一旁密集的敵群使用範圍雷；指定尚待上雷的孤立目標時，優先在該目標使用單體雷。已持有哪一種版本、射程及視線均納入判定。[孤立目標與三隻群怪同場驗收](../evidence/combat-checks-v31.json)

## 法系職能與首領預警

AUTO 會在預計命中前兩秒內評估攻擊。單體機制讀取敵人已鎖定的隊員，地面機制則以隊員目前的移動方向預估命中位置。即使正在詠唱或共用冷卻中，法系仍可用昏亂替隊伍減傷。隊友施放的昏亂若涵蓋命中時間，其他人保留自己的冷卻。沉穩詠唱只處理威脅自己的擊退，或會打斷自己當前詠唱的攻擊。兩秒是本作 AUTO 的反應窗口。

兩名黑魔面對八秒預告的單體魔法擊退時，實測共施放一次昏亂，受擊者另用沉穩詠唱，100 點傷害降為 90，角色留在原位。五個法系職能的戰術說明使用本作實際冷卻與持續時間，包括昏亂 98 級延長及即刻詠唱 94 級縮短。催眠沿用本作瞬發戰術版本，冷卻 30 秒，對普通敵人有效。[戰鬥驗收](../evidence/combat-checks-v31.json) · [台服職能與特性](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/)

## 黑魔導士的穢濁與異言演出

穢濁（7422）在主要目標出現黑紫色球體與擴散環，每個受擊目標各自觸發原打擊特效與音效。異言（16507）沿單一目標展開紫色螺旋。兩招從台服 Action 的施放與命中時間軸載入原粒子模型、貼圖與音軌。原黑魔動作 `cbbm_mgc_blk_3` 用於收招；70 級穢濁另有起手與持續詠唱。18 種身形共用原動作，依各自身形骨架轉換。[穢濁命中](../evidence/client/polyglot/foul-impact.png) · [異言命中](../evidence/client/polyglot/xenoglossy-impact.png) · [台服資產對照](../evidence/client/polyglot/source.json)

86 級驗收先擊倒採石場敵人，經升級抽選取得各招，再由實際技能列施放。穢濁命中兩隻，異言命中一隻，每次消耗一層通曉。70 級角色以暴雪啟動天語，30 秒後取得通曉。其穢濁詠唱 120 刻（2 秒），共享冷卻為 2.5 秒。80 級學到特性後穢濁瞬發。原版隨機粒子分布、螢幕扭曲和鏡頭震動仍待重現。[86 級穢濁](../evidence/client/polyglot/foul.json) · [86 級異言](../evidence/client/polyglot/xenoglossy.json) · [70 級詠唱紀錄](../evidence/client/polyglot/foul-70.json)

### AUTO 移動時的瞬發選招

移動時，AUTO 優先施放有通曉可用的瞬發攻擊、悖論、需要補上的雷系持續傷害或火苗觸發的大火焰。一般敵人也能使用尚未集滿的通曉，手動爆發設定則會保留。可用的崩潰能讓角色繼續行動。目標可攻擊、距離與視線允許、MP 與法術資源足夠、共享冷卻結束後，若下一發仍需讀條，AUTO 才用即刻詠唱，其次才用三連詠唱。現有瞬發層數可直接用於這一發，移動詠唱寬限期間則保留兩招。[台服黑魔道士指南](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/) · [逐次權威施法紀錄](../evidence/combat/mobile-instant-planning.json)

採石場以 86 級黑魔向側邊移動並開啟 AUTO。對東側敵人施放異言時，開始與命中在同一刻，通曉從一階降到零，即刻詠唱與三連詠唱均可繼續使用。[採石場 HTTP 實測](../evidence/combat/mobile-instant-quarry.json)

This is the first THM/BLM combat implementation, not complete game or retail encounter reproduction. `src/Reimagined.Combat` consumes the audited 58-ability catalog and a real `Reimagined.Runs.RunState`. The host remains responsible for ownership, saves, eligible drafts, permanent progression, networking and encounter progression. Original archives remain read-only.

## 火光、耀星與靈極心

台服 PvE 火光（Action 162）於 50 級取得，在星極火中且至少有 800 MP 時可施放。58 級的靈極心（Trait 295）讓魔泉、靈極魂與冰寒可給予靈極心，同級的超暴雪也給三階。舊資料列「靈極心效果提高」（Trait 173）的職業、解鎖等級均為 0。台服目前以 58 級特性決定靈極心資格。[台服職業指南](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/) · [本機 Action、Trait、技能說明](../data/jobs/blackmage-source-audit.json)

有一至三階靈極心時，火光消耗所有剩餘靈極心，折扣幅度相同。官方說明寫為當前 MP 的三分之二。7.2 玩家記錄滿魔施放後剩 3,400 MP，XIV in the Shell 也採 66%。本作據此扣除結算當下 MP 的 66%，取整數捨去小數。沒有靈極心時消耗全部 MP。只有原本要抵消星極火額外消耗的一般火系魔法才會觸發本作一階「靈極節約」保留判定。台服伺服器對非整百分比的尾數取整仍待直接量測。[台服火光與超暴雪](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/) · [7.2 玩家紀錄](https://qoonelasoblife.hatenablog.com/entry/2025/04/06/004950) · [模擬器原始實作](https://github.com/xivintheshell/xivintheshell/blob/main/src/Game/Jobs/BLM.ts)

72 級絕望（Action 16505）消耗全部 MP，保留靈極心。100 級耀星（Action 36989）消耗六階星極魂，保留 MP 與靈極心。火苗觸發的大火焰（Action 152）同樣保留 MP 與靈極心，並用掉該次火苗。一般大火焰自 35 級可用，火苗特性自 42 級生效。權威回歸以 57、58、100 級角色經實際技能取得資源，逐次記錄施放前後數字，也中途取消火光以確認未扣資源。[台服職業指南](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/) · [逐次施法紀錄](../evidence/combat/umbral-heart-costs.json)

## 星極火收尾

本作 AUTO 會在下一次火系主攻魔法即將讓 MP 低於收尾技門檻時，先使用已取得的火光或絕望。只取得火光時，單一目標也能使用。兩招都已取得時，絕望的單體威力為 350，火光為 240，半徑 5 公尺內每多一個目標增加 168。AUTO 因此在單體選絕望，兩個可命中目標時選火光。移動中的崩潰會讓位給這次收尾。若有已就緒的魔泉，會等收尾結算再恢復 MP。手動保留模式把火光與絕望交給玩家指令，其餘自動循環持續運作。這些選擇是本作的自動施法策略。[台服黑魔道士職業指南](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/) · [資源、移動及手動情境](../evidence/combat/auto-astral-finishers.json) · [採石場三場伺服器戰鬥](../evidence/combat/astral-finisher-quarry.json)

## 30 級雷脈游移的第一張雷電

只有暴雪與雷電時，舊 AUTO 首次進入靈極冰會取得雲砧，第一次雷電用掉後就停止補雷。現在雷脈游移會在可命中的敵人缺少自己的雷電、或剩餘時間至多三秒時檢查冰火轉換。現有牌組能用火系魔法進入星極火時，仍由該魔法轉換。缺少可用火系魔法時，才用角色已學會且可用的「星靈移位」從冰轉火，取得雲砧，對該敵人施放雷電。星極砲擊與靈極冰嵐繼續按各自的策略用冰火。Action 149 的五秒冷卻及 Action 144 的雲砧條件源自台服；何時自動使用是本作的流派規則。[台服黑魔道士指南](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/) · [本機 Action 與技能說明](../data/jobs/blackmage-source-audit.json)

隔離驗收以 30 級角色和局內可選的雷電為起點，三流派分別進入風切採石場，透過正式選卡指令取得雷電。舊版三者都只對一隻敵人施放雷電。修正後另以遊戲畫面選卡、開啟 AUTO，從戰鬥事件核對實際命中及移位。長時間單體測試另外檢查更新時機、未取得雷電與已有火焰的例外。[修正前](../evidence/combat/thunder-rotation-before.json) · [修正後](../evidence/combat/thunder-rotation.json) · [遊戲畫面](../evidence/combat/thunder-rotation.png) · [HUD 指令](../evidence/combat/thunder-rotation-hud.json)

## Hosting contract

Construct `CombatWorld(SkillCatalog, EncounterDefinition?, ICombatGeometry?, CombatRules?)`, then `AddActor(actorId, run, position, autoPilot)`. Each party owns one world, serialized by the host. Call `Advance()` at 60 Hz and `Snapshot()` for immutable transport views. Coordinates are X/Z metres. `SetMoveInput` normalizes direction and enforces a 4.5 m/s base speed modified by casting and Heavy areas. `RequestAbility` accepts an acquired ability ID, optional target and destination; it returns an explicit accepted/rejected result. `SetTarget(actorId, targetId)` retains a human's living target; null clears it. AI follows configured enemy target priority. A client cannot submit damage or XP.

`SyncLoadout(actorId, run)` preserves health, mana, elemental resources, cooldowns and position. Removing an in-progress ability cancels its cast. A loadout update cannot replace run, permanent level or job. `SetAutoCast`, `SetAutoPilot`, `SetBurstPolicy` and `RemoveActor` support human/AI party control. Choosing an upgrade never pauses another actor. Combat assumes RunService supplies legally acquired prerequisites and slot counts; it additionally checks job, level and rank bounds.

Actor snapshots expose authoritative `PolyglotProgressTicks`, `PolyglotMaximum`, `InstantCharges`, `MovementGraceUntil`, `LeyLinesUntil`, `Firestarter`, `InstantUntil`, `SurecastUntil`, `LucidUntil`, `NextCastAt` and `AbilityCooldowns`. Cooldown values and buff endpoints are absolute world ticks at 60 Hz; the client derives remaining time from the snapshot tick and clamps at zero, without inventing charge/gauge generation. Polyglot's current generation period is 1,800 ticks. Expired timestamp values can remain in the snapshot; they do not imply an active buff.

While Ley Lines is active, the snapshot includes `LeyLinesPosition` in world x/z and the original `LeyLinesStartedAt` tick. Retrace changes the center while preserving the start and expiry. Both optional fields return to null at expiry. The client uses them to place and retire the ground crest for each Black Mage.

Events have monotonically increasing sequence IDs. The snapshot retains the last 1,024 events; the host must consume them every tick or persist its own event log. `enemy-defeated` fires once per spawned enemy; TargetId is the enemy ID, Amount is configured encounter XP and Detail is `boss` or `enemy`. Deduplicate rewards by run, encounter stage and enemy identity. `SpawnEncounter` preserves actor resources and replaces enemies. World access is not thread-safe; use the party host's lock. Combat state restart serialization is not implemented.

## Casting and resource rules

Every spell shares one 150-tick cadence; long casts extend it. Casts commit mana and effects only on successful resolution. Following the user's latest Roguelike direction, movement continues during ordinary hardcasts at 45% normal speed rather than cancelling the cast. The actual catalog's `thm.elemental_aspects.gameplay.castingMovementMultiplier` records this adaptation explicitly; the source audit remains unchanged. Per-spell `castingMovementMultiplier` overrides the job core/default; passive `castingMovementMultiplierBonus` can add movement speed, capped at full speed. `CombatRules` supplies a generic default and an optional stationary-only policy; `requiresStationaryCast` can explicitly constrain an individual spell. These are new game rules, not retail behavior. Instant spells and Mobile Weave grace retain normal speed; Heavy multiplies the resulting speed. Stun/interruption and knockback still cancel unless protected. Invalid/dead/out-of-range/occluded targets cancel before payment. Damage spells require a target within 25 m. Instant spells still obey the same cadence. Triplecast only spends a charge on a spell made instant by that charge, preserving charges for naturally instant spells.

The THM/BLM resource component tracks 10,000 MP, Astral Fire/Umbral Ice stacks, three Umbral Hearts, Polyglot, Thunderhead, Paradox and Astral Soul. Actual acquired generators and spenders control access. AF increases fire mana cost, hearts suppress that increase, and ice restores mana by stack. Opposite-element entry is free and faster at three stacks. Polyglot accrues every 30 seconds of elemental uptime with level-dependent capacity. Fire IV/Flare build Astral Soul, Flare Star spends six, leaving fire clears soul. Three-stack stance transitions generate the Paradox marker under the implemented heart conditions. These are adapted V3.1 rules, not a verified retail server simulation.

The planner uses acquired abilities, build preferences, living enemies, position, resource needs and remaining DoT duration. It selects available group spells when enemy count crosses the build threshold (normally three; ice/control build two). Fire builds spend and recover mana; ice builds prefer control/safety; Thunder builds prefer sustained DoTs and Polyglot. The `manual` burst policy holds burst-tagged abilities until requested, `cooldown` permits them whenever legal, and `situational` considers bosses, groups and resource overflow. Thunder is refreshed near expiry instead of running an independent cooldown loop. Its DoT is per caster per enemy; stronger/recast versions replace that caster's previous Thunder.

The three career-level-one passives have real effects: Quick Incantation multiplies cast duration by 0.85; Frugal Formula multiplies mana cost by 0.8; Frost Prism multiplies ice potency by 1.2. Repeated Blizzard ranks add 18 potency per rank. Astral Focus gives 15% additional fire potency only when the caster stays still through the cast. Utility operations implement barrier, stance swap, mana restoration, instant charges, owned casting fields, ally movement and Polyglot gain. These operations and spatial/DoT/damage handling are reusable; tank/healer jobs have not yet validated the architecture.

The other original V3 passives now have explicit adapted design values, distinct from native source facts. Ice Shatter applies 15-second caster-owned Brittle after three ice hits; the next base-potency-300-or-higher hit consumes it for 50% extra direct damage. Storm Conduction adds 30% damage to at most two other caster-dotted targets within 8 m, without recursive procs. Umbral Shelter converts each excess heart into 5% max-health barrier for 10 seconds, capped at 30%. Mobile Weave grants five seconds of full-speed casting movement after a successful instant spell; expired grace restores the ordinary casting slow. Faster casts also reduce time spent moving slowly. Heart Economy has a seeded 20% chance to preserve an already available heart, never creates a heart or removes its mana discount. Seeded xorshift state derives from actor/run identity, including Firestarter's 40% proc. These values are provisional balance choices recorded here; they are not claims about retail skills.

Umbral Soul requires an ice aspect and no living encounter enemies, respects the shared cadence, builds one stack/heart and restores MP. The planner prepares between encounters. Roles now execute: Swiftcast grants one 10-second instant charge; Lucid restores 550 MP every three seconds for 21 seconds outside Astral Fire; Addle reduces configured magical damage by 10% and physical damage by 5%; Sleep stops nonboss attacks up to 30 seconds and breaks on damage; Surecast prevents configured knockback and cast interruption for six seconds. Enemy attacks explicitly declare damage kind, knockback metres and interruption. These role effects are adapted to this runtime; Sleep currently applies instantly rather than using a retail cast timeline. Roles retain cooldowns. The planner uses Lucid outside fire at low MP, Addle on telegraphs, Surecast against applicable attacks, Swiftcast/Triplecast while moving, and Manafont/Amplifier under burst/resource conditions. Manual burst mode suppresses automated Manafont/Amplifier. An existing instant buff rejects replacement to avoid wasting charges.

## Encounter rules

`EnemyDefinition` carries a native model path, source reference, XP, health and explicit `EnemyAttackDefinition` sequence. Circle, cone, donut and rectangular line telegraphs resolve against authoritative actor positions. Barriers absorb damage; defeat stops attacks; downing cancels a cast. AI uses the same acquired skill planner and moves out of these telegraphs. Geometry comes from `ICombatGeometry`; the default only checks finite broad bounds and is not original-map collision. Source labels/model paths do not imply exact original boss mechanics or timing.

`EnemyPhaseDefinition` triggers once when surviving health reaches its fractional threshold, spawning explicit enemy/part definitions and optionally replacing attacks. A large hit can cross multiple thresholds once each; a lethal hit does not summon fresh adds. `ParentEnemyId` and `DespawnWithParent` clean up dependent targets without generating defeat XP. `TargetPriority` lets AI prefer targetable parts/adds while human manual selection persists. `EnemyDefeatEffect` links a part's defeat to another enemy's stun and timed incoming-damage multiplier, including a configurable sixty-second tail-break vulnerability. Enemy snapshots expose parent, priority, stun end and vulnerability state.

Attacks can apply a timed `PoisonEffectDefinition`, create an `AreaEffectDefinition`, or spawn an enemy template on resolution. Random targeting is seeded; `SpawnAtTarget` uses the selected player's captured cast-start position. Spawned template IDs receive an attack-instance suffix so repeated pods remain distinct. `DespawnOnResolve` supports a one-shot pod detonation without XP. Persistent circular areas can deal periodic damage, refresh a poison debuff on occupants and apply a minimum movement multiplier. Area snapshots expose origin/radius/lifetime; actor snapshots expose poison lifetimes/tick schedule and current movement multiplier. Poison survives leaving an area until its own duration expires. Area instances clear on encounter replacement; ongoing poison can persist into the next encounter. A fifteen-second status with a three-second interval ticks five times, then expires. AI avoids persistent areas as well as telegraphs.

These components support the source-grounded Toto-Rak reconstruction described in `totorak-reference.md`: first/second boss poison, half-health vines, Graffias eighty/thirty-percent adds, half-health targetable tail, linked break effects, pods and Heavy zones. The server owns the actual encounter configuration, names and source labels. Timing, damage, radii, positions, AI priorities and damage multipliers remain reconstruction values. Original model/VFX IDs require independent native validation. A recursive configuration is validated before replacing a live encounter.

## 通曉消耗技與範圍傷害

AUTO 先依玩家的爆發設定及通曉量決定何時花資源，再從當局已學會的消耗技選擇。若只學穢濁，可對單一首領施放；只學異言時也可攻擊敵群中的主目標。兩招皆有時，在沒有額外修正的條件下，單一目標的基礎威力為異言 890、穢濁 600。若主目標五公尺內還有另一名可攻擊敵人，穢濁合計 1,050。敵人站在五公尺外時不列入計算。手動保留爆發設定繼續有效。[台服黑魔道士指南](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/) · [實際副本選卡與傷害](../evidence/combat/polyglot-quarry.json)

火光、穢濁與耀星均以指定敵人承受完整直接傷害，其餘命中敵人分別承受 70%、75% 與 35%。技能卡同步顯示半徑與次目標比例。

## Explicit limitations

`CombatCapabilities.Supports(AbilityDefinition)` and `SupportedAbilityIds(SkillCatalog)` expose a host-side filter without deleting source audit records or changing permanent eligibility/prerequisites. The current combined catalog has 76 supported abilities out of 79; all pool abilities are supported. The only excluded effects are the three party limit breaks: Skyshard, Starstorm and Meteor. They are never drafted or put in the loadout; since 2026-12-05 they are used through the party limit gauge and the `limit-break` command, with a default-on auto rule that fires on a boss when the gauge is full ([server-v31.md, Limit break](server-v31.md#limit-break-2026-12-05-engineering-only)). `ActorSnapshot.UnsupportedAbilities` exposes any acquired excluded effects. Future ability additions must pass both legal pool eligibility and runtime capability filtering.

Fine timing, falloff, damage scaling, trait rank bonuses and exact retail condition changes still need reconciliation and balance work. Cooldown charge systems and some per-level cooldown overrides are not fully implemented. Enochian damage scaling follows the permanent-level thresholds recorded in the TC trait data. Snapshot fields do not yet expose every buff lifetime. Sleep does not yet implement diminishing returns; bosses remain immune. Forced movement checks endpoint/line-of-sight geometry rather than swept original-map collision. Role mitigation uses the encounter's declared damage kind, not inferred native action parameters.

Damage, tank stance and effective healing contribute to enemy enmity. Healing at spell resolution and healing from a weapon combo use the same calculation. The standalone balance rule splits half the actual HP restored across living attack-capable opponents in the encounter, with the healer's stance multiplier. Targets already committed to a cast retain that cast's recipient. Resurrection, original encounter timelines and human play acceptance require separate checks. [FFXIV party combat guide](https://www.finalfantasyxiv.com/beginner/read/read2111.pdf#page=21)

## Repeatable evidence

`tests/Reimagined.Combat.Checks` runs against the actual catalog and writes `evidence/combat-checks-v31.json`. The checks verify low-level legal fallback, moving hardcasts at 45% speed with one MP/damage commit, real rank/passive effects, preserving resources across drafts, fire/ice recovery without negative MP, AoE/Thunder refresh, distinct build profiles, manual burst holding, shared cadence/Triplecast consumption, hearts/soul/Paradox/Polyglot generators and costs, spatial evasion across four shapes, independent party progress, one defeat reward event, all new passive effects, repeatable heart preservation, Umbral Soul, five role effects, runtime pool filtering, threshold adds, linked tail stun/vulnerability and expiry, poison duration, Heavy speed/expiry, random-target pods, human/AI target rules, atomic nested validation, per-spell movement tuning and authoritative HUD timer/charge consistency. The previous default movement-cancellation check was deliberately replaced following the new user rule; an explicitly configured stationary-only policy remains tested. This is headless engineering evidence only.

Build with the workspace .NET 8 SDK, `MSBuildEnableWorkloadResolver=false`, `-m:1 -p:BuildInParallel=false`, then execute `tests/Reimagined.Combat.Checks/bin/Release/net8.0/Reimagined.Combat.Checks.dll` from the workspace root. Optionally pass an absolute project root. Do not pass restore-only flags after `dotnet run`, where they can become application arguments.

## 吟遊詩人的弱化解除

吟遊詩人永久等級 35 且交付職業任務 66622 後，入場即取得光陰神的禮讚凱歌（台服 PvE Action 3561）。玩家可對自己或 30 公尺內視線可達的一名隊員使用，獨立冷卻 45 秒。目標身上有可解除的弱化時，解除其中一項。否則得到 30 秒防護，阻擋下一項可解除的弱化，該次攻擊的直接傷害照常結算。手動可預先保護隊友；本作 AUTO 保留技能直到發現可解除狀態，若多名隊員符合條件，優先救助目前生命比例最低者。[台服技能原表](../data/jobs/bard-source-audit.json) · [官方 PvE 指南](https://na.finalfantasyxiv.com/jobguide/bard/) · [權威規則測試](../evidence/combat-checks-v31.json)

黑衣森林的神槍昆古尼爾施加的束縛（Status 13）可解除。托托・拉克千獄改版後，前兩位首領酸霧的中毒曾由玩家實測為無法解除；目前每種毒由對應遭遇明確指定可解除性。兩名玩家的 Godot 客戶端實測由詩人點選隊友施放，圖示 2609、PvE Status 866 的原圖 212611 及受術者位置均有紀錄。[千獄改版玩家實錄](https://jp.finalfantasyxiv.com/lodestone/character/1302030/blog/5000202/) · [施放者](../evidence/client/bard/paean/bard.png) · [受術隊友](../evidence/client/bard/paean/peer.png)

## 吟遊詩人的戰歌與隊伍增益

30 級弓術士完成《詩與弓交織的旋律》可轉為吟遊詩人。測試從格里達尼亞的職業日誌接取任務，逐步拜訪人物、找回護身符、交付後帶著短弓進入四人副本。賢者的敘事謠持續 45 秒，冷卻 120 秒，在距離 50 公尺內使隊友傷害提高 1%。同曲增益取一份。詩心每 3 秒有 80% 機率觸發，將尚未恢復的失血箭充能時間減少 7.5 秒。失血箭的原始冷卻群組 10 有 2 次充能，每次恢復需 15 秒；本地特性於吟遊詩人 84 級提高至 3 次。死亡箭雨的原任務門檻為 66624，仍待後續篇章。[台服吟遊詩人指南](https://www.ffxiv.com.tw/web/intro/guide/battle/bard/) · [權威戰鬥檢查](../evidence/combat-checks-v31.json)

歌曲啟動時才會顯示戰歌量譜與倒數。琴身、五線譜、裝飾及時間條取自台服 JobHudBRD0；小隊清單逐人讀取來源詩人與 Status 2217，顯示原狀態圖 212603。賢者的敘事謠觸發詩心時短暫亮起提示；沒有消耗階數。兩個玩家帳號與兩名 AI 已通過職業日誌和歌曲介面檢查。[實際玩家操作與畫面](../evidence/client/bard/party-render.json) · [原生量譜圖塊](../evidence/client/bard/gauge-source.json) · [雙客戶端音畫](../evidence/client/bard/bard.json)


## 資料驅動規劃器與通用機制（2026-12-05）

以下全部是工程檢查與模擬器結果，不是實機或人工試玩證據。

### 規劃器
`PlanCast`（src/Reimagined.Combat/Planning.cs）依職業與等級區段，執行 `data/jobs/strategies/<job>.json` 的步驟。步驟分兩種：
- **通用選擇器**：heal-forecast、cleanse、acquire-target、song、charged-arrow、haste-on-boss、mitigation-on-telegraph、barrier-when-low、combo-heal、area-sweep、priority。
- **規則**：寫成 `when` 條件加 `do` 技能清單，可指定 `target` 為 enemy / self / ally-lowest / ally-dead / cotank。

`weave: true` 的規則只在 GCD 轉動的空檔由 `PlanWeave` 觸發，條件是動畫硬直結束時間不晚於下一個 GCD（不卡 GCD）。程式碼沒有寫死任何技能 id。條件語法在 src/Reimagined.Runs/Strategy.cs，載入時解析，語法不明就拒絕載入。

### 通用機制（src/Reimagined.Combat/Kit.cs）
- **時間軸**：GCD 與 oGCD；每個技能的 GCD 長度與加速；動畫硬直（技能值或職業組預設，MRD/WAR/GLA/PLD 為 0.6 秒）；充能與冷卻群組。
- **連擊**：多段連擊、連擊時限，以及不中斷連擊的技能。
- **方位與觸發**：背面、側面方位；觸發機率。
- **狀態**：增益、減益、DoT、HoT、護盾、層數、延長已存在的狀態（含上限）。
- **隊伍與職能**：隊伍增益；坦克姿態、仇恨、挑釁、退避、打斷、眩暈；復活；範圍治療。
- **量譜**：由資料定義，取得、消耗、門檻與定時產生（`generationSeconds`）都在資料裡，溢出時發出 `resource-overcapped` 事件。
- **特性**：依等級取代的傷害或治療倍率，由 TC Trait 描述推導。
- **歌曲**：依 `songPriority` 循環；歌曲綁定的量譜在歌曲結束時清空。
- **箭**：範圍型充能箭。

快照新增 `resources`、`effectStatuses`、`animationLockUntil`、`comboLast`、`comboUntil` 欄位。

### 模擬器
執行 `tests/Reimagined.JobSim simulate <project> [out] [seconds]`。輸出 `evidence/jobs/strategy-sim.tsv`，內容是每職業、每區段起點與錨點等級，在木人、四隻怪、與 AI 同伴組隊三種情境下的：
- DPS 與 HPS；
- GCD 數與估算的空轉 GCD；
- 量譜溢出量；
- 隊伍倒地次數；
- 各技能使用次數。

### 保持不變的部分
- THM/BLM 的 golden 事件軌跡逐字不變。
- 前述差異清單中 BLM 的三項（火苗觸發、星極火焰、三連詠唱）不在本次修改範圍內。
