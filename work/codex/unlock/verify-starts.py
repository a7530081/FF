import json,pathlib,sys
root=pathlib.Path(__file__).resolve().parents[3]
out=root/"work/codex/unlock"
read=lambda p:json.loads(p.read_text(encoding="utf-8-sig"))
doc=read(out/"quests.json")
coverage=read(root/"data/original-client/quests/coverage-arr-e25d.json")["quests"]
lookup={q["questId"]:q for q in coverage}
cities=read(out/"city-starts.json")
for city in cities:
    q=lookup.get(city["quest"],{})
    city["coverage_status"]=q.get("status")
    city["front_served"]=q.get("frontServed")
    city["actual_capabilities"]=q.get("capabilities",[])
    city["coverage_blocked_by"]=q.get("blockedBy",[])
    city["reachable_count_before_first"]=None
    city["scope"]="OPEN: complete city-specific traversal not finished; listed membership alone cannot prove opening is playable."
(out/"city-starts.json").write_text(json.dumps(cities,ensure_ascii=False,indent=2),encoding="utf-8")
report=(out/"report.md").read_text(encoding="utf-8")
report=report.replace("起始任務自身受阻時，新角色在該主線鏈起點前可完成 0 個。","本輪未完成城市分支遍歷，不能把起點數量填成已驗證的 0。")
report+="\n## 三城開場的實際閘門核對\n"
for city in cities:
    report+=f"- {city['city']}，{city['quest']}，coverage 狀態 {city['coverage_status']}，frontServed={city['front_served']}，capabilities={city['actual_capabilities']}。完整連續可走數仍 OPEN。\n"
report+="\n任務狀態：進行中。現有來源中 msq 分組與模板 298 的計數存在差異，需連同前置 any/all 修正後才提供實機線排序建議。目前工具輸出僅供查核，未更新 TASKS.md 的實機優先順序。\n"
(out/"report.md").write_text(report,encoding="utf-8")
(out/"STATUS.md").write_text("結論：518 筆來源整理完成，missing 空集合 164 與清單吻合。排序已執行，但工具 any/all 及 listed-held 差異尚待處理；三城連續任務數 OPEN。不可宣稱任務完成。下一步為保留原始前置語義的計算與來源分組核對。\n",encoding="utf-8")
print("Corrected city traversal status to OPEN; recorded actual front gates.")