# 台服 7.3 本地綁定與驗收

本機安裝的 `game/ffxivgame.ver` 與提取時保存的 `素材提取/summary.json` 都記錄 `2026.11.05.0000.0000`。完整資料包引用的台服社群快照為 `8adc04cbe4eb469017025a80d9a439451805523d`。國際服文件及玩家錄影僅供比對行為。四個分卷與內層清單已核對。[來源檢查](../evidence/asset-audit/source-verification.json)

### 從技能到素材

以咒術士「火焰」為例，`Action/141` 的詠唱時間線透過 `ActionCastTimeline/34` 取得 `ActionTimeline/106`；出招和命中各自引用 `ActionTimeline/473`、`ActionTimeline/1903`。對應的原始 TMB 如下：

| 階段 | 台服原始路徑 |
| --- | --- |
| 詠唱 | `chara/action/battle/magic_thm_start.tmb` |
| 出招 | `chara/action/magic/thm_black/fire.tmb` |
| 命中呈現 | `chara/action/magic/thm_black/fire_hit.tmb` |

TMB 內事件決定需要解析哪些 PAP、AVFX 與 SCD。「命中呈現」不能單獨證明伺服器傷害取樣時間或受擊者的硬直動畫。火焰的原始軌道、武器附著點、音量與已知的粒子差異見[素材來源](../evidence/client/fire/source.json)。

### 交付檔

- [本地成員清單](../state/asset-audit/asset_inventory.jsonl)
- [原始路徑匹配](../state/asset-audit/asset_path_matches.csv)
- [盤點統計](../state/asset-audit/asset_inventory_summary.json)
- [實作綁定與缺口](../evidence/asset-audit/project_mapping.json)
