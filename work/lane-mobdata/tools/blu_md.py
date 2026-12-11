import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
L=["# 青魔法教學怪物（Garland 補充版）","",
"**結論先行：Garland 公開 mob 文件沒有任何「怪物使用技能（Action）清單」**（所有已抓文件的鍵只有 name/id/zoneid/lvl/quest/coords/drops/instance/currency）。因此無法用「哪些怪物使用該 Action」把教學怪物自動解出來；本檔只提供：(a) 既有 lane-blu 已用 BossMod 施法者＋TC 名稱解出的結果，(b) 對尚未解出的法術，用 Garland 英文名→id 拆出 BNpcBase／BNpcName → TC 顯示名、區域、等級的**候選**（以 id 為鍵、名稱僅作為入口，不是教學證明），(c) 本機證據包（BossMod／cactbot／Aho）中該法術同名 Action 的施法者命中，供人工核對。","",
"統計："+json.dumps(d['counts'],ensure_ascii=False),"",
"狀態說明：`resolved-by-action(prior lane)` = lane-blu 已有 medium/high 的 Action＋施法者證據；`candidates-only` = 僅有名稱／同名 Action 候選；`unresolved` = 連候選也沒有（例：懸賞專屬怪 Angry Sow 不在 Garland 清單）。","",
"| No | TC 法術名 | 狀態 | 既有信心 | 既有 Action | Garland 候選（garlandId／TC名／等級／區域）| 同名 Action 在證據包的命中數 |","|---|---|---|---|---|---|---|"]
for e in d['spells']:
    if e['status'].startswith('n/a'): continue
    cs=[]
    for g in e.get('garlandNameCandidates',[]):
        for c in g['garlandCandidates'][:4]:
            cs.append(f"{c['garlandId']}／{c['tcName']}（name {c['bnpcNameId']}）／Lv{c['level']}／{c['tcPlaceName'] or c['garlandZoneEn']}")
        if not g['garlandCandidates']: cs.append(f"{g['en']}: 無")
    h=len(e.get('localPackActionHits',[]))
    L.append(f"| {e['number']} | {e['tcName']} | {e['status']} | {e['priorConfidence']} | {','.join(map(str,e['priorActionIds'] or []))} | {'；'.join(cs)[:400]} | {h if 'localPackActionHits' in e else '-'} |")
open(sys.argv[2],'w',encoding='utf-8').write("\n".join(L)+"\n")
