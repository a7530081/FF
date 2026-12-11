# combat-timing：R10 參考資料夾對「戰鬥呈現時序與職業量表」的可用內容（2026-12-12）

範圍：只讀。沒有啟動遊戲或伺服器，沒有執行、匯入或複製參考資料夾內的任何程式。參考資料夾＝`D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10`（下稱 R10）。
輔助腳本都在 `work/e26/ref/tools/combat-timing_*.py`，以 `work/original-client-study/venv/Scripts/python.exe -I -B` 執行。

狀態標記：
- **CONFIRMED-local**：本機 exe 副本（`work/original-client-study/ffxiv_dx11.exe`）、本機 TMB 副本或專案既有資料與 R10 一致。
- **INFERRED**：R10 有說、本機沒有重驗，或語意仍靠推論。
- **CONTRADICTED**：與本機證據不符。
- **本機新發現**：R10 只給了線索（分支位址），內容是這次直接靜態讀本機 exe 得到的，不是 R10 的主張。

版本：R10 的 `modules/combat_native`、`modules/jobs`、`legacy/r4/action_native` 都標 build `2026.11.05.0000.0000`、EXE SHA256 `d0a0673b…ead10`。本機 exe 副本的 SHA256 相同（`combat-timing_exe_check.py` 輸出第一行），與 `data/original-client/opcodes-tc-7.3.json:4-6` 相同。所以這三個模組的位址可以直接拿本機 exe 對。`legacy/r5/combat` 是數值公式（裝備同步、屬性），與本題的時序無關，沒有採用。

---

## 結論

1. **逐技能命中時間有本機來源了。** 每個玩家技能的 `AnimationEnd` 時間軸 TMB 裡都有一個 `C011`（VFXEditor 稱 Fly Text）事件，時間單位是 30 fps 的幀。火焰 26 幀（0.87 s）、暴雪 21（0.70）、雷電 27（0.90）、大火焰 34（1.13）、巨岩 30（1.00）、先鋒劍 14（0.47）。R10 的 1,652 個 TMB 與本機 `state/conversion-cache` 的副本逐檔雜湊相同，C011／C067／C006 的時間也全部相同。這可以取代現在統一的 `OF_HIT_DELAY_S=0.6`。「C011 就是用戶端顯示飄字的那一刻」仍是推論，要實機確認。
2. **EffectResult 的封包格式這次從本機 exe 讀出來了**（R10 沒有格式，只有分支位址）。`EffectResultBasic` 280 是 24 位元組，`EffectResult` 994 是 96 位元組；兩者都直接寫角色 HP（與 UpdateHpMpTp 寫的是同一個欄位），並把 32 格待確認佇列中「GlobalSequence＋目標索引」相符的那一筆標成已確認。封包的來源 actor 必須是被打的那個角色。用戶端是否等這個確認才顯示飄字，還沒讀到，要實機測。
3. **量表封包格式：21 組裡 18 組與專案完全一致，3 組專案的資料有錯**（RDM、DNC、MCH），本機 exe 位元組證實 R10 對。三個職業目前都送零量表，暫時沒有畫面影響。
4. **用戶端的資源檢查有一項會擋住現有功能**：吟遊詩人「完美音調」（cost type 32）要求量表 `SongFlags` 低兩位等於 3 才讀詩心層數。專案目前 `SongFlags` 固定送 0，所以完美音調在用戶端一定被拒。
5. R10 **沒有**：命中延遲的伺服器值、各技能的動畫鎖值、施法中斷的封包、狀態封包格式、各職業量表「怎麼增減」的規則（R10 README 明說增減屬於伺服器交易，它沒做）。元素球也沒有新證據，只佐證 PvE 的黑魔量表沒有登記任何狀態。

---

## 1. 專案目前的狀態（先讀的部分）

