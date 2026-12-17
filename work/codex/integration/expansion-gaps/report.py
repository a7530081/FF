"""Render a short human review. Counts and adjacency come from the same rows as quests.json."""


def ids(keys, sep='、'):
    return sep.join(map(str, keys)) or '—'


def render(s):
    records = {r['id']:r for r in s['rows']}
    def link(q):
        r = records[q]
        return f"{ids(r['previous'],'/')} → **{q}** → {ids(r['next'],'/')}"

    lines = [
        '# 3.x 至 7.3 主線接入缺口',
        '',
        '737 筆中，12 筆已列入指定試驗，4 筆遭主機排除，721 筆尚未掛載。'
        '**沒有可直接加進現有入口的新任務**。優先查 67892 能否接續 67891，再驗 635 區的 67984 → 67985。',
        '',
        '|版本|總數|指定試驗|主機排除|未掛載|其中只缺一區|只缺兩區|',
        '|---|---:|---:|---:|---:|---:|---:|']
    for version, counts in s['versions'].items():
        lines.append('|'+version+'|'+ids((counts[k] for k in
                     ('total','trial','excluded','unregistered','oneZone','twoZones')), '|')+'|')
    lines += [
        '',
        f"已審試驗為 {ids(s['reviewed'])}。只有 69549 → 69550 直接相接。67149 的 398 區另需指定選取及地形核驗。"
        f"主機排除 {ids(s['excluded'])}，不併入指定試驗。以上均無實機通關結論。",
        '',
        '## 各版本優先驗證三筆',
        '',
        '取捨依據為能否連接已審試驗、同區連續性與可共用的資料。箭頭為 chain.json 直接前後置，粗體為候選。'
        '單區 17 筆均未直接銜接已審 12 筆，需另補前置流程。',
        '',
        '|版本|前置 → 候選 → 後續|還要驗證的項目|',
        '|---|---|---|']
    reasons = {
        67892:'前一筆已入試驗。133 區第 1 段 1000460@3854439 的場景 4 僅有 order-dp，場景 2、3 未分配。需分支證據。',
        67122:'397 區已在服務表。第 1 段 1011903@5789834 的場景 2、3 交付 2001573，需核對扣除、取消及重試。',
        67129:'401 區已在服務表。動作 30 對三個實例 5885258、5857497、5857501，需逐一記錄命中並防重。',
        67984:'635 城鎮，兩站。先核地形、進出及 67983 前置。',
        67985:'同區六站，可接上筆。67986 第 1 段場景 4 為 cutscene，現有一般對話檢查拒絕。',
        67988:'612 野外，與 68063、68067 共用。若另補 635，還能驗 67990、67998。',
        68877:'817 野外。前置 68876 另有風脈獎勵，單獨補區無法串通。',
        69158:'需 815、819 兩區。',
        69298:'需 621、844 兩區。',
        69937:'959 野外。仍需先通過 69936。',
        70287:'需 962、963 兩區。',
        70206:'另缺 963。第 1 段 1043821@9552907 的場景 2 為 cutscene，需另核過場結束。',
        70416:'1188 野外。該區的 70424 尚需風脈獎勵。',
        70446:'1185 城鎮。另補 1187 才能驗 70413。',
        70454:'1190 野外。仍需先通過 70453。'}
    for version, counts in s['versions'].items():
        for q in counts['priority']:
            lines.append(f'|{version}|{link(q)}|{reasons[q]}|')
    lines += [
        '',
        '## 單區候選與誤判',
        '',
        '沿用 [主線篩選](../story-coverage/scan.py) 的 63 筆初選。30 筆只缺一區且各段目標唯一，'
        '21 筆通過 [計畫檢查](../expansion-quest/verify_plans.py)，20 筆通過 [前端資料檢查](../../../original-client-run/expansion_quests.py)。'
        '再扣除風脈獎勵及 NPC 角色不符，剩 17 筆。這 11 區在補充索引均標示碰撞與場景標記未備，'
        '無法只改掛載欄位。未檢查存檔或實機快取。',
        '',
        '|區域與類型|任務 ID|',
        '|---|---|']
    for z, qs in sorted(s['oneZone'].items(), key=lambda pair:(-len(pair[1]),pair[0])):
        zone = s['zones'][z][0]
        lines.append(f"|{z} {zone['bg']} {zone['type']}|{ids(qs)}|")
    f = s['flags']
    lines += [
        '',
        '另有 7 筆只缺兩區，分別為 '+ '、'.join(f"{q}（{ids(z,'/')}）" for q,z in s['twoZones'].items())+'。'
        '其中 68053 → 68054 共用 622，後者再需 614。',
        '',
        '- 68006 的 offer → talk → accepted 目前僅 70062 有例外。68003 第 1 段 128 區 1020434@6844566 與 '
        '70431 第 1 段 1187 區 1046916@10305377 的角色為 target。若沿用放置路徑的 _linked，talk 要求 involved。',
        '- 34 筆風脈獎勵逐筆對得上 travel/flight.json，無一出現在 flight-e17.json 的整組里程碑。'
        '70424 對 2818414、70431 對 2818399。單顆風脈與整區可飛須分開驗證。',
        '- 67773–67776、70282 的物品表共缺 21 個 ID。70493 的 41759 在表內，數量為 0。'
        '另有 67783 的兩個場景未固定及兩個場景未使用，無法僅憑 mappedForPlay 進入試驗。',
        '',
        '## 核對方式',
        '',
        f"[逐筆結果](quests.json) 的 flags 可重疊。定義未完 {f['definition']}，場景 {f['scene']}，"
        f"缺獨立場景檔 {f['dispatch-file']}，NPC 綁定 {f['npc-binding']}，交付 {f['delivery']}，"
        f"一般戰鬥 {f['combat']}，任務戰鬥 {f['battle']}，副本 {f['duty']}。"
        '缺獨立檔僅指對話入口所需格式。types、capabilities、openKinds 及 details 可追溯各段原因。',
        '',
        '由 lane 和 id 定位 data/original-client/quests/e28-xdef-{lane}/{id}.json 與同目錄 scenes/{id}.json，'
        '對照 data/story/msq/quests/{id}.json、data/original-client/npcs/{區域}.json 和 data/territories/served-index.json。'
        'route 的 shape-checked 僅指兩個離線載入器通過，not-applicable 代表未進入該檢查。'
        '實際掛載仍須 [伺服器檢查](../../../../src/Reimagined.Runs/ExpansionQuestTrials.cs)、前端清單、雜湊、地形、NPC 開關及角色前置。'
        '未修改任何清單，未啟動遊戲或服務。',
        '',
        '於專案根目錄執行以下指令。預設唯讀比對兩份結果，--write 僅重建此目錄的 README.md 與 quests.json。',
        '',
        '```powershell',
        '& work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/codex/integration/expansion-gaps/scan.py --check --self-test',
        '```']
    return '\n'.join(lines)+'\n'
