import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
v5={1:40,10:190,20:420,30:780,40:1600,50:2590}
L=["# 怪物 HP 依等級（Lv1–50）","",
"來源層級：**本機社群觀測（Mappy 來源系；`work/world-evidence-pack/.../stats_monster_hp_observations_community.jsonl.gz`，讀取 %d 列）**。與專案現行 HP 表同一來源系，**不是獨立來源**；非台服驗證（validation_status = COMMUNITY_OBSERVATION_NOT_TW_VALIDATED）。"%d['rowsRead'],
"Gamer Escape 參考 HP：**0 頁取得**（Cloudflare 驗證頁未通過，依規定停用該來源）。Garland 公開 JSON 不含 HP。","",
"## 與 monster HP v5 對照（眾數 = 一般野外怪最常見值）","",
"| 等級 | v5 表 | 觀測眾數（非FATE） | 觀測 n | 觀測 min–max | 野外領地眾數 | 差異 |","|---|---|---|---|---|---|---|"]
for lv,t in v5.items():
    r=d['byLevel'].get(str(lv))
    if not r: L.append(f"| {lv} | {t} | 無 | | | | |");continue
    a=r['nonFate'];p=r['projectFieldTerritories']
    pm=p['mode'] if p else '-'
    L.append(f"| {lv} | {t} | {a['mode']} | {a['n']} | {a['min']}–{a['max']} | {pm} | {(a['mode']-t)/t*100:+.1f}%（對眾數） |")
L+=["","## 全等級觀測（非 FATE；僅列 n 與眾數／中位數／最小／最大）","","| Lv | n | 眾數 | 中位數 | min | max |","|---|---|---|---|---|---|"]
for lv in sorted(d['byLevel'],key=int):
    a=d['byLevel'][lv]['nonFate'];L.append(f"| {lv} | {a['n']} | {a['mode']} | {a['median']} | {a['min']} | {a['max']} |")
L+=["","## 解讀","",
"- 一般怪的基準 HP 隨等級是單一值（Lv10=192、Lv20=413、Lv30=780、Lv40=1601、Lv50=2589），其餘為倍率檔（例：Lv25 的 2970 = 594×5、Lv35 的 6100 = 1220×5、Lv45 的 10560 = 2112×5），倍率為 BNpcBase／階級決定，來源未標示階級，**倍率歸屬為推測**。",
"- 專案 v5 表 Lv20=420／30=780／40=1600／50=2590 與觀測基準值相差 ≤2%；Lv20/30/40 殺怪比目標慢**不是 HP 表偏高造成**，應查傷害、命中率或循環。",
"- Lv35 的眾數 6100 顯然包含高階怪（觀測 min 854、p25 1220），不能當一般怪基準；查 Lv35 請用 p25 或依 BNpcBase 分類。",
"- 沒有取得官方（台服）驗證；若需更高層級來源，仍待 Gamer Escape 或其他來源（須使用者先在內建瀏覽器通過驗證）。"]
open(sys.argv[2],'w',encoding='utf-8').write("\n".join(L)+"\n")