| 項目 | 現況 | 位置 |
|---|---|---|
| HP 與 Effect 同毫秒 | E24 已改：命中造成的 HP 延到「Effect 送出＋`HIT_DELAY_S`」；擊倒也延後 | `bridge_front.py:112`（HIT_DELAY_S 0.6）、`:3206` r_hp、`:3231` _hp_release、`:3770` _note_hit、`:3830` r_death；`Program.cs:325` HitDelaySeconds |
| 延遲值 | 0.6 s 統一值，標 implementation_choice；註解寫「逐技能命中幀在 .tmb，尚未解析」 | `bridge_front.py:105-108`；`docs/original-client-play.md:2996` |
| EffectResult | 沒試；「只靠 Effect 會不會降 HP 條」也沒測 | `docs/original-client-play.md:2994`、`:3014` |
| 動畫鎖 | Effect 一律 0.6 | `e3_exp.py:119` p_effect；`bridge_front.py:1814/1833/1967` |
| 量表 | 987、16 位元組，表驅動；THM/BLM、PLD、WAR、WHM、SCH、SMN、BRD 有編碼，其餘零量表 | `gauge_wire.py` ENCODINGS；`data/original-client/gauge-wire.json` |
| 元素球 | 已實機：只送量表不會出現球，送狀態 173–178 才有；預設開 | `Program.cs:2633-2635` |

---

## 2. 命中時間：TMB 的 C011

### R10 的內容

- `modules/jobs/data/actions.jsonl.gz`：每列 Action 的 `AnimationEnd`、`ActionTimelineHit`。
- `modules/jobs/data/timelines.jsonl.gz`：ActionTimeline 列 → TMB 路徑。
- `modules/jobs/data/tmb_events.jsonl.gz`：99,518 個事件，含 `opcode`、`raw_time`（標 `original_raw_not_server_seconds`）。
- `modules/jobs/provenance/vfxeditor/C011.cs:10`：`DISPLAY_NAME = "Fly Text"`；`C006` 是 Fly Text Settings，`C067` 是 Flinch。

火焰（Action 141）的兩個 TMB（`combat-timing_tmb.py` 輸出）：

| TMB | 幀 | 事件 |
|---|---|---|
| `magic/thm_black/fire.tmb`（AnimationEnd 473） | 0 | 動畫 `cbbm_mgc_thm_3`，長 45 幀 |
| | 14 | 施法者手上的 VFX 與音效 |
| | 26 | 目標上的命中 VFX `mgc_fire1t0t`、**C011 Fly Text**、目標音效 |
| `magic/thm_black/fire_hit.tmb`（ActionTimelineHit 1903） | 0 | 命中 VFX、C006 Fly Text Settings |

### 交叉核對

| 核對 | 結果 | 狀態 |
|---|---|---|
| R10 的 TMB 雜湊對本機 `state/conversion-cache/**/*.tmb` | 1,652 個路徑雜湊相同 | CONFIRMED-local |
| 這 1,652 個檔的 C011／C067／C006（opcode, 時間）清單，本機自行解析對 R10 | 1,652 相同、0 不同（`combat-timing_tmb_local.py`） | CONFIRMED-local |
| 幀率 30 | 專案自己的 `tools/engine_route/evidence/vfx/tmb-pap-clock-check.json`：fire、thunder、magic_thm_start 的 TMB 幀數對 PAP 秒數都是 30 | CONFIRMED-local |
| 涵蓋率 | 1,167 個 PvE 玩家技能中 1,142 個有 AnimationEnd TMB，1,142 個全部有 C011；25 個沒有 AnimationEnd（如自動攻擊 7、寶石耀 25883） | R10 資料 |
| C011 = 用戶端顯示飄字的時刻 | 名稱來自 VFXEditor；與同幀的目標命中 VFX、目標音效一致。沒有實機量過 | **INFERRED** |
| C011 = 原版伺服器送 EffectResult 的延遲 | 沒有任何證據 | 未知 |

### 引擎職業 Lv50 以下的值（對敵技能；完整輸出用 `combat-timing_flytext_table.py` 重跑）

