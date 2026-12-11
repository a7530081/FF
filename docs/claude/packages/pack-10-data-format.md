# 第 10 包資料格式：怪物技能表與首領時間軸

這是提案格式，目的是讓整理資料的一方與接進引擎的一方有同一份約定。
引擎實際的讀取方式和這裡不合時，以引擎為準，改這份說明與檢查工具，不要讓資料遷就格式。

檢查工具：`python tools/claude/validate_mob_data.py <技能表> <時間軸檔…>`
範例：tools/claude/examples/pack10。範例裡的間隔與範圍是佔位值，不是量測值。

## 技能表 mob-skills.json

```json
{
  "version": 1,
  "damage_tiers": {"light": 10, "medium": 25, "heavy": 45, "lethal": 100},
  "skills": [
    {"id": 351, "name": "…", "cast_seconds": 3.0, "shape": "circle", "range": 6.0,
     "omen": 2, "damage_tier": "medium",
     "basis": {"cast_seconds": "MEASURED-static", "range": "MEASURED-static", "damage_tier": "INFERRED"}}
  ]
}
```

| 欄位 | 說明 |
| --- | --- |
| id | 技能編號，正整數，不可重複 |
| name | 繁中資料表的原文名稱 |
| cast_seconds | 詠唱秒數，0 表示瞬發 |
| shape | single、circle、cone、line、donut、cross 之一 |
| range | 範圍。circle、cone、line、donut、cross 必填 |
| angle | 扇形角度，cone 必填 |
| width | 寬度，line 與 cross 必填 |
| inner_range | 環形的內圈半徑，donut 必填，要小於 range |
| omen | 預兆編號，取自技能資料表，可以是 null |
| damage_tier | damage_tiers 裡的一個名稱。級距是實作選擇，basis 不可以標 MEASURED |
| basis | 每個數值的依據：MEASURED、MEASURED-static、INFERRED、OPEN |

還不知道的形狀欄位寫 null，並把 basis 裡對應的項目標成 OPEN。沒有標 OPEN 的 null 會被檢查工具擋下。
damage_tiers 的數字是最大生命的百分比。

## 時間軸檔，一個首領一場戰鬥一檔

```json
{
  "version": 1,
  "content_id": 4,
  "territory": 1036,
  "boss": {"name": "…", "bnpc_name_id": null},
  "auto_attack": {"skill": 7, "interval": 2.5},
  "phases": [{"name": "first"}],
  "expect": {"retreat_hp_below": 50},
  "entries": [
    {"when": {"every": 20, "start": 8}, "skill": 351, "target": "self", "basis": "INFERRED"},
    {"when": {"hp_below": 50}, "retreat": true, "basis": "INFERRED"}
  ]
}
```

每一筆 entries 有一個觸發條件 when、一個動作、一個依據 basis。

| when | 意思 |
| --- | --- |
| `{"t": 12.5}` | 開戰後第幾秒，一次 |
| `{"every": 20, "start": 8}` | 從第 start 秒起每隔 every 秒一次 |
| `{"hp_below": 50}` | 血量低於這個百分比時，一次 |
| `{"on": "pull"}` | 事件：pull、phase_start、add_dead、reengage |

| 動作 | 意思 |
| --- | --- |
| `"skill": 編號` 加 `"target"` | 施放技能。target 是 self、tank、random、all、healer、farthest、nearest、position 之一 |
| `"retreat": true` | 撤退，戰鬥結束但不算擊殺 |
| `"summon": {"name": "…", "count": 4}` | 叫出小怪 |
| `"phase": "名稱"` | 切到 phases 裡的階段 |

`"phase_only": "名稱"` 可以加在任何一筆上，表示只在那個階段生效。
`expect.retreat_hp_below` 是給檢查工具用的：時間軸裡必須剛好有一筆在這個血量撤退。

## 檢查工具會擋下的事

- 技能編號重複、缺名稱、形狀需要的欄位沒填。
- 時間軸引用了技能表裡沒有的技能。
- 一筆有兩種觸發條件或兩種動作。
- 依據標示不是四種之一，或把傷害級距標成 MEASURED。
- 撤退門檻和 expect 寫的不一樣。
