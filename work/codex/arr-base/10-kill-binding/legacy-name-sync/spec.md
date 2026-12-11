# 10c　辨識任務敵人的名稱

14 個（quest，seq，BNpcBase）可補入台服顯示名稱，涵蓋 13 個任務。名稱 ID 與本機文字相符；任務實例和名稱的關係仍是舊版配置、Garland 配對與本機 Quest／Level 的交叉推定。新增欄位標為 INFERRED。13 個任務均保留封鎖，可玩能力增量為 0。

| 判定 | 列數 | 證據 |
|---|---:|---|
| 採用名稱 | 14 | 同階的每個原生槽均是 Type 9、Object 等於 Base、正確區域；每個 instance 在本地 legacyQuest 唯一指向相同 base／name，Garland 已有此配對，步驟文字未命中異名。 |
| 步驟文字另有怪名 | 19 | 即使舊配置的名稱唯一，仍須人工釐清任務行文與敵我角色。 |
| 無精確舊版 instance | 21 | 鄰近座標、區域常見種或同 Base 無法辨別。 |
| Listener、Level 或舊版 Base 衝突 | 3 | 65855 三階均被舊生成器扁平化為 3631814。各階原生 conditionValue 分別是 3631814、3631816、3631818，原生 Level.Object 是 12、2、179，均不同於該任務 Listener 9。 |
| 原生當階成員不支持該筆寫入 | 2 | 66611/7 原扁平列 4308519 屬其他階段，同階 4308522 也指向名稱 242，仍須先校正 placement。66617/2 的 4306638、4306639 同 Base 1938 卻分別指向名稱 2043、2044，單值綁定無法表達。 |

固定提交 27f4109 的 work/e26/ref/monsters.md 提供 instanceId 對接線索。重算歷史 join 得 35 個精確且 Base/名稱一致的候選，其中 19 筆異名、16 筆無異名。再核對同階原生槽後採 14 筆。64 筆既有且命中此對接鍵的綁定均重現原名稱。其中部分既有名稱和新規則共享舊版或社群來源，回測無法證明台服伺服器的實際命名。

逐列見 audit.json 的 rows 與 controls。依據是本機原始 kill-evidence、10 層 native-levels 的同階槽位、data/original-client/spawns/{territory}.json 的 separate.legacyQuest[].points、台服 Level／BNpcName 表。R10 與專案的 Sapphire 配置同源。

## 重跑與差異

1. 在獨立副本以 27f4109 加 05 至 11 層（含 07b、10b）建立私有 index，使用前置層重建 work/e25d/out/10c-before，再以 apply-10c.py --root 指定副本。補丁 SHA-256 為 1a7dba7dfb636580fa1010f88857eb3f231f0f860497f38f05b58e5bdefce99b。
2. 使用既有 records.json、coverage-base.json、playable-before-e25d.json、kill-evidence.json 與 questionable 統計。audit.py --root 指向含證據的專案，--out 指向本層輸出，可重算 59＋64 筆對照。
3. 套用後在私有副本用 Python -X utf8 -B 依序執行 work/e25d/tools 下的 apply_kill_bindings.py、spawn_groups_e25d.py、small_gaps_e25d.py、build_playable_e25d.py。small_gaps 可用 E25D_REFERENCE_ROOT 指向既有唯讀參考輸入。最後一支傳入副本 work/e25d/out/10c-final 的絕對路徑。verify-scope.py --root 指定副本、--out 指定結果檔。E4 遇到已改變的同階槽、名稱文字、Garland 配對、區域、文本異名或名稱衝突會中止寫入。
4. 既有 177 個綁定資料列全部保留，新總數 191。13 個封鎖任務的定義有 29 筆歷史 kill 記錄受影響，包含扁平化造成的重複項。任務名稱與封鎖原因同步，計數器仍依原設定。
5. 若讓舊生成器直接將新名稱當作生怪證據，會額外產出 13 組、29 個含扁平重複列的點位，並讓兩任務進入 data-ready。補丁在兩個正常入口區分名稱與位置。spawn producer 保留原來的 unnamed 記錄，任務生成器保留「生怪成員與觸發未驗證」的封鎖。最終 spawn-groups-e25d 與前置 index 逐位元組一致，包含 156 組 K1、15 組普通擺放、1 組野外觀察與 92 個 unnamed。data-ready、playable-rules-ready、playable 均完整相同，definitions／blocked 各只有上述 13 任務改動，before-after 只改原因彙總。詳見 generation.json。

原版實機仍須在同一任務、同一階段記下顯示名稱、當次目標實例、區域與觸發結果。優先核對 66617 的兩個同 Base 異名成員及 66611 的分階目標。實機出生、擊殺回報與任務推進未實測。