| 職業 | 技能（Action）→ C011 幀／秒 |
|---|---|
| THM/BLM | 暴雪 142：21／0.70；火焰 141：26／0.87；雷電 144：27／0.90；昏亂 7560：14／0.47；催眠 25880：30／1.00；中暴雪 25793：29／0.97；崩潰 156：16／0.53；中火焰 147：24／0.80；中雷電 7447：27／0.90；大火焰 152：34／1.13；大暴雪 154：23／0.77；冰寒 159：15／0.50；大雷電 153：27／0.90；火光 162：30／1.00 |
| CNJ/WHM | 巨岩 119：30／1.00；勁風 121：30／1.00；中巨岩 127：30／1.00；中勁風 132：30／1.00；沉靜 16560：19／0.63 |
| GLA/PLD | 先鋒劍 9：14／0.47；暴亂劍 15：18／0.60；盾牌猛擊 16：9／0.30；下踢 7540：15／0.50；投盾 24：22／0.73；挑釁 7533：15／0.50；插言 7538：10／0.33；戰女神之怒 21：43／1.43；深奧之靈 29：23／0.77 |
| MRD/WAR | 重劈 31：12／0.40；凶殘裂 37：14／0.47；飛斧 46：17／0.57；暴風斬 42：41／1.37；暴風碎 45：45／1.50；原初之魂 49：24／0.80 |
| PGL/MNK | 連擊 53：29／0.97；正拳 54：20／0.67；崩拳 56：19／0.63；鐵山靠 25761：9／0.30；雙掌打 61：21／0.70；破碎拳 66：44／1.47；雙龍腳 74：34／1.13 |
| LNC/DRG | 精準刺 75：19／0.63；貫通刺 78：26／0.87；貫穿尖 90：21／0.70；開膛槍 87：45／1.50；直刺 84：29／0.97；櫻花怒放 88：45／1.50；跳躍 92：10／0.33 |
| ARC/BRD | 強力射擊 97：40／1.33；直線射擊 98：39／1.30；毒咬箭 100：35／1.17；失血箭 110：44／1.47；連珠箭 106：45／1.50；風蝕箭 113：34／1.13；死亡箭雨 117：45／1.50 |
| ROG/NIN | 雙刃旋 2240：8／0.27；絕風 2242：8／0.27；飛刀 2247：15／0.50；攻其不備 2258：20／0.67；旋風刃 2255：12／0.40 |
| ACN/SMN/SCH | 毀滅 163／17869：28／0.93；潰爛爆發 181：24／0.80；吸取能量 16508：27／0.90；中毀滅 172：24／0.80；毒化 17864：30／1.00 |

PGL、LNC、ROG、ACN 系的 TMB 本機快取沒有副本，這幾列只有 R10 的值（INFERRED）。GLA、MRD、ARC、CNJ、THM 系本機有同雜湊的檔。

注意：戰女神之怒、暴風斬、開膛槍這類長動畫的 C011 在 1.4–1.5 s，比現在的 0.6 s 晚很多；雙刃旋 0.27 s 則比 0.6 s 早。統一值兩頭都不準。

### 專案可以改的

| 位置 | 改動 |
|---|---|
| 新資料檔（建議 `data/original-client/action-hit-frames.json`） | 用專案自己的工具從本機 TMB 產生「Action → C011 幀」。不要直接用 R10 的檔；R10 只當對照。本機快取沒有的 TMB 要先用既有的單檔讀取工具補，不做全量掃描 |
| `bridge_front.py:112` 與 `_note_hit`（`:3770-3779`） | 延遲改成依 `m['action']` 查表：`幀/30`；查不到才退回 `OF_HIT_DELAY_S`。`_hp_release`（`:3245`）與 `r_death`（`:3835`）用到 `HIT_DELAY_S` 的地方要改成該次命中記下的延遲 |
| `Program.cs:325`、`:2554` | 屍體留場的 `3 + HitDelaySeconds` 改用同一張表的最大值或該致命技能的值 |
| 自動攻擊（Action 7/8） | 沒有 AnimationEnd，C011 不適用。要另查武器時間軸（WeaponTimeline）或實機量 |
| 怪物技能 | 現在怪物 Effect 固定 action 7；改用真實技能 id 後同一張表可用 |

### 還要實機量的

1. 只送 Effect、不送任何 HP：飄字是否在 C011 那一幀出現（錄影逐格，火焰應在 Effect 後約 0.87 s）。
2. 在那之前或之後送 HP，HP 條何時動。
3. 用 C011 當延遲後，擁有者看到的「打到才扣血」是否成立（P1–P3）。

