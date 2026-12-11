from pathlib import Path
import json
O=Path(__file__).resolve().parent;W=O/'wt';p=W/'tests/Reimagined.Quests.Checks/Program.cs';s=p.read_text(encoding='utf-8')
old='    Eq(41, added.Count, "added");'
new='''    var historical = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "work/e25d/out/playable-before-e25d.json")))!["quests"]!.AsArray().Select(q => (int)q!["questId"]!).ToHashSet();
    var historicalAdded = historical.Except(before).ToHashSet();
    Eq(41, historicalAdded.Count, "E25-C historical added");
    True(historicalAdded.All(id => added.Any(q => q.Id == id)), "every E25-C added entry still listed");'''
assert old in s;s=s.replace(old,new)
old='    var ready = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "data/original-client/quests/data-ready-e25c.json")))!["quests"]!.AsArray();'
new='''    var historicalReady = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "data/original-client/quests/data-ready-e25c.json")))!;
    var historicalFront = historicalReady["frontServed"]!.AsArray().Select(c => (string)c!).ToHashSet();
    var historicalListed = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "work/e25d/out/playable-before-e25d.json")))!["quests"]!.AsArray().Select(q => (int)q!["questId"]!).ToHashSet();
    var ready = historicalReady["quests"]!.AsArray();'''
assert old in s;s=s.replace(old,new)
s=s.replace('True(quests.Find(id) is null, id + " data-ready must not be listed");','True(!historicalListed.Contains(id), id + " E25-C data-ready was not historically listed");\n        if (quests.Find(id) is { } current) True(current.Capabilities.All(QuestCatalog.FrontServedCapabilities.Contains), id + " newly listed only when current front serves all capabilities");')
s=s.replace('All(c => !QuestCatalog.FrontServedCapabilities.Contains((string)c!)), id + " waits for an unserved capability");','All(c => !historicalFront.Contains((string)c!)), id + " historically waits for an unserved capability");')
p.write_text(s,encoding='utf-8')
ns={'__file__':str(O/'stack.py')};code=(O/'stack.py').read_text(encoding='utf-8');exec(code[:code.index('step=sys.argv[1]')],ns);ns['patch']('01','02','02-cutscene.patch')
(O/'02-test-corrections.md').write_text('''結論：02的兩項失敗為歷史斷言混用了目前能力，修補保留原來的歷史約束，未放寬為任意筆數。

1. E25-C新增41保持以123→164的既有備份驗證；目前新增集合須完整保留那41筆，且每筆新列項仍需所有能力已提供。額外23筆由本次產生器與兩處總數驗證。
2. data-ready-e25c仍以該檔frontServed與164備份核對當時被擋；目前已列出的歷史候選另外檢查當前capability子集。沒有重寫歷史data-ready資料，仍驗證其definitions可載入。

新依賴：work/e25d/out/playable-before-e25d.json（既有164備份；run-layer已複製到Codex副本，非state）。同時揭露手冊「只有兩處寫死數字」還漏了一個41的歷史斷言；這次把它固定在正確的歷史集合。
''',encoding='utf-8');print('02 test assertions corrected; Quests rerun pending until current suite finishes')
