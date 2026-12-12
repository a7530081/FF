# 十一職解鎖與換職後回報

MEASURED　基準 dedd86c7。根目錄執行 `py -3 -B work/codex/expansion-handoff/job-unlock-eleven/verify.py`。在 [七職順序](../job-unlock-seven/STATUS.md) 之後追加本目錄 [extend.patch](extend.patch)。兩個授予與資格開關均預設關閉。十一職各測開啟和關閉，合計 651 項斷言。每職均從解鎖任務回報換職，第一個限職任務重開後完成。見 [verified.json](verified.json)。

|職業|解鎖|初始等級|限職回報|核對技能數|測試副本排除鍵|
|---|---|---:|---|---:|---:|
|RPR|69609|70|69610|45|6|
|SGE|69603|70|69604|32|0|
|VPR|70384|80|70385|44|0|
|PCT|70390|80|70391|42|15|

INFERRED　RPR 進場選第一個已核對的候選提示，SGE 先張望再接觸，VPR 返區後三次護送互動，PCT 先完成指定地點。技能核對限名稱與等級，VPR 用 tierA。前七職已包含在內。

OPEN　未驗真實派發、自然升級、戰鬥效果及實機。青魔道士未包含在這批，仍需獨立確認限定職業資料。