---

## 3. EffectResult／EffectResultBasic（本機新發現）

R10 只提供：
- `modules/combat_native/source/ActionEffectHandler.cs:10-24`：32 格 `EffectEntry`（0x78），`SourceConfirmed`@0x20、`TargetConfirmed`@0x30，註解說收到該技能／目標的 EffectResult 時設定。來源是 `ffxiv-tc-port/FFXIVClientStructs` commit `0752f3ea`。
- `legacy/r4/action_native/data/native_dispatch_branch_index.jsonl.gz`：opcode 994 → 分支 `0x1417c25d4`，呼叫 `0x1408087e0` 與 `0x140a726d0`；opcode 280 → 分支 `0x1417c2600`，呼叫 `0x140808860` 與 `0x140a72ac0`。
- `unresolved_forwarding_slots.jsonl.gz` 把這 10 個 opcode 列為「長度未解」。

這次直接反組譯本機 exe（`combat-timing_disasm.py`，只讀）：

**長度（轉送函式依 opcode 選長度）**

| 家族 | opcode → body 位元組 |
|---|---|
| EffectResult（`0x1408087e0`） | 994 → 0x60；364 → 0x2c8；434 → 0x168；506 → 0x588（＝1／8／4／16 筆，每筆 0x58，外加 8） |
| EffectResultBasic（`0x140808860`） | 280 → 0x18；246 → 0x48；934 → 0x88；710 → 0x108；486 → 0x208；702 → 0x408（＝1／4／8／16／32／64 筆，每筆 0x10，外加 8） |

**EffectResultBasic 280（handler `0x140a72ac0`）**

| 位移 | 型別 | 用途（指令） |
|---|---|---|
| +0x00 | u8 | 筆數（`cmp byte [rbx], sil`） |
| 每筆 16 位元組，第 i 筆基底＝+i×0x10 | | |
| 基底+0x04 | u32 | GlobalSequence（傳給 `0x1408b8150` 查佇列） |
| 基底+0x08 | u32 | 這個 handler 沒讀（社群格式是 actor id） |
| 基底+0x0c | u32 | 目前 HP → `[角色+0x1ac]` |
| 基底+0x10 | u8 | 目標索引（對 EffectEntry+8） |

**EffectResult 994（handler `0x140a726d0`）**

| 位移 | 型別 | 用途 |
|---|---|---|
| +0x00 | u8 | 筆數 |
| 每筆 0x58，第 i 筆基底＝+i×0x58 | | |
| 基底+0x04 | u32 | GlobalSequence |
| 基底+0x0c | u32 | 目前 HP → `[角色+0x1ac]` |
| 基底+0x10 | u32 | 最大 HP → `[角色+0x1b0]` |
| 基底+0x14 | u16 | MP（依 ClassJob 列 +0x5a 分到 MP／GP／CP：`+0x1b4`／`+0x1bc`／`+0x1c0`） |
| 基底+0x16 | u8 | 目標索引 |
| 基底+0x17 | u8 | ClassJob |
| 基底+0x18 | u8 | → `[角色+0x1ce]`（社群稱護盾百分比，未驗） |
| 基底+0x19 | u8 | 狀態筆數 |
| 基底+0x1c + j×0x10 | | 狀態 j：+0 u8 欄位索引、+2 u16 狀態 id、+4 u16 參數、+8 f32 剩餘秒數、+0xc u32 來源 actor；呼叫 `0x1408616e0` 寫入狀態管理器 |

**兩者共同的行為**

- 目標角色＝IPC 標頭的來源 actor（`0x140998b40` 用它查角色）。所以要用被打的角色當 `src` 送。
- HP 直接寫入 `[角色+0x1ac]`。UpdateHpMpTp（`0x140a718a0`）寫的也是 `+0x1ac`、`+0x1b4`、`+0x1bc`。所以 EffectResultBasic 是「帶技能序號的 HP 更新」。
- `0x1408b8150`：在 32 格、每格 0x78 的佇列找 `[格]==GlobalSequence` 且 `[格+8]==目標索引`。與 R10 的 EffectEntry 結構一致（**CONFIRMED-local**）。
- `0x1408b84e0`：`[格+0x18]==actor` 時 `[格+0x20]=1`；`[格+0x28]==actor` 時 `[格+0x30]=1`。與 R10 的 SourceConfirmed／TargetConfirmed 一致（**CONFIRMED-local**）。
- 兩個 handler 之後還更新隊伍成員資料（`+0x40c` HP）。

