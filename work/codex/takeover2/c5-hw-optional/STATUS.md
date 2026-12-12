# c5-hw-optional 第五波複查補充

替代原整份補丁，請勿疊套。與 job-quests 的 new-job-definitions.json 逐一比對 ID 和名稱，67645、67646、67659 三筆歸 job-quests。同步排除建表器來源，清理 inventory、register 與區域清單。保留 141 份定義，106 先留、35 要改，場景候選 2 筆，登記 0，enabled 與 live 均為 false。共 146 檔。

## 重現

來源固定在 `68cb00d4` 的 `work/e27/lanes/c5-hw-optional/c5-hw-optional.patch`。原始補丁 SHA-256 採 LF，為 `5e0199461d5bc1e9caf4041b60a55fb1ec76ade7f9e9a6bdcd8e40b4d759e790`。

在本目錄執行 `py -3 -B -X utf8 verify.py`，唯讀核對指定提交與 SHA256SUMS，並以 `git apply --check --no-index` 檢查替代補丁。加 `--emit` 可重製本目錄替代補丁與摘要。未執行原程式、建置、套用、登記或實機。
