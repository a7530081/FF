# 單人住宅

以 3c5cfe3 為基準，rules.patch 新增獨立 Python 規則模組，沒有部署到服務。完整表格只在 out/。重跑時在本資料夾建立 isolated/，將修補檔內的 housing.py 存入其中（在 isolated/ 執行 git apply --directory 所對應的路徑時須以副本根目錄為準），再將 check.py 複製到同一目錄。用專案 venv 的 python -B extract.py，接著 python -B isolated/check.py。第一次已驗證兩種目錄、所有權、進出、拒絕未核可的座標、背包守恆及重試。原版客戶端未測。精確指令見 replay.py。