**沒讀到的**：誰讀 `TargetConfirmed`，也就是用戶端是否等確認才顯示飄字或才播命中反應。`0x1408b82d0` 是下一個要讀的函式（確認時在特定條件下被呼叫）。

### 專案可以改的

| 位置 | 改動 |
|---|---|
| `e3_exp.py`（`:22-27` 的表與 `p_update_hp` 旁） | 加 `p_effect_result_basic(seq, hp, target_index=0)`：24 位元組，`+0`=1、`+4`=global_seq、`+8`=目標 actor id、`+0xc`=hp、`+0x10`=0。opcode 280，不混淆（`opcodes-tc-7.3.json` 的 280 條目 `obfuscated: false`） |
| `bridge_front.py` `_hp_release`（`:3231`）→ `_apply_hp` | 命中造成的 HP（`reason=effect`）在到期時改送 EffectResultBasic，`src`＝目標，seq＝該 Effect 的 `global_seq`；其餘原因（回復、重置、DoT）維持 UpdateHpMpTp。需要 `_note_hit` 記下每筆命中的 global_seq |
| 之後 | 技能附加的狀態（雷電 DoT、昏亂）改由 EffectResult 994 的狀態欄帶出，取代同一刻另送的 StatusEffectList |

先做實機測試再改預設：送 280 是否被接受、HP 條是否更新、飄字時機有沒有變。測試前維持現在的 UpdateHpMpTp。

---

## 4. ActionEffect 與動畫鎖

| R10 的主張 | 來源 | 本機核對 | 狀態 |
|---|---|---|---|
| 五種 Effect：872／335／175／619／186，body 120／632／1208／1784／2360，效果起點 0x2a，目標 id 起點 0x70／0x230／0x430／0x630／0x830 | `modules/combat_native/action_effects.py:12-18`；`legacy/r4/action_native/README.zh-TW.md` 表 | `opcodes-tc-7.3.json` 的 recorded_payload_size 120／632／1208／1784／2360；`e3_exp.py:131` aoe_size | CONFIRMED-local，專案不用改 |
| 標頭 0x28：目標 u64、action u32、global seq u32、鎖 f32、+0x14 u32、來源 seq u16、旋轉 u16、SpellId u16、variation u8、ActionType u8、flags u8、目標數 u8 | `source/ActionEffectHandler.cs:52-67` | `e3_exp.py:111-116` `_effect_head` 欄位順序相同 | CONFIRMED-local |
| 動畫鎖寫入規則：flags bit1 設定就強制寫；否則來源 seq 為 0 不寫；ActionType 1 且是六個結印 id（2259、2261、2263、18805–18807）不寫；其餘寫標頭的鎖值 | `action_effects.py:118-128`、README「冷卻、施法與動畫鎖」 | 本機 exe `0x1408b996a–0x1408b99b8`：`cmp [rsi+0x1f],1`、`lea eax,[rcx-0x8d3]`／`bt 0x15`、`lea eax,[rcx-0x4975]`／`cmp 2`、`test [rsi+0x20],2`、寫 `[rsi+0x10]` | CONFIRMED-local |
| flags bit0 = 顯示在戰鬥紀錄 | `ActionEffectHandler.cs:65` 註解 | 沒核對 | INFERRED |
| 多目標座標：u16 × 3.0518… × 0.01 − 1000 | `action_effects.py:22-30` | 專案 `f2u16` 是反向量化，沒逐位元比 | INFERRED（低價值） |

