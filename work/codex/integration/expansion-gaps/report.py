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
        '737 筆中，12 筆為對話試驗，4 筆為有條件的互動試驗，4 筆遭主機排除，717 筆尚未掛載。'
        '**新串接兩段試驗**，67121 → 67122 及 67127 → 67128 → 67129。前置 67120、67126 尚缺，不能據此認定可從頭自然推進。',
        '',
        '|版本|總數|對話試驗|條件互動|主機排除|未掛載|其中只缺一區|只缺兩區|',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for version, counts in s['versions'].items():
        lines.append('|'+version+'|'+ids((counts[k] for k in
                     ('total','dialogue','interactions','excluded','unregistered','oneZone','twoZones')), '|')+'|')
    lines += [
        '',
        f"對話試驗為 {ids(s['reviewedDialogue'])}。其中 69546、69550 另需過場開關。純對話只有 69549 → 69550 直接相接，且須開啟該開關。67149 的 398 區另需指定選取及地形核驗。"
        f"主機排除 {ids(s['excluded'])}，不併入指定試驗。以上均無實機通關結論。",
        '',
        '## 5.x 過場的選取條件',
        '',
        '在前端要求全部 16 筆、其他開關均符合時，OF_EXPANSION_SCENE_PROOF 只有值為 1 才會選入 69546、69550。'
        '表中的 5.x 對話試驗 3 筆已包含這兩筆。原始清單用於比對，未開啟時不會退回舊版場次。',
        '',
        '|核對項目|任務數|場次|',
        '|---|---:|---:|',
        f"|[原始清單](../expansion-quest/plans.json)|16|{s['trialSceneCounts']['manifest']}|",
        f"|未開過場開關|14|{s['trialSceneCounts']['proofOff']}|",
        f"|開啟並套用[補充資料](../scene-review-5x/clips.json)|16|{s['trialSceneCounts']['proofOn']}|",
        '',
        '- **69546** 第 1 段由場景 3 接 4（影片 2430），回報在場景 9（影片 2431）前補對話 8。領獎結果須與該次回傳一致。',
        '- **69550** 第 1 段由場景 4 接 5（影片 2436）。回報保留 11，與前一段同一位 NPC，仍需另一次互動。',
        '',
        '共增加兩場影片及一場對話。逐段新舊對照收在 sceneProof。'
        '離線核對了順序、對象、影片及領獎回傳，原版客戶端是否在同一輪點擊連播仍為 OPEN。',
        '',
        '## 有條件的互動試驗',
        '',
        '四筆皆為 50 級，需由 OF_EXPANSION_QUEST_TRIAL 指定，並啟用 OF_SCENES_NEW、OF_E27_EXPANSION_NPCS、OF_QUEST_VARS。'
        '逐筆條件收在 quests.json 的 interaction。genericBlockers 保留一般對話入口無法支援的項目。這些例外僅限四筆指定試驗。',
        '',
        '- **67121 → 67122** 的前置 67120 尚未掛載。67121 在 397 區第 2 段需 3 次符合擺位的死亡證明，'
        '同一回執不得重複。每次計 1 份是近似規則。向 1011241@5787644 交付 2001572 × 3，依序核對場景 5、6。'
        '需另開 OF_HW_SUPPLY_397，且主機確認位置可用。67122 在第 1 段須向 1011903@5789834 交付 2001573 × 1，'
        '場景 2、3 依序確認並留下回執。兩筆都需 OF_QUEST_ITEM_RECEIPTS、OF_QUEST_ALLOW_HANDOVER，OF_QUEST_VARS_SEED 不可為 off。',
        '- **67127 → 67128 → 67129** 的前置 67126 尚未掛載。67128 在 401 區第 2 段互動 2005409@5857517、'
        '2005410@5857520 後各擊倒兩名指定敵人，2005411@5857522 只需互動。場景依物件分別為 5、11、17。'
        '需開 OF_HW_PATROL_401、OF_QUEST_EOBJ、OF_QUEST_EOBJ_SPAWN、OF_QUEST_EVENT_ENEMIES。'
        '67129 需開 OF_QUEST_EMOTE，第 1 段對 1013498@5885258、1012359@5857497、1012360@5857501 各使用一次動作 30。'
        '兩筆 OF_QUEST_VARS_COMPLETE 都不可為 first。',
        '',
        '[397 區隔離試驗](../supply-field/README.md) 的 40 筆觀測推算出 14 個合成位置，隔離載入 14 個，'
        '對照組為 0。原表仍標示 runtime_ready=false。'
        '[401 區補充資料](../expansion-sites/README.md) 限定核對物件擺位、敵群與場景，'
        '原始 XDEF 仍列 2 筆物件、3 筆名稱缺口。敵人名稱及等級為推定。'
        '[野外目標規則](../../../../src/Reimagined.Runs/ExpansionFieldObjectives.cs) · '
        '[交件與動作證明](../../../../src/Reimagined.Runs/ExpansionInteractions.cs)。',
        '',
        '## 各版本優先驗證三筆',
        '',
        '取捨依據為能否連接已審試驗、同區連續性與可共用的資料。箭頭為 chain.json 直接前後置，粗體為候選。'
        '單區 17 筆均未直接銜接這 16 筆試驗，需另補前置流程。',
        '',
        '|版本|前置 → 候選 → 後續|還要驗證的項目|',
        '|---|---|---|']
    reasons = {
        67892:'前一筆已入試驗。133 區第 1 段 1000460@3854439 的場景 4 僅有 order-dp，場景 2、3 未分配。需分支證據。',
        67120:'可接 67121、67122。原始定義缺三個物件及一段場景確認，前置 67119 受主機排除。',
        67126:'可接 67127、67128、67129。仍有位置、場景與轉場缺口，前置 67118 受主機排除。',
        67984:'635 城鎮，兩站。先核地形、進出及 67983 前置。',
        67985:'同區六站，可接上筆。67986 第 1 段場景 4 為 cutscene，現有一般對話檢查拒絕。',
        67988:'612 野外，與 68063、68067 共用。若另補 635，還能驗 67990、67998。',
        68877:'817 野外。前置 68876 另有風脈獎勵，僅補區域仍無法連續完成。',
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
        '沿用 [主線篩選](../story-coverage/scan.py) 的 63 筆對話初選，四筆條件互動另行核對。30 筆只缺一區且各段目標唯一，'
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
        'route 的 shape-checked 指對話資料通過兩個離線載入器，interaction-checked 指專用條件與載入器核對通過，scene-proof-checked 指補充過場核對通過，not-applicable 代表未進入該檢查。'
        '實際掛載仍須 [伺服器檢查](../../../../src/Reimagined.Runs/ExpansionQuestTrials.cs)、前端清單、雜湊、地形、NPC 開關及角色前置。'
        '未修改任何清單，未啟動遊戲或服務。',
        '',
        '反例測試另比對 397 區 16 組計數變化，401 區 32 種狀態與 4 類動作共 4,096 組轉換，合法 64 組。'
        '這些離線測試只核對前端規則及主機靜態條件，沒有執行主機或遊戲。',
        '',
        '於專案根目錄執行以下指令。預設唯讀比對兩份結果，--write 僅重建此目錄的 README.md 與 quests.json。',
        '',
        '```powershell',
        '& work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/codex/integration/expansion-gaps/scan.py --check --self-test',
        '```']
    return '\n'.join(lines)+'\n'
