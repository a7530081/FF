# 10b 普通任務敵人的原生擺放

七組擺放依台服資料修正。成員必須同時符合工作快取的 Quest listener、當層原版 IsAcceptEvent 肯定分支，以及 Level 的 Type 9、Base、區域與有限座標。任一項不一致會在寫入 spawn groups 前中止。所用 Quest 原始列與槽位亦已由上一層 native-levels.py 用本機表逐欄核對。每組的新舊列見 generation-check.json。

上游共 172 組，156 組 K1、92 個未定名擺放和 65646 的六個觀察點保持原狀。下游只更新已安裝 data-ready 的三個 members 欄位，65917/1 與 65977/3、/5。65977/1 保留原列。其餘五個 builder 輸出前後相同；原有檔案的不同說明文字也已保留。七組內沒有增加 BNpcName、賦予生怪能力或調整計數器。65917 的兩個位置不能證明會重生。原版客戶端未實測。

## 離線重建

獨立 clone 的前置基準是 186bee62 加 05、06、07、08、07b、09、10，先把前置內容放入私有 index。補丁使用 apply-10b.py --root 指定副本。既有 records.json、coverage-base.json、playable-before-e25d.json 與 stats_questionable_combat_targets_community.jsonl.gz 依原專案相對路徑放到私有副本。E25D_REFERENCE_ROOT 可以指向提供三個歷史腳本及 mappy 表的唯讀來源；兩個產生器的輸出都以自身 clone 為根。本機台服 named_tables 維持唯讀。

1. 先在前置副本僅調整兩支產生器的根目錄與唯讀證據位置（見補丁內的 ROOT 與 REFERENCE_ROOT 兩項設定），依序以 Python -X utf8 -B 執行 work/e25d/tools/spawn_groups_e25d.py、small_gaps_e25d.py，再執行 build_playable_e25d.py，傳入副本 work/e25d/out/10b-before 的絕對路徑。也可以從一份已有根目錄修正的獨立基準副本取得這六個輸出。
2. 在具備完整補丁的副本以相同次序再生，builder 輸出指定為 work/e25d/out/10b-after。不應整份取代安裝的 data-ready，已安裝內容另含前置層說明。補丁只同步原生擺放及三個受影響的成員欄位。
3. 執行 verify-producer.py --root 指向副本，並與 generation-check.json 核對。實際重跑第三次後，spawn-groups 及六個 builder 輸出逐檔 SHA-256 相同。
最終隔離副本驗證：Quests 55/55、事件流程 67/67、場景 61/61、戰鬥結果 12/12；另核對四份既有戰鬥樣本 SHA 及輸入相依性。10b 沒有獨立重跑 JobSim 或原版客戶端。詳 offline-checks.json 與 gold-input-check.json。
