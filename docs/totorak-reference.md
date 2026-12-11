# Toto-Rak reference and implementation gap

## 托托・拉克的黏網與毒液飛散

霸星蛛蠍對一名玩家詠唱「黏網」1.5 秒，詠唱結束時在該玩家當下的位置生出「小食腐獸苞」。花苞無法選取，會自行以「毒液飛散」詠唱 3 秒。玩家可以在讀條結束前跑出圓形範圍避開傷害和中毒。台服 Action 698 是單體技能，Action 730 的原始範圍欄位為 6。實戰記錄衍生的首領模組將花苞中心至爆炸邊緣定為 7.05 公尺，本作用同一距離判定。傷害、中毒時間及下一次施放時間沿用本作配置。[首領模組與招式欄位](https://github.com/awgil/ffxiv_bossmod/blob/master/BossMod.Modules/RealmReborn/Dungeon/D05Totorak/D053Graffias.cs) · [改版後實戰圖](https://www.kariburoworld.com/?p=504) · [6.1 官方更新說明](https://eu.finalfantasyxiv.com/lodestone/topics/detail/808eb196b065ebd1b6ec130fac1402d99f7f90a4)

花苞外觀來自台服 BNpcName 437、BNpcBase 572、ModelChara 486、ExportedSG 1786。原生場景 `sgbg_f1r1_ochu2.sgb` 包含一個 `f1r1_k1_ochu2.mdl`，角色比例為 0.7。共用戰鬥測試使用正式副本配置，比對移動中的受選玩家落點、最後一刻走出範圍和留在範圍內兩種結果，並驗證目標選擇及範圍攻擊均無法破壞花苞。[副本配置](../config/dungeons/totorak-study.json) · [戰鬥回歸](../evidence/combat-checks-v31.json)

Source: [灰機 Wiki: 监狱废墟托托·拉克千狱](https://ff14.huijiwiki.com/wiki/%E7%9B%91%E7%8B%B1%E5%BA%9F%E5%A2%9F%E6%89%98%E6%89%98%C2%B7%E6%8B%89%E5%85%8B%E5%8D%83%E7%8B%B1). Actually read through the in-app browser on 2026-12-04. Visible last-edit link: diff 1858977. The page distinguishes the 6.1 redesign from older mechanics. Local TC ContentFinderCondition1 → territory1039 → f1r1 native scene independently identifies the current map.

The reference describes three bosses. The first two are Coeurl O'Nine Tails: nearby poison lasts fifteen seconds, and the second summons two Guard Vines below half health. Graffias uses a surrounding attack, a forward rectangular knockback and player-targeted pods. Two additional scorpions appear at eighty and thirty percent health. Its tail becomes targetable at half health; breaking it briefly disables the boss and increases damage taken for sixty seconds. Tail poison fields, exploding poison pods and a slowing ground hazard require separate entities/status handling.

These are paraphrased research notes, not complete original server scripts. Exact cast times, cadence, damage, target rules and modern TC differences still need independent verification. The local source Action/BNpc/model/animation/VFX/music IDs are not established by the Wiki prose. Keep unsupported references explicit rather than assigning every enemy the same scorpion mesh.

The shared authority now implements three configurable boss stages, health-threshold adds, timed poison, movement effects, targetable tail, break-state vulnerability and four verified native enemy model/material variants. Actual client progression through settlement is recorded in evidence/client/full-run.json. Encounters currently share a compact arena; exact traversal, native enemy animation/VFX, pacing and human acceptance remain incomplete.

## Independent footage and conflicting thresholds (2026-12-04)

The [official6.1 patch notes](https://eu.finalfantasyxiv.com/lodestone/topics/detail/808eb196b065ebd1b6ec130fac1402d99f7f90a4) confirm changes to dungeon progression and Graffias mechanics. Pre6.1 routes and pod placement cannot establish the currentTC encounter.

[DemonSlayerGaming1's6.1 walkthrough](https://www.youtube.com/watch?v=kspZoQSqCm0), published2022-05-06, was opened in the browser, with actual5:21/5:37 boss frames inspected and the transcript exported. The arena starts without the former surrounding pods; two adds appear in the sampled footage. The narration identifies a frontal line attack and describes a glowing tail striking the floor to form a poison pool, followed by a breakable tail and vulnerability. This supports the presentation sequence, not frame-accurate timing or an exact health threshold. The dark purple original scene also clearly differs from the current white structural materials.

Unresolved: the [6.1 IcyVeins guide](https://www.icy-veins.com/ffxiv/the-thousand-maws-of-toto-rak-dungeon-guide) gives70% first adds and40% tail, while other references give80%/50% or50% with four adds. The video describes Realm Shaker as a tank attack; textual guides describe nearby or party damage. These are conflicting claims, not interchangeable evidence. Current config percentages, shapes, damage and cadence remain reconstructed until version-matched execution evidence resolves them. Do not claim the existing orange/green debug geometry is original VFX.