對專案的意義：
- 以 seq 0 送給玩家的 Effect（自動攻擊、`_seq0_effect`）不會寫動畫鎖，除非 flags 設 bit1。這解釋了 seq 0 的自動攻擊不卡住下一個動作；要讓它有鎖就設 flags 2。
- 動畫鎖的**數值**（專案一律 0.6）R10 沒有來源。社群說法是有詠唱的法術完成後鎖 0.1 s、瞬發 0.6 s，R10 與本機都沒有佐證，維持未知。

---

## 5. 詠唱時間與速度

| R10 的主張 | 來源 | 專案對照 | 狀態 |
|---|---|---|---|
| 黑魔相反屬性減半：量表 byte10（ElementStance）＝−3 時火系、＝+3 時冰系，詠唱 ÷2 | `combat_rules.py:444-445` | `Casting.cs:84` 同一規則 | CONFIRMED-local（與規則一致）；稽核裡「AF3 下冰系半詠唱無法確認」可以結案為靜態已確認 |
| 火苗 165 → 大火焰 152 免詠唱；即刻詠唱 167 | `data/CAST_PROC_REASONS.json` | `Program.cs:2636-2640`（exe 0x8952ee 已量） | CONFIRMED-local |
| 黑魔 MP：火系在靈極冰下 0、星極火且無靈極心 ×2；冰系在任一元素下 0 | `combat_rules.py:155-160` | `docs/original-client-play.md:652`、`Casting.cs:176-179` | CONFIRMED-local |
| 速度：`rate = 1000 + trunc((BaseSpeed − speed)×130 / LevelModifier)`；時間 `= trunc(rate × 基礎毫秒 / 1000)`，再乘 recast_percent／100；復唱下限 1500 ms，詠唱無下限 | `combat_rules.py:205-228`、`:440-442` | `PlayerStatPipeline.cs:212` 的係數相同；`Casting.cs:102` 另外截到 10 ms | INFERRED（R10 自稱 61,193＋60,279 筆原指令差分 0 差異；本機沒重跑）。差別最多 9 ms：2000 ms × 0.982 用戶端算 1964 ms，專案算 1.96 s。E24 實機的 CLIENTCAST「預期 1.964」與 R10 公式相符 |

可以改：`Casting.cs:99-102` 的截斷改成毫秒截斷（`floor(秒×係數×1000)/1000`）。影響小於容差，優先度低。

---

## 6. 量表（ActorGauge 987）

### 格式比對（`combat-timing_gauge_cmp.py`）

R10 `modules/combat_native/data/gauge_contracts.json`（30 個 ClassJob、21 組）對 `data/original-client/gauge-wire.json`：

| 結果 | 職業組 |
|---|---|
| 複製的 payload 位元組相同 | GLA/PLD、PGL/MNK、MRD/WAR、LNC/DRG、ARC/BRD、CNJ/WHM、THM/BLM、ACN/SMN、SCH、ROG/NIN、DRK、AST、SAM、GNB、RPR、SGE、VPR、PCT（18 組） |
| **不同** | RDM、DNC、MCH（3 組） |

3 組不同的地方，用本機 exe 的指令位元組核對（`combat-timing_exe_check.py`，R10 列的每條指令位元組都與本機相同）：

| 職業 | R10 | 專案 gauge-wire.json | 本機 exe | 狀態 |
|---|---|---|---|---|
| RDM 35 | 更新複製 payload 2、3、4（`movzx eax, byte [rdx+4]` → `[rcx+0xa]`） | `payload_bytes_copied` [2,3]；ManaStacks `copied=False` | `0x1408b13e0`：5 條指令相同 | 專案錯，**CONFIRMED-local** |
| DNC 38 | 複製 payload 2–8（`byte [rdx+8]` → `[rcx+0xe]`） | [2–7]；StepIndex `copied=False` | `0x1408b1e70`：7 條相同 | 專案錯，**CONFIRMED-local** |
| MCH 31 | 初始化複製 2–9；同職業更新時先存下記憶體 8–9 再寫回，所以 payload 2–3（OverheatTimeRemaining）只有初始化那次生效 | [2–9]，沒有區分 | `0x1408aff50`：`movzx r8d, word [rcx+8]` … `mov word [rcx+8], r8w` | 專案缺這條規則，**CONFIRMED-local** |

