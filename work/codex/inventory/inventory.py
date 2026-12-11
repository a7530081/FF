import csv, datetime, json, os, pathlib, re, subprocess
root = pathlib.Path(__file__).resolve().parents[3]
out = root / "work/codex/inventory"
cutoff = datetime.datetime(2026,12,9,tzinfo=datetime.timezone(datetime.timedelta(hours=8))).timestamp()
skip = {".git","state","evidence","bin","obj","game","userdata","__pycache__","node_modules","venv",".venv",".godot","sdk","packs","shared","dotnet","nuget","web","original-front-build"}
rows=[]
for top in ("src","config","data","docs","tests","tools","work"):
    for current, dirs, files in os.walk(root/top, followlinks=False):
        dirs[:]=[d for d in dirs if d not in skip and not os.path.islink(os.path.join(current,d)) and not any(x in d.lower() for x in ("-build","-suites","dotnet-home")) and not (pathlib.Path(current)==root/"work" and d=="codex")]
        for name in files:
            p=pathlib.Path(current)/name
            if p.suffix.lower() in {".log",".png",".jpg",".jpeg",".dll",".exe",".pdb",".pyc",".zip",".rcol",".bin",".dat",".sqlite"}: continue
            try: st=p.stat()
            except OSError: continue
            if st.st_mtime >= cutoff:
                rows.append((p.relative_to(root).as_posix(),st.st_size,datetime.datetime.fromtimestamp(st.st_mtime,datetime.timezone(datetime.timedelta(hours=8))).isoformat()))
rows.sort()
with (out/"modified.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f);w.writerow(("relative_path","bytes","modified_taipei"));w.writerows(rows)
groups={}
for name,size,stamp in rows:
    key="/".join(name.split("/")[:2]); groups[key]=groups.get(key,0)+1
agents=(root/"AGENTS.md").read_bytes()
requirements=[
("R0","已完成（靜態一致）","src/Reimagined.Runs/ClientQuests.cs","FrontServedCapabilities"),
("R1","做到一半，規則已備、前端能力未宣告","work/e25b/for-A.md","## R1"),
("R2","做到一半，位置規則與路由未接","work/e25b/for-A.md","## R2"),
("R3","做到一半，重送與場景鏈待驗","work/e25b/for-A.md","## R3"),
("R4","做到一半，host 已接、前端識別待驗","src/Reimagined.OriginalFront/Program.cs","questHost.OnEmote"),
("R5","做到一半，戰鬥規則已備、前端導演未接","work/e25b/for-A.md","## R5"),
("R6","已完成（程式及既有引擎紀錄）","src/Reimagined.OriginalFront/Program.cs","DUTY quests duty-cleared"),
("R7","做到一半，候選清單存在、量測未完成","work/e25b/for-A.md","## R7"),
("R8","做到一半，數值已接、外觀未接","docs/original-client-play.md","| R8"),
("R9","做到一半，K1 規則已備、前端能力未宣告","work/e25d/for-A.md","## 2. R9"),
("R10","沒開始（前端事件 NPC 能力）","work/e25d/for-A.md","R10"),
("R11","沒開始（無 EObj 的到點路由）","work/e25d/for-A.md","## R11"),
]
lines=["# 中斷線盤點","", "結論：R6 已有程式及既有引擎紀錄；R8 數值已接、外觀仍缺。R1–R5、R7、R9–R11 仍有前端或實機缺口。以下全部是 MEASURED-static，未重新實機驗收。","", "## 1. 修改時間清單",f"列出台北時間 2026-12-09 00:00 起的 {len(rows)} 個檔案，見 modified.csv。排除 state、證據、建置、下載 SDK、遊戲副本及紀錄，未掃描存檔。時間只能證明磁碟修改時間，無法證明修改者或完成狀態。",""]
lines += [f"- {key}：{count}" for key,count in sorted(groups.items())]
lines += ["","## 2. R0–R11","| 項目 | 判定 | 最少證據 |","| --- | --- | --- |"]
for req,status,file,needle in requirements:
    text=(root/file).read_text(encoding="utf-8-sig")
    hits=[str(i) for i,s in enumerate(text.splitlines(),1) if needle in s]
    lines.append(f"| {req} | {status} | {file}:{hits[0] if hits else 'OPEN'} |")
lines += ["","event_flow.py:358 與 ClientQuests.cs:90 均只宣告 guild-join、scene-zone-move、hand-over。缺少能力不得僅因資料存在而視為前端完成。R10/R11 的未完成判定依請求文件與目前能力宣告，仍保留動態實測 OPEN。","", "## 3. AGENTS.md",f"{len(agents)} 位元組、{len(agents.splitlines())} 行；是否超過 32 KiB：{len(agents)>32768}。", "舊 Godot 路線由 2026-12-06 修訂停止；Roguelike 抽選由 2026-12-08 修訂取消。檔內舊段落仍留存，需以後續修訂理解，未修改原規則檔。","", "## 4. Git 與排除","已批准的首次還原點 872eec1，合併遠端 README 後 main 為 16f0fd6，已推送。首次還原點追蹤 2801 檔。遠端與文件相符；原專案沒有分開的 E25-A 分支可供比較，因此逐項以檔案與既有紀錄盤點。",".gitignore 全文另存 gitignore.txt；本任務僅產出 work/codex，程式及 state 維持唯讀。"]
(out/"report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
(out/"gitignore.txt").write_bytes((root/".gitignore").read_bytes())
(out/"STATUS.md").write_text("結論：盤點完成。產出 report.md、modified.csv、gitignore.txt。下一步為測試基線；實機完整性仍 OPEN。\n",encoding="utf-8")
print("Inventory completed",len(rows))