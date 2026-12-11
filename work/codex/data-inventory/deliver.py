from pathlib import Path
import json,subprocess,re
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
j=json.loads((O/'summary.json').read_text(encoding='utf-8'));u=j['totals']['建議上傳'];d=j['totals']['要我決定']
section=f'''<!-- task14-start -->
# 任務14：data/config/state上傳前盤點
建議上傳 {u['files']} 檔、{u['bytes']} 位元組；要擁有者決定 {d['groups']} 組（{d['files']} 檔）。
完整三份互斥清單、來源及限制見 data-inventory/report.md；gitignore.patch尚未套用，data/config/state未暫存或上傳。
保護目錄僅統計；未讀其內容，未執行遊戲、服務、測試或資料產生器。
大小、敏感種類、執行與測試路徑均附機器可核對明細；來源／耗時未證明處保留OPEN。
本次只交付任務14，先前任務仍暫停；以下保留先前里程碑，並非本次的新驗收。
<!-- task14-end -->

'''
p=R/'work/codex/REPORT.md';old=p.read_text(encoding='utf-8-sig')
if '<!-- task14-start -->' in old:old=re.sub(r'<!-- task14-start -->.*?<!-- task14-end -->\s*','',old,count=1,flags=re.S)
p.write_text(section+old,encoding='utf-8')
head=subprocess.check_output(['git','-c','safe.directory='+R.as_posix(),'-C',str(R),'show','HEAD:work/codex/REPORT.md']).decode('utf-8')
(O/'REPORT-index.local.md').write_text(section+head,encoding='utf-8')
(O/'README.md').write_text('''# 任務14交付說明
結論見report.md第一行；本輪盤點完成後停止，等待擁有者決定。

- report.md：三份互斥集合與合計大小，並說明已驗證、推定、未決。
- gitignore.patch：未套用的逐檔白名單；state完全維持忽略。
- recommendations.json：精確上傳候選檔名與各集合統計。
- sizes.md、metadata.json：第一／第二層目錄、最大10檔及副檔名分布；保護目錄只有總數大小。
- classification.md/json、producer-registry.json：分類、來源家族、工具Git追蹤狀態；不等於逐檔未手改證明。
- scan-findings.json、large-files.json：只留檔名、種類及大小；無匹配值。
- runtime-paths.json、tests.md、test-dependencies.json：存在性及靜態依賴；未執行測試，不宣稱動態依賴完整。
- validation.json：原.gitignore未變、patch檢查、白名單相等及未審查檔案繼續忽略的檢查。

## 本機明細與範圍
manifest.local.json、source-files.local.txt、scan-progress.local.json、nontext.json及ignore-check-fixture只留本機，沒有來源檔內容。大型逐檔decision-files.md如超過20MiB也只留本機；三份集合的目錄合計仍完整在report.md。
現有JSON可直接複核，不必重跑全量掃描。腳本是此輪盤點工具，不是主線服務變更。
原資料夾與.gitignore未改，不套用任何patch。要上傳資料需另取得擁有者針對清單的同意。
''',encoding='utf-8')
(O/'STATUS.md').write_text('''# 任務14狀態
結論：唯讀盤點與報告完成；原資料與.gitignore未改，patch未套用。靜態驗證見validation.json，Git提交／推送結果由Git記錄與回覆核對。
已完成：第一／第二層大小與組成、分類與來源家族、敏感種類、大小門檻、執行與逐套件依賴、三份互斥清單與精確白名單提案。
限制：保護兩處只數量大小；已知二進位不開內容，大文字／未知編碼不宣稱無機密；再生成時間及完整動態測試依賴仍OPEN。
下一步：只提交本任務與總報告新段落，推送後停止；等待擁有者決定。不暫存、提交data/config/state。
''',encoding='utf-8')
print(json.dumps({'task14_report_prepared':True,'prior_local_report_changes_preserved':True}))