其他 R10 有、專案沒記的細節（都已對本機指令）：

| 職業 | 細節 | 影響 |
|---|---|---|
| ROG/NIN | 初始化多清一個本地位元組 `[gauge+0xc]`；平常只更新 4 位元組 | 無（專案送零量表） |
| THM/BLM | 初始化快取 Action 7419 的列指標 | 無 |
| AST、RPR | 初始化快取 Action 41507／24403 的 Range 平方 | 無 |
| RDM | 初始化快取 8 個 Action 列 | 無 |
| 欄寬 | SMN SummonTimer、AST Cards 在 R10 是 u16／short；專案 `fields` 記 size 1 | 做這兩職時要用 2 位元組 |

量表登記的狀態清單（`GaugeCallbackWatchlists.json` 對專案 `registered_statuses`，`combat-timing_watch_cmp.py`）：除 SAM（R10 多 3852、3856、4216–4218）、RDM（R10 多 PvP 的 1393、3233、3244、3246）外全部相同。黑魔：PvE 清單是空的，PvP 才登記 3212–3215、3381、3382、3222。這與專案稽核的結論相同。

### 用戶端的資源檢查（`combat_rules.py:236-313`，primary gate `0x14089ba60`）

| cost type | 職業 | 用戶端讀的量表位元組（payload） | 專案現況 |
|---|---|---|---|
| 22 | MRD/WAR | byte 8（p2）≥ 消耗 | 一致 |
| 41 | GLA/PLD | byte 8（p2） | 一致 |
| 57／56 | CNJ/WHM | byte 12（p6 Lily）／byte 13（p7 BloodLily） | 一致 |
| 23 | THM/BLM | byte 12（p6 通曉） | 一致 |
| 98 | THM/BLM | `(byte13 & 0x1c) ≥ 0x18`（星極魂 6） | 一致（`gauge_wire.py` soul<<2） |
| 28 | PGL/MNK | byte 8（p2 鬥氣） | 專案送 0 → 鐵山靠被拒（稽核已列） |
| 30 | SCH | byte 8（p2） | 一致 |
| 30 | ACN/SMN | `byte15 & 3`（p9） | 一致；也回答了「ACN 用哪個版面」：ClassJob 26 走 SMN 這條 |
| **32** | ARC/BRD | **`(byte15 & 3) == 3` 時才取 byte 12（詩心），否則當 0** | **p9 固定 0 → 完美音調 7404 一定被拒** |
| 81 | BRD | `byte15 & 0x70`（尾聲） | 50 級以上 |
| 71 | SMN | `byte15 & (1 << (n+4))`，n＝1–3（寶石） | 沒做 |
| 102 | ARC/BRD | 有狀態 3861 或 128 | 一致（鷹眼） |
| 10 | 任何 | 有狀態（值＝狀態 id） | 一致（雲砧 3870 已實機） |

狀態：這張表是 R10 的 Python 模型，R10 自稱 121,573 筆原指令差分 0 差異，本機沒有重跑；其中 22、41、57、56、23、98、30、102、10 與專案先前獨立的靜態結果（`work/lane-gauge-audit/audit.md` §0）相同。整體標 **INFERRED，與本機既有結果一致的列可當 CONFIRMED-local**。type 32 的 `SongFlags==3` 條件是新的，已在本機 exe 讀過：`0x14089bf2d` 檢查職業 0x17 或 5，`0x14089bf40` `movzx eax, byte [rcx+0xf]`／`and al,3`／`cmp al,3`，成立才 `movzx ebx, byte [rcx+0xc]`，否則當 0（**CONFIRMED-local**）。

### 專案可以改的

| 位置 | 改動 |
|---|---|
| `work/lane-gauges/gauge_wire.json` → 重建 `data/original-client/gauge-wire.json` | RDM `payload_bytes_copied` 加 4；DNC 加 8；MCH 加「同職業更新保留 gauge 8–9」的欄位；SMN SummonTimer、AST Cards 寬度改 2 |
| `gauge_wire.py` `COPY_OVERRIDES`（`:36`） | 上游資料未改前，可比照 MRD/WAR 的寫法加 RDM、DNC 的覆寫 |
| `gauge_wire.py` ENCODINGS `(5, 23)`（BRD） | 加 `SongFlags`（payload 9）：小步舞曲＝3；另兩首的值要查（R10 `source/JobGaugeEnums.cs` 有 SongFlags 列舉，屬社群命名）。加 `SongTimer`（payload 2）。規則端要先把目前的歌放進 gauge 訊息 |
| 做 MCH 時 | 過熱計時只能靠初始化那一次送，或靠用戶端自己倒數；平常的 987 改不了它 |

