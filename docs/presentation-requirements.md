# Presentation requirements and evidence

User steering, 2026-12-04: use original available assets; verify uncertain details online. Cover player skill VFX and enemy performances, not only icons and static models. Installed TC client and exported archives remain read-only. This supplements V3.1 without changing its full-game objective.

## 普通迷宮從尾王到離場

每個普通迷宮要以正常入口跑過最後一擊、通關演出、留在場內、離開副本與返回後的獎勵紀錄，分別保存畫面。中途首領、全滅、重連與野外怪潮另測，避免誤播或重播。錄下通關畫面時也要留意尾王退場、鏡頭、隊員動作與音樂；有過場的副本另核對觸發與略過。原版橫幅文字、圖檔、動畫與停留秒數應分別註明來源。

| 玩家看到或聽到的內容 | 台服依據與本作驗收 |
| --- | --- |
| 通關橫幅 | 台服 Icon 120022 顯示「完成！」；高解析圖為 `ui/icon/120000/tc/120022_hr1.tex`。ScreenImage 4、386、1040 都引用這張圖。僅從圖像無法確定某副本使用哪一列、持續時間或額外提示音。驗收要能看到尾王通關時顯示一次，並測中途首領與全滅。 |
| 勝利音樂 | 逐副本查 InstanceContent 的 WinBGM。托托・拉克千獄使用第 18 號，已有播放紀錄；部分其他副本資料指定靜音。[音樂依據](dungeon-audio.md) |
| 寶箱與分配通知 | 台服 HowTo 216、HowToPage 2090–2094、Addon 390–392。開箱者看到分配視窗，其他隊員可從通知開啟。「需求」「貪婪」「放棄」與可裝備職業條件分別驗收。本作的個人掉落及返回後收據屬 Roguelike 獎勵；普通副本的原生寶箱與多人分配流程仍待接入。[台服迷宮教學](https://www.ffxiv.com.tw/web/intro/beginner/page07.html) |
| 最優隊員推薦 | HowTo 160、HowToPage 1520–1522。通關後由通知區開啟，資格依系統配對的真人決定。親友預組或純 AI 不產生可投票對象。[台服組隊手冊](https://www.ffxiv.com.tw/web/intro/guide/game_manual/pp/) |
| 退出任務 | LogMessage 1538、2018、9590 與 Addon 3792、2545 分別涉及退出點、剩餘時間、功能表及退出確認。測試中須能在通關後留在場內、離場後回看個人成長，重連不應重複領獎。場景出口物件須逐副本查座標與素材。 |

## 內容製作與素材配套流程

視窗的窗框、標題線、按鈕、下拉選單、捲軸與內容圖示都屬於素材配套。先找視窗 ULD 的元件、分片與引用的 TEX，按原邊界拼接可伸縮框，再用台服手冊對照用途。兵裝庫、任務日誌及坐騎一覽的原生框可用 `python tools/engine_route/prepare_window_art.py` 重建，坐騎原圖可用 `python tools/engine_route/prepare_mounts.py --icons-only` 重建。Godot 驗收從城鎮整備及野外坐騎入口進入，執行 `python tools/engine_route/check_collection_windows.py`。[ULD 與 TEX 來源](../evidence/client/collection-windows/window-sources.json) · [官方畫面導覽](https://www.ffxiv.com.tw/web/intro/guide/game_manual/view/index.html)

1. **用事件定義範圍。** 在現有內容任務寫下玩家怎麼進入、會看到或聽到什麼、何時結束。只列這段玩法用到的配套。由負責該內容的人一起接好畫面與聲音。
2. **先找既有對應。** 用職業動作、敵人、坐騎或區域的台服資料列 ID 搜尋既有 manifest、索引和快取。命中就沿用。缺項從該列追到相依檔，按需提取。原始檔案、轉換版本與參數相同時沿用轉換結果。檔名相似只列為候選。遇到時序、掛點或場合不明時，先查官方資料或有版本與時間點的實機片段，再決定綁定。
3. **在用途所屬的 manifest 維護一次。** 保留來源列與欄位、原生路徑、來源與輸出雜湊；分段音效另記音軌、延遲、音量或循環點。多個事件使用同一素材時可引用同一輸出。玩法自行調整的數值寫在內容設定。任務清單和進度文件連到這份紀錄。
4. **按實際觸發點接入。** 權威戰鬥事件驅動施放、命中與狀態；地圖、交戰對象或副本階段驅動配樂。收到重複快照時，同一聲施放或召喚只播一次。離開範圍、取消、倒地、換圖或結算時，清掉已失效的效果。適用情境見下表。
5. **從正常遊戲入口驗收。** 走一遍觸發前、觸發時、結束後，對照預期事件與實際素材 ID。音樂要查切換與循環，音效要查實際播放與時序，持續特效要查位置與消失。保存現有測試輸出、截圖或音訊證據。待真人確認的音量、混音和手感另列。

| 內容 | 同一任務檢查的配套 |
|---|---|
| 玩家技能與敵人招式 | 預警、讀條、動作、釋放、飛行、命中及殘留各自對應的特效與聲音；檢查施法者、武器、目標和地面掛點。 |
| 野外、城鎮與副本 | 查區域、子區域與事件配樂。分別走入探索、雜兵戰、首領交戰、階段改變及結算，回到原區後確認停播或恢復。原作有條件靜音時保留該條件。 |
| 坐騎 | 查該坐騎的召喚聲、騎乘曲、離乘聲、地面與飛行動作。多人載具另驗駕駛及乘客視角，入座不重播召喚聲。 |
| 任務、過場與介面 | 查事件時間軸、對話、鏡頭、音樂接手及操作音。跳過過場、解除狀態或關閉介面後，檢查清理與下一段銜接。 |

遇到新類型時，把可重用的判定加回本流程及現有共用工具，並為第一個真實案例加回歸檢查。個別素材待解碼時，在該內容任務記錄原始 ID、阻礙及下一個可驗證步驟，其他已確認的部分持續整合。來源檔、轉換器或共用播放邏輯變更時，依其使用者重驗。

### 坐騎的能力與解鎖

以台服 Mount ID 作為索引。既有 `state/conversion-cache/mounts/catalog.json` 提供名稱、模型、圖示、座位數與飛行條件；`config/travel/mounts.json` 記錄已接入玩法的坐騎及本作取得途徑。擴充時用 `prepare_mounts.py --mount ID` 和 `prepare_field_riders.py --mount ID` 按需產生該坐騎與各座位的動作。

| 判定 | 來源與驗證方法 |
|---|---|
| 取得與地面速度 | 分開記錄原作取得方式、本作收藏獎勵、地區速度與坐騎本身加速。像加隆德 GL-IS 的地面速度加成要在同區、同進度比較。[官方說明](https://na.finalfantasyxiv.com/blog/003485.html) |
| 飛行 | 檢查角色永久進度、當地飛行許可、該地風脈組及坐騎條件。新生野外核對任務 70058；資料片地區依各區風脈。驗收解鎖前後及跨區結果。[官方 5.3 更新](https://na.finalfantasyxiv.com/lodestone/topics/detail/c2f8c5ba14d9cfaa09d5aab63c5c2da260eae21a) |
| 潛水 | 台服紅蓮主線 68020《遨遊大海！》的水下呼吸事件、地圖可潛水區域與水面交界各自查證。實機驗收須包含淺水、深水、從水面潛入及浮出，支援飛行入水的坐騎另測空中進入。之後擴充紅玉海時一起驗收。[官方任務資料](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/95e7f8b25a3/) · [台服操作手冊](https://www.ffxiv.com.tw/web/intro/guide/game_manual/operation/index.html) · [官方 4.0 更新](https://na.finalfantasyxiv.com/lodestone/topics/detail/8937c86379b2124393409732025dac57f23839bc) |
| 形態與座位 | 逐隻查證觸發方式、原模型與 PAP，再對照地面、轉場、空中及返回後的外觀。各座位需查對應 EID 掛點和乘客姿勢。目前可作為來源對照的例子包括雙座巡航驅逐者與四座雷格里亞 TYPE-G。[台服巡航驅逐者](https://www.ffxiv.com.tw/web/store/product_detail.aspx?id=M0014_260113142208) · [官方雷格里亞飛行與水下展示](https://na.finalfantasyxiv.com/blog/002717.html) |
| 跳躍與起飛 | 台服 Addon 7645–7647 保存「飛行操作類型」與兩種設定說明。原作預設自動，本作依玩家要求預設手動。手動模式首次按下空白鍵是普通跳躍，尚在空中時放開並再按一次才能起飛。自動模式一次按下即可在可飛區起飛。驗收需涵蓋長按、落地後再按、區域鎖飛、乘客與變形坐騎，並確認普通跳躍和起飛各播自己的動作。[官方飛行操作說明](https://jp.finalfantasyxiv.com/lodestone/topics/detail/8fe819184fa9f441fe018c134584e3bd75a7a4d1) |

## Ability choices and job interface


Level-up choices show original skill icons, effect descriptions, current-to-next rank differences, prerequisites and acquisition/replacement actions. Multiplayer choices never pause the shared world. Casting allows reduced-speed movement as an intentional Reimagined adaptation; current shared authority uses 45% for ordinary hardcasts.

The [official TC Black Mage guide](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/) was actually read and its HUD images visually inspected. PvE page date: 2026/09/29; do not mix PvP entries. The interface groups fire/ice centrally, hearts below-left, Enochian/charge below-right, Polyglot crystals below, Paradox left, and Astral Soul in its separate gauge. Native ULD transforms and texture parts are the layout source. Screen placement may adapt to this game's HUD; original UI transition effects are still unimplemented.

Use TC display labels 黑魔道士、咒術士、元素量譜、雲砧. Show only resources the authority exposes as available. Fixed-state gauge renders verify layout only and cannot prove real character eligibility or human acceptance.

## Skills and enemies

For every implemented ability or enemy attack, record source Action ID, cast/execute/hit timelines, PAP clip, VFX/ATEX dependencies, audio, attachment target, scale, orientation, delays and lifetime. Keep cast loop, release, projectile, impact and persistent areas separate. Source filenames or texture counts alone do not establish correct playback.

When local data does not establish behavior, consult official guides/patch notes, version-identified gameplay footage and independent encounter references. Record the observed point in the video and distinguish direct observation from inference. Conflicting percentages or timings remain unresolved until checked; do not quietly combine old and redesigned dungeon behavior.

Enemy presentation includes idle/locomotion, attack anticipation, attack and hit timing, phase changes, part breaks, adds, persistent hazards and death. Native evidence and reconstructed authority rules remain separate. Debug orange/green warning geometry, static enemies, missing effects and approximate material shaders are outstanding quality gaps, not accepted substitutes.

## Current evidence

火焰 (Action/141) uses its TC cast effects, weapon release and target effects. The original projectile AVFX starts at the held weapon's model effect point 5 and reaches the enemy's ground position over 14 source frames. The wind-up, missile and impact in the normal client were observed during one resolved 180-damage cast. The source includes additional line and polyline primitives, and randomly repeated emissions still require further work. [Official TC Black Mage guide](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/) · [Source assets and weapon points](../evidence/client/fire/source.json) · [GPU check](../evidence/client/fire/play.json) · [Cast sequence](../evidence/client/fire/sequence.png)

The [TC Bard job guide](https://www.ffxiv.com.tw/web/intro/guide/battle/bard/) identifies 光陰神的禮讚凱歌 as the Lv35 job quest ability. The local Action/3561 selects icon 2609 and release timeline 3971. The bard plays the original PAP take `cbbm_mgc_sng_3b` at frame 1. The selected recipient receives a separate AVFX and a 2.997-second SCD at frame 17. The caster SCD uses the native Empty descriptor and contains zero audio sections. The GPU test uses two independent quarry clients, clicks the other player's party row, and checks the caster and recipient effect anchors, sound frame and personal/party status icon on both screens. The particle renderer renders sampled births. The source caster effect also includes a Polyline particle awaiting support in this adapter. [Source timelines and clips](../evidence/client/bard/source.json) · [Bard camera](../evidence/client/bard/paean/bard.png) · [Recipient camera](../evidence/client/bard/paean/peer.png)

The 夜梟之弓 (Item/1907) and 掠奪短弓 (Item/31424) share the original `w0601b0001` mesh and use different IMC material variants. The same native quiver attaches to the back and the bow to the left hand through each character body's `qvr` and `2bw` ATCH records. Actual equipment and a collection projection drive the same wardrobe path. The active bow's `atr_arrow` supplies the nocked and released arrow. [Source materials and 32 menu bindings](../evidence/client/dungeon-bows/source.json) · [Equipment and projection checks](../evidence/client/dungeon-bows/check.json) · [Night Owl](../evidence/client/dungeon-bows/night-owl.png) · [Plundered Shortbow](../evidence/client/dungeon-bows/plundered.png)

- `SpellEffects.gd`, `SpellVisual.gd` and `SpellCard.gdshader` compose project visuals for spells still using the shared ice, fire and thunder presentations. The separate Action/141 renderer follows the native timeline described above. A cast in the current authoritative snapshot drives charge. Completion drives release. Positive cast damage supplies the impact location, including area targets. Cancellation or leaving the run cleans up charge. Instant Thunder skips the charge phase. The original timeline binaries remain reference evidence.
- The full rendered client run records original texture file hashes and per-stage samples under `evidence/client/spell-*.png`. Check these along with event evidence. A captured animation cannot establish unrelated skills or the original effect's native timing.
- `UpgradePanel.gd` and `JobHud.gd` define the current layouts. `run-choice-0.png` shows actual reward options with existing skill icons and rank differences. `spell-ice-impact.png` shows the revised health, mana, cast and ability rows during combat.
- `state/conversion-cache/ui/icons/ability-icons.json`: 58 catalog bindings, original images, nine declared borrowed icons for new passives.
- `state/conversion-cache/ui/gauges/*-layout.json`: original ULD hierarchy, runtime image/part data, native atlas hashes.
- `evidence/client/native-job-gauges.png`: actual Godot rendering of fixed level/resource states.
- `evidence/client/full-run.json`: actual HTTP client completed three reconstructed boss stages, five choices, settlement and a new level-one run. This unusually short engineering scenario is not full dungeon pacing or human quality acceptance.
- `state/conversion-cache/vfx/ability-vfx.json`: source-backed per-ability dependency map. `playbackVerified=false` until real playback comparison establishes otherwise.

The full V3.1 game objective remains active.

《弓兵的戰歌》徘徊之魂參考影片 20261204_150849.mp4。依玩家對開戰瞬間的觀察，紅線由怪物流向被鎖定的玩家一次；同一場交戰內的普攻與重複狀態更新不應重播。近身前衝可作為普攻外觀參考。約第 7–9 秒另可見橙色地面預警，技能名稱及施放者仍待核對。Quick Nock 為玩家技能。開戰紅線的原生素材綁定與實機重播驗證待完成。

## 劍術與召喚的共用播放驗收

劍術士 9「先鋒劍」沿用同一套動作及特效播放器。試演用台服風化短劍與楓木方盾，依執行時間軸 310 播兩段劍技 PAP，施放原聲來自施放者，命中原聲與劍光跟隨受擊事件。零傷害驗證沒有出現命中劍光。巴術士 25798「卡邦庫爾召喚」使用台服風化魔導書、時間軸 187／188／189 及 PetMirage 4 所指的 ModelChara 411。獨立場景驗到取消會清掉蓄力，卡邦庫爾本體可播放待機與移動；原 IMC 的附加 VFX 1 仍待核實。這兩案的施放與命中輸入來自測試腳本，角色職業與召喚物的權威歸屬仍待實作。[劍技畫面](../evidence/client/class-playback/fast-blade-contact.png) · [巴術士及卡邦庫爾](../evidence/client/class-playback/carbuncle-with-arcanist.png) · [原檔與時間軸](../evidence/client/class-playback/source.json) · [實測數值與音效](../evidence/client/class-playback/playback.json)
