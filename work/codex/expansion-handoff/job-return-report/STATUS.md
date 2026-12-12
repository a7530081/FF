# 返區與回報，21 條單一目標路線

MEASURED　基準 2a14b38d。根目錄執行 `py -3 -B work/codex/expansion-handoff/job-return-report/verify.py`。依 job-release-sweep 的完整修補順序加上 [action.patch](action.patch)，在獨立副本載入 job-battle-steps 守衛投影。見 [verified.json](verified.json)。

每條從戰鬥段起測，保存勝利後重開，先拒絕提前回報及另一場次的返區，再接受當次返區。10 條直接回報，11 條另有一般對話 8、單一接觸 2、護送 3、動作 1。21 條均到回報並驗證重送與拒絕再次領獎。70385 的三段護送各自重開。68453 第 7 段在區 400、Level 6945484、物件 2008665 測動作 3632。

另測 17 段指定動作，含兩組三目標各六種順序，共 27 種順序。合計 1,157 項斷言，含 663 個錯誤動作案例。重載後相同擺位無法再記點。

INFERRED　ObservePlacedAction 預設關閉。可信宿主須核實當次動作效果、場次及旗標變化。CheckAction 僅接受原編號且宿主判定相符。沒有自行推測等價動作。

OPEN　67236／2、67239／3、67243／3 在原任務定義缺擺位。戰鬥勝利、返區觸發、實際護送與動作效果均以合成事件提供。未測自然接取、原版實機或多任務連玩。
