# c5-sys-weather-time 第五波複查補充

替代原整份補丁，請勿疊套。驗證本機素材提取 named_tables/exd 下的 8 份來源檔大小及 SHA-256，來源路徑只留檔名。直接解讀 ContentFinderCondition 原生欄位，欄 0 是 cfcShortCode 內部代碼，欄 43 是 cfcName 繁中顯示名。CFC 11 為 r1d1_re／對龍城塞石衛塔。1000 筆有 201 筆空名，保留空字串。793 筆單一天候、207 筆多天候。兩份原始 Python 工具未改，未驗證運行時行為。

## 重現

來源固定在 `68cb00d4` 的 `work/e27/lanes/c5-sys-weather-time/c5-sys-weather-time-0001.patch`。原始補丁 SHA-256 採 LF，為 `0b620d0929d5ef33631c546790f41fbb4da66f8c6a5f74eec1c2e980d406f679`。

在本目錄執行 `py -3 -B -X utf8 verify.py`，唯讀核對指定提交與 SHA256SUMS，並以 `git apply --check --no-index` 檢查替代補丁。加 `--emit` 可重製本目錄替代補丁與摘要。未執行原程式、建置、套用、登記或實機。
