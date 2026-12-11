# Boss mechanic tables (lane-duty)

Engineering only. Columns: mechanic = BossMod action symbol (community, Global, commit 6e74941cb3, NOT a TW or official script); TC name/cast/range = installed TC Action sheet row (client_sheet, read);
source classes: **local** = the TC Action sheet row exists (name, cast, recast, range, omen); **observation** = BossMod source says who uses it and the shape (community, unverified for TW); **none** = timing, phase order, targeting weights, enrage, add counts (no source exists).
A boss without a BossMod module has no mechanic table at all: every row would be **none**.

## 天然要害沙斯塔夏溶洞 (CFC 4, territory 1036)

### 銳牙夸爾 (BNpcName 1204) - mid
BNpcBase candidates by tier: legacy layout [411]; observed {'411': 4}.

| mechanic (BossMod) | TC name | cast s | recast s | range | caster (base) | source: existence/name/cast | source: shape/user | source: timing/AI |
|---|---|---|---|---|---|---|---|---|
| AutoAttack (870) | 攻擊 | 0.0 | 0.0 | 0 | Boss (411) | local | observation | none |
| ChargedWhisker (351) | 蓄能晶鬚 | 3.0 | 6.0 | 3 | Boss (411) | local | observation | none |

Components (BossMod source lines): ChargedWhisker : Components.StandardAOEs(module, AID.ChargedWhisker, 6.15f); new ArenaBoundsCircle(20)

**改編 minimal script (proposal, not the original)**: 1 entries, inputs: TC Action rows (name, cast, recast, range, omen); BossMod action-to-caster links and component names (community, Global); no source for: phase thresholds, order, timers, enrage, target selection weights (implementation_choice).

### 麥迪森船長 (BNpcName 1382) - mid
BNpcBase candidates by tier: legacy layout [413, 416, 2281]; observed {'413': 35, '416': 41, '2281': 2}.

| mechanic (BossMod) | TC name | cast s | recast s | range | caster (base) | source: existence/name/cast | source: shape/user | source: timing/AI |
|---|---|---|---|---|---|---|---|---|
| AutoAttack (870) | 攻擊 | 0.0 | 0.0 | 0 | Boss (413) | local | observation | none |
| FastBlade (9) | 先鋒劍 | 0.0 | 2.5 | 0 | BossSecond (416) | local | observation | none |
| Sandslinger (1000) | 揚沙 | 0.0 | 20.0 | 0 | BossSecond (416) | local | observation | none |