### R10 沒有的

各職業量表**怎麼增減**。`modules/combat_native/README.zh-TW.md` 寫明：資源扣除與取得屬於伺服器的效果交易，模組沒有做。`modules/jobs/data/reference_rotation_gauge_uses.jsonl.gz` 是別人循環程式裡「讀量表」的地方，不是增減規則。這部分仍以專案的 `work/lane-gauge-audit/data/gauge-rules.json`（本機技能說明文字）為準。

---

## 7. 施法中斷、狀態封包、元素球

| 題目 | R10 有什麼 | 結論 |
|---|---|---|
| 施法中斷 | 只有 `modules/rotation/action_scheduler.py:267` 的排程器事件 `action.interrupt`（它自己的模擬器，不是封包）。ActorControl 三種格式（921／791／522，body 24／32／32）與專案相同 | 沒有可用的新內容。專案現行 ACS 700 不變 |
| 狀態封包 | 只有長度：851／760／383／661 → 384，385 → 360（`legacy/r4/action_native/data/native_fixed_forwarding_registry.jsonl.gz`）；與 `opcodes-tc-7.3.json` 相同。沒有欄位格式 | CONFIRMED-local（僅長度）。狀態隨命中送達的格式見第 3 節 EffectResult 994 |
| 元素球 | 黑魔量表 PvE 不登記任何狀態（見第 6 節）。沒有任何「量表產生 VFX」的路徑 | 佐證專案 E24 的實機結果（量表不畫球，狀態 173–178 才畫）。沒有新證據說明原版 PvE 用什麼畫球 |
| UpdateHpMpTp | 長度 8（R10 registry）；本機 handler 寫 `+0x1ac`／`+0x1b4`／`+0x1bc` | CONFIRMED-local |

---

## 8. 不採用或要小心的

- R10 的 `README`、`HANDOFF`、`AGENTS.md` 裡的接入步驟與「下一步」沒有照做，也不該照做。
- R10 的「原生驗證」是在隔離的指令模擬器裡跑 exe 片段，不是遊戲實機。它自己也這樣聲明。本報告只把本機 exe 位元組、本機 TMB、專案既有實機紀錄能對上的部分標為 CONFIRMED-local。
- 量表欄位名稱（OathGauge、SongFlags…）來自社群的 FFXIVClientStructs，R10 也標成「候選名稱」。位元組搬移是 exe 證實的，名稱與語意不是。
- `legacy/r5/combat` 的作者公式、`modules/rotation` 的循環候選與本題無關，沒有評估。

## 9. 腳本

| 腳本 | 用途 |
|---|---|
| `combat-timing_peek.py` | 只讀檢視 R10 的 json／jsonl.gz |
| `combat-timing_gauge_cmp.py` | R10 量表契約對專案 gauge-wire.json |
| `combat-timing_exe_check.py` | R10 列的量表函式指令位元組對本機 exe |
| `combat-timing_watch_cmp.py` | 量表登記的狀態／特性／技能清單比對 |
| `combat-timing_tmb.py` | 指定技能的 TMB 事件時間 |
| `combat-timing_tmb_local.py` | 本機 TMB 副本對 R10（雜湊與 C011／C067／C006） |
| `combat-timing_flytext_table.py` | 各職業技能的 C011 幀表 |
| `combat-timing_fwd.py`、`combat-timing_branch.py` | R10 的轉送長度與分支指令 |
| `combat-timing_disasm.py` | 本機 exe 靜態反組譯（capstone，只讀） |
| `combat-timing_opc.py`、`combat-timing_cost.py` | 專案 opcode 表與 R10 資源分類的檢視 |
