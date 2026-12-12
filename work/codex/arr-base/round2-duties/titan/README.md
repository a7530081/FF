# 泰坦討伐戰 CFC 57

本機原生資料可限定 CFC57／區域1046／任務66393 seq2。尾王欄為0，InstanceContentTextData 3800–3811 是對話，沒有指定擊倒哪一個實例。舊版擺位 (InstanceId, BNpcName, BNpcBase) 為 (4039257,1801,246)、(4145900,1801,434)、(4249552,1804,1444)。第一個的 TC ModelChara306、Rank2 與同區觀測、R10 模組指向同一個泰坦候選；第二個為 ModelChara480、Rank0。另有 Name1802/Base1507 核心的本區觀測，這三個落點均不代表核心的確定出現時機。

本機 s1fa markers 省略空的 popRanges，Territories.cs 的 ReadMap 強制讀取後，RegisterInstance 失敗。在隔離副本只補空集合，3/3 候選均可落地。normalize.py 為資料修補提案，依原始 SHA、背景與區域限定，每次只改一個集合，沒有補入口座標。執行 test_normalize.py 驗證補丁語義、重放與四個拒絕情境。套用方法為 py -3 -B normalize.py 私有副本路徑，只接受 round2-duties/local 內的 Git 副本。

在現有 DutySession 上將 1801 作為尾王，把輔助物件 4145900 的死亡先送入，狀態實際成為 Cleared。真實宿主死亡回報只傳 Name，不能將索引打開。幾何修補與此負例可用上一層 verify.py 重跑。實機應同場核對入場落點、246 與 434 的區別、核心移除後是否仍在戰鬥，以及最後通關結果與 66393 的 seq2→3；單人改編未加入。