Components (BossMod source lines): MadisonAdds : Components.AddsMulti(module, [OID.ShallowtailReaver, OID.S; new ArenaBoundsCircle(20)

**改編 minimal script (proposal, not the original)**: 2 entries, inputs: TC Action rows (name, cast, recast, range, omen); BossMod action-to-caster links and component names (community, Global); no source for: phase thresholds, order, timers, enrage, target selection weights (implementation_choice).

### 海虎牙 鄧恩 (BNpcName 1206) - final
BNpcBase candidates by tier: legacy layout [417]; observed {'417': 8}.

| mechanic (BossMod) | TC name | cast s | recast s | range | caster (base) | source: existence/name/cast | source: shape/user | source: timing/AI |
|---|---|---|---|---|---|---|---|---|
| AutoAttack (870) | 攻擊 | 0.0 | 0.0 | 0 | Boss (417) | local | observation | none |
| TrueThrust (722) | 精準刺 | 0.0 | 6.0 | 0 | Boss (417) | local | observation | none |
| JumpingThrust (834) | 跳衝刺 | 0.0 | 20.0 | 0 | Boss (417) | local | observation | none |
| Hydroball (556) | 水力球 | 3.5 | 30.0 | 6 | Boss (417) | local | observation | none |
| WaterCannon (555) | 水槍 | 0.0 | 6.0 | 0 | BaleenGuard (418) | local | observation | none |
| Ambuscade (835) | 奇襲 | 0.0 | 0.0 | 8 | BaleenGuard (418) | local | observation | none |

Components (BossMod source lines): Hydroball : Components.StandardAOEs(module, AID.Hydroball, new AOEShap; new AOEShapeCone(8, 45.Degrees()); BaleenGuards : Components.Adds(module, (uint)OID.BaleenGuard, 1); new ArenaBoundsCircle(20)

**改編 minimal script (proposal, not the original)**: 5 entries, inputs: TC Action rows (name, cast, recast, range, omen); BossMod action-to-caster links and component names (community, Global); no source for: phase thresholds, order, timers, enrage, target selection weights (implementation_choice).

## 地下靈殿塔姆・塔拉墓園 (CFC 2, territory 1037)

### 虛無魂魔 (BNpcName 455) - mid
BNpcBase candidates by tier: legacy layout [567]; observed {'567': 18}.

| mechanic (BossMod) | TC name | cast s | recast s | range | caster (base) | source: existence/name/cast | source: shape/user | source: timing/AI |
|---|---|---|---|---|---|---|---|---|
| AutoAttack (870) | 攻擊 | 0.0 | 0.0 | 0 | Boss (567) | local | observation | none |
| Enthunder (430) | 賦雷 | 1.5 | 30.0 | 0 | Boss (567) | local | observation | none |
| DarkOrbs (911) | 暗天球 | 0.0 | 6.0 | 0 | Boss (567) | local | observation | none |
| Condemnation (912) | 定罪 | 2.5 | 6.0 | 6 | Boss (567) | local | observation | none |

Components (BossMod source lines): Condemnation : Components.StandardAOEs(module, AID.Condemnation, new AOES; new AOEShapeCone(7, 45.Degrees()); new ArenaBoundsCircle(20)

**改編 minimal script (proposal, not the original)**: 3 entries, inputs: TC Action rows (name, cast, recast, range, omen); BossMod action-to-caster links and component names (community, Global); no source for: phase thresholds, order, timers, enrage, target selection weights (implementation_choice).

### 主宰者 加爾梵斯 (BNpcName 73) - final
BNpcBase candidates by tier: legacy layout [76]; observed {'76': 18}.

| mechanic (BossMod) | TC name | cast s | recast s | range | caster (base) | source: existence/name/cast | source: shape/user | source: timing/AI |
|---|---|---|---|---|---|---|---|---|
| AutoAttack (870) | 攻擊 | 0.0 | 0.0 | 0 | Boss (76) | local | observation | none |
| Water (971) | 水花 | 1.0 | 3.0 | 0 | Boss (76) | local | observation | none |
| DrainTouch (988) | 吸血之觸 | 0.0 | 25.0 | 0 | Boss (76) | local | observation | none |
| MindBlast (987) | 精神衝擊 | 5.0 | 60.0 | 8 | Boss (76) | local | observation | none |
| HellSlash (341) | 地獄揮 | 0.0 | 6.0 | 0 | SkeletonSoldier (126) | local | observation | none |

Components (BossMod source lines): MindBlast : Components.StandardAOEs(module, AID.MindBlast, 9.95f); GalvanthAdds : Components.AddsMulti(module, [OID.InconspicuousImp, OID.Sk; new ArenaBoundsCircle(18)

**改編 minimal script (proposal, not the original)**: 4 entries, inputs: TC Action rows (name, cast, recast, range, omen); BossMod action-to-caster links and component names (community, Global); no source for: phase thresholds, order, timers, enrage, target selection weights (implementation_choice).

### 遺恨者 奧克塔韋爾 (BNpcName 119) - candidate
BNpcBase candidates by tier: legacy layout [137]; observed {'137': 4}.

No mechanic source: no BossMod module and no local AI data (boss-pack candidate by layer name only).

### 衛月祭司 (BNpcName 79) - candidate
BNpcBase candidates by tier: legacy layout [82, 83]; observed {'82': 4, '83': 4}.

No mechanic source: no BossMod module and no local AI data (boss-pack candidate by layer name only).

## 封鎖坑道銅鈴銅山 (CFC 3, territory 1038)

### 憤怒的科托斯 (BNpcName 548) - mid
BNpcBase candidates by tier: legacy layout [107]; observed {'14460': 8, '9020': 8}.

| mechanic (BossMod) | TC name | cast s | recast s | range | caster (base) | source: existence/name/cast | source: shape/user | source: timing/AI |
|---|---|---|---|---|---|---|---|---|
| AutoAttack (870) | 攻擊 | 0.0 | 0.0 | 0 | Boss (14460) | local | observation | none |
| GrandSlam (28545) | 超猛擊 | 5.0 | 0.0 | 0 | Boss (14460) | local | observation | none |
| LumberingLeapJumpFirst (28543) | 飛撲 | 8.0 | 0.0 | 0 | Boss (14460) | local | observation | none |
| LumberingLeapAOE (28544) | 飛撲 | 9.0 | 0.0 | 12 | Helper (9020) | local | observation | none |
| LumberingLeapJumpRest (28549) | 飛撲 | 0.0 | 0.0 | 0 | Boss (14460) | local | observation | none |
| ColossalSlam (28546) | 巨大抨擊 | 4.0 | 0.0 | 30 | Boss (14460) | local | observation | none |
| Catapult (28547) | 投石 | 5.0 | 0.0 | 0 | Boss (14460) | local | observation | none |

Components (BossMod source lines): GrandSlam : Components.SingleTargetCast(module, AID.GrandSlam); LumberingLeap : Components.StandardAOEs(module, AID.LumberingLeapAOE, new ; new AOEShapeCircle(12); ColossalSlam : Components.StandardAOEs(module, AID.ColossalSlam, new AOES; new AOEShapeCone(30, 30.Degrees()); Catapult : Components.SingleTargetCast(module, AID.Catapult, "Single-; new ArenaBoundsCircle(15)

**改編 minimal script (proposal, not the original)**: 6 entries, inputs: TC Action rows (name, cast, recast, range, omen); BossMod action-to-caster links and component names (community, Global); no source for: phase thresholds, order, timers, enrage, target selection weights (implementation_choice).

### 怒水腐液 (BNpcName 554) - mid
BNpcBase candidates by tier: legacy layout [948, 949, 950, 951]; observed {'14448': 12}.

| mechanic (BossMod) | TC name | cast s | recast s | range | caster (base) | source: existence/name/cast | source: shape/user | source: timing/AI |
|---|---|---|---|---|---|---|---|---|
| AutoAttack (872) | 攻擊 | 0.0 | 0.0 | 0 | Boss (14448) | local | observation | none |
| Syrup (28462) | 黏稠液 | 4.0 | 0.0 | 4 | Boss (14448) | local | observation | none |
| FluidSpread (28461) | 流散 | 5.0 | 0.0 | 0 | Boss (14448) | local | observation | none |
| Divide (28463) | 分裂 | 3.0 | 0.0 | 0 | Boss (14448) | local | observation | none |
| DivideAppear (28464) | - | 0.0 | 0.0 | 0 | IchorousDrip (14449) | local | observation | none |
| Burst (28465) | 飛散 | 6.0 | 0.0 | 8 | IchorousDrip (14449) | local | observation | none |

Components (BossMod source lines): Syrup : Components.StandardAOEs(module, AID.Syrup, 4); FluidSpread : Components.SingleTargetCast(module, AID.FluidSpread); Divide : Components.StandardAOEs(module, AID.Burst, new AOEShapeCir; new AOEShapeCircle(8); new ArenaBoundsCircle(20)

**改編 minimal script (proposal, not the original)**: 5 entries, inputs: TC Action rows (name, cast, recast, range, omen); BossMod action-to-caster links and component names (community, Global); no source for: phase thresholds, order, timers, enrage, target selection weights (implementation_choice).

### 強腕的居格斯 (BNpcName 101) - final
BNpcBase candidates by tier: legacy layout [112]; observed {'9020': 24, '14537': 12}.

| mechanic (BossMod) | TC name | cast s | recast s | range | caster (base) | source: existence/name/cast | source: shape/user | source: timing/AI |
|---|---|---|---|---|---|---|---|---|
| AutoAttack (6499) | 攻擊 | 0.0 | 0.0 | 0 | Boss (14537) | local | observation | none |
| GiganticSwing (28762) | 巨型揮擊 | 6.0 | 0.0 | 40 | Boss (14537) | local | observation | none |
| GiganticSmash (28760) | 巨型碎擊 | 6.0 | 0.0 | 10 | Boss (14537) | local | observation | none |
| GiganticBlast (28761) | 巨型衝擊 | 6.0 | 0.0 | 8 | Helper (9020) | local | observation | none |
| GrandSlam (28764) | 超猛擊 | 5.0 | 0.0 | 0 | Boss (14537) | local | observation | none |
| ColossalSlam (28763) | 巨大抨擊 | 4.0 | 0.0 | 40 | Boss (14537) | local | observation | none |

Components (BossMod source lines): GiganticSwing : Components.StandardAOEs(module, AID.GiganticSwing, new AOE; new AOEShapeDonut(4, 40); GiganticSmash : Components.StandardAOEs(module, AID.GiganticSmash, 10); GiganticBlast : Components.StandardAOEs(module, AID.GiganticBlast, new AOE; new AOEShapeCircle(8); GrandSlam : Components.SingleTargetCast(module, AID.GrandSlam); ColossalSlam : Components.StandardAOEs(module, AID.ColossalSlam, new AOES; new AOEShapeCone(40, 30.Degrees()); new ArenaBoundsCircle(20)

**改編 minimal script (proposal, not the original)**: 5 entries, inputs: TC Action rows (name, cast, recast, range, omen); BossMod action-to-caster links and component names (community, Global); no source for: phase thresholds, order, timers, enrage, target selection weights (implementation_choice).

## 伊弗利特討伐戰 (CFC 56, territory 1045)

### 伊弗利特 (BNpcName 1185) - final
BNpcBase candidates by tier: legacy layout [207, 401]; observed {'207': 13, '401': 6}.

| mechanic (BossMod) | TC name | cast s | recast s | range | caster (base) | source: existence/name/cast | source: shape/user | source: timing/AI |
|---|---|---|---|---|---|---|---|---|
| AutoAttack (872) | 攻擊 | 0.0 | 0.0 | 0 | Boss (207) | local | observation | none |
| Incinerate (453) | 焚燬 | 0.0 | 0.0 | 10 | Boss (207) | local | observation | none |
| VulcanBurst (454) | 火神爆裂 | 0.0 | 0.0 | 16 | Boss (207) | local | observation | none |
| Eruption (455) | 噴發 | 2.2 | 0.0 | 0 | Boss (207) | local | observation | none |
| EruptionAOE (733) | 噴發 | 3.0 | 0.0 | 8 | Helper (401) | local | observation | none |
| Hellfire (458) | 地獄火焰 | 2.0 | 0.0 | 30 | Boss (207) | local | observation | none |
| RadiantPlume (456) | 光輝炎柱 | 2.2 | 0.0 | 0 | Boss (207) | local | observation | none |
| RadiantPlumeAOE (734) | 光輝炎柱 | 3.0 | 0.0 | 8 | Helper (401) | local | observation | none |

Components (BossMod source lines): Incinerate : Components.Cleave(module, AID.Incinerate, new AOEShapeCone; new AOEShapeCone(16, 60.Degrees()); Eruption : Components.StandardAOEs(module, AID.EruptionAOE, 8); RadiantPlume : Components.StandardAOEs(module, AID.RadiantPlumeAOE, 8); Nails : Components.Adds(module, (uint)OID.InfernalNail, 2); new ArenaBoundsCircle(20)

**改編 minimal script (proposal, not the original)**: 7 entries, inputs: TC Action rows (name, cast, recast, range, omen); BossMod action-to-caster links and component names (community, Global); no source for: phase thresholds, order, timers, enrage, target selection weights (implementation_choice).

## 善王莫古爾・莫古XII世殲滅戰 (CFC 66, territory 1067)

### (trial adds and king, names from observation) (BNpcName see observed names) - final+adds
Observed BattleNpc names (territory 1067, AkuTrack observation tier): 絨絨之壁 庫普迪・庫普 [718/base 9020], 絨絨之壁 庫普迪・庫普 [718/base 14620], 毛毛之斧 庫普塔・咔帕 [719/base 14621], 茸茸之癒 庫普洛・奇普 [720/base 9020], 茸茸之癒 庫普洛・奇普 [720/base 14622], 軟軟之弓 庫普括・叩吉 [721/base 9020], 軟軟之弓 庫普括・叩吉 [721/base 14623], 柔柔之力 普庫啦・普奇 [722/base 9020], 柔柔之力 普庫啦・普奇 [722/base 14624], 綿綿之音 普庫嘻・皮叩 [723/base 14625], 蓬蓬之障 普庫吶・帕叩 [724/base 14626], 善王莫古爾・莫古XII世 [725/base 9020], 善王莫古爾・莫古XII世 [725/base 14627]

| mechanic (BossMod) | TC name | cast s | recast s | range | caster (base) | source: existence/name/cast | source: shape/user | source: timing/AI |
|---|---|---|---|---|---|---|---|---|
| AutoAttack1 (870) | 攻擊 | 0.0 | 0.0 | 0 | WhiskerwallKupdiKoop (14620) | local | observation | none |
| AutoAttack1 (870) | 攻擊 | 0.0 | 0.0 | 0 | RuffletuftKuptaKapa (14621) | local | observation | none |
| AutoAttack1 (870) | 攻擊 | 0.0 | 0.0 | 0 | PuknaPakoTheTailturner (14626) | local | observation | none |
| AutoAttack2 (872) | 攻擊 | 0.0 | 0.0 | 0 | FurryfootKupliKipp (14622) | local | observation | none |
| AutoAttack2 (872) | 攻擊 | 0.0 | 0.0 | 0 | PuklaPukiThePomburner (14624) | local | observation | none |
| AutoAttack2 (872) | 攻擊 | 0.0 | 0.0 | 0 | GoodKingMoggleMogXII (14627) | local | observation | none |
| AutoAttack3 (29187) | - | 0.0 | 0.0 | 0 | WoolywartKupquKogi (14623) | local | observation | none |
| SpinningMogshield (29216) | 迴轉莫古盾 | 3.0 | 0.0 | 6 | WhiskerwallKupdiKoop (14620) | local | observation | none |
| ThousandKuponzeSwipe (29215) | 百咕波橫掃 | 5.0 | 0.0 | 20 | RuffletuftKuptaKapa (14621) | local | observation | none |
| MograinOfDeath (29191) | 莫古死亡雨 | 3.0 | 0.0 | 0 | WoolywartKupquKogi (14623) | local | observation | none |
| MograinOfDeathAOE (29192) | 莫古死亡雨 | 6.0 | 0.0 | 6 | Helper (9020) | local | observation | none |
| PomHoly (29211) | 絨絨神聖 | 5.0 | 0.0 | 50 | FurryfootKupliKipp (14622) | local | observation | none |
| PomCure (29212) | 澎澎療傷 | 3.0 | 0.0 | 0 | FurryfootKupliKipp (14622) | local | observation | none |
| MoggledayNightFever (29213) | 莫古狂夜曲 | 5.0 | 0.0 | 30 | PuksiPikoTheShaggysong (14625) | local | observation | none |
| MoogleThrust (29214) | 莫古刺 | 5.0 | 0.0 | 0 | PuknaPakoTheTailturner (14626) | local | observation | none |
| PomMeteor (29193) | 絨絨隕石 | 3.0 | 0.0 | 0 | PuklaPukiThePomburner (14624) | local | observation | none |
| Explosion (29194) | 爆炸 | 0.0 | 0.0 | 5 | Helper (9020) | local | observation | none |
| BigExplosion (29195) | 大爆炸 | 0.0 | 0.0 | 40 | Helper (9020) | local | observation | none |
| MementoMoogle (29217) | 死亡莫古警告 | 6.0 | 0.0 | 50 | GoodKingMoggleMogXII (14627) | local | observation | none |
| PomHolyBoss (29210) | 絨絨神聖 | 5.0 | 0.0 | 50 | GoodKingMoggleMogXII (14627) | local | observation | none |
| ThousandKuponzeCharge (29209) | 千咕波衝鋒 | 5.0 | 0.0 | 0 | GoodKingMoggleMogXII (14627) | local | observation | none |
| GoodKingsDecree1 (29188) | 善王號令 | 4.0 | 0.0 | 0 | GoodKingMoggleMogXII (14627) | local | observation | none |
| PomBog (29207) | 絨絨沼澤 | 5.0 | 0.0 | 8 | PuknaPakoTheTailturner (14626) | local | observation | none |
| MogStone (29203) | 莫古超巨岩 | 3.0 | 0.0 | 0 | GoodKingMoggleMogXII (14627) | local | observation | none |
| MogStoneAOE (29204) | 莫古超巨岩 | 6.0 | 0.0 | 6 | Helper (9020) | local | observation | none |
| GoodKingsDecree2 (29189) | 善王號令 | 4.0 | 0.0 | 0 | GoodKingMoggleMogXII (14627) | local | observation | none |
| MoogleGoRoundBoss (29196) | 莫古飛天亂 | 9.0 | 0.0 | 20 | GoodKingMoggleMogXII (14627) | local | observation | none |
| MoogleGoRoundAdd (29197) | 莫古飛天亂 | 9.0 | 0.0 | 20 | WhiskerwallKupdiKoop (14620) | local | observation | none |
| MoogleGoRoundAdd (29197) | 莫古飛天亂 | 9.0 | 0.0 | 20 | RuffletuftKuptaKapa (14621) | local | observation | none |
| TwinPomMeteor (29205) | 絨絨雙重隕石 | 5.0 | 0.0 | 0 | GoodKingMoggleMogXII (14627) | local | observation | none |
| TwinPomMeteorAOE (29206) | 絨絨雙重隕石 | 5.0 | 0.0 | 6 | Helper (9020) | local | observation | none |
| GoodKingsDecree3 (29190) | 善王號令 | 4.0 | 0.0 | 0 | GoodKingMoggleMogXII (14627) | local | observation | none |
| MogComet (29198) | 莫古隕星 | 3.0 | 0.0 | 0 | GoodKingMoggleMogXII (14627) | local | observation | none |
| MogCometAOE (29199) | 莫古隕星 | 3.0 | 0.0 | 6 | Helper (9020) | local | observation | none |
| PomStone (29200) | 絨絨大巨岩 | 3.0 | 0.0 | 0 | FurryfootKupliKipp (14622) | local | observation | none |
| PomStoneIn (29201) | 絨絨大巨岩 | 5.0 | 0.0 | 10 | Helper (9020) | local | observation | none |
| PomStoneMid (29202) | 絨絨大巨岩 | 5.0 | 0.0 | 20 | Helper (9020) | local | observation | none |
| PomStoneOut (29619) | 絨絨大巨岩 | 5.0 | 0.0 | 30 | Helper (9020) | local | observation | none |
| MogCreation (29208) | 森羅善王 | 3.0 | 0.0 | 50 | GoodKingMoggleMogXII (14627) | local | observation | none |

Components (BossMod source lines): MoogleGoRound : Components.GenericAOEs(module); new AOEShapeCircle(20); PomStone : Components.GenericAOEs(module); SpinningMogshield : Components.StandardAOEs(module, AID.SpinningMogshield, new; new AOEShapeCircle(6); ThousandKuponzeSwipe : Components.StandardAOEs(module, AID.ThousandKuponzeSwipe, ; new AOEShapeCone(20, 45.Degrees()); MograinOfDeath : Components.SpreadFromCastTargets(module, AID.MograinOfDeat; PomHoly : Components.RaidwideCast(module, AID.PomHoly); MoggledayNightFever : Components.StandardAOEs(module, AID.MoggledayNightFever, n; new AOEShapeCone(30, 60.Degrees()); MoogleThrust : Components.SingleTargetCast(module, AID.MoogleThrust); MementoMoogle : Components.RaidwideCast(module, AID.MementoMoogle); PomHolyBoss : Components.RaidwideCast(module, AID.PomHolyBoss); ThousandKuponzeCharge : Components.SingleTargetCast(module, AID.ThousandKuponzeCha; PomBog : Components.VoidzoneAtCastTarget(module, 8, AID.PomBog, OID; MogStone : Components.StackWithCastTargets(module, AID.MogStoneAOE, 6; TwinPomMeteor : Components.CastSharedTankbuster(module, AID.TwinPomMeteorA; MogComet : Components.StandardAOEs(module, AID.MogCometAOE, 6); MogCreation : Components.StandardAOEs(module, AID.MogCreation, new AOESh; new AOEShapeRect(50, 5); new ArenaBoundsCircle(21)

**改編 minimal script (proposal, not the original)**: 32 entries, inputs: TC Action rows (name, cast, recast, range, omen); BossMod action-to-caster links and component names (community, Global); no source for: phase thresholds, order, timers, enrage, target selection weights (implementation_choice).
