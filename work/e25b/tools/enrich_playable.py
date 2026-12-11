"""E25-B: additive enrichment of the installed data/original-client/quests/playable.json for the generic step rules (ClientQuests.cs E25-B).
Adds, from work/quest-data/cache/records.json (Quest sheet + Lua static, same input as the E24 generator), only keys the list lacks:
  steps[].emoteIds   (use-emote; client-lua-static)      steps[].actionIds (use-action-at-location)
  steps[].questBattleId (quest-battle step; client-sheet) quests[].instances (cfcId list of instance-entry duties; client-sheet)
Nothing else changes (the E24 merge kept the 32 earlier entries as installed; a full regeneration would rewrite them). Idempotent.
usage: python -B enrich_playable.py <in playable.json> <out playable.json>"""
import json, sys
ROOT = 'D:/Download/remake'
src, dst = sys.argv[1], sys.argv[2]
records = json.load(open(ROOT + '/work/quest-data/cache/records.json', encoding='utf-8'))
doc = json.load(open(src, encoding='utf-8'))
added = {'emoteIds': 0, 'actionIds': 0, 'questBattleId': 0, 'instances': 0}
for q in doc['quests']:
    r = records.get(str(q['questId']))
    if r is None:
        continue
    by_seq = {s.get('seq'): s for s in r['steps'] if s.get('seq') is not None}
    for st in q['steps']:
        rs = by_seq.get(st['seq'])
        if rs is None or rs.get('type') != st['type']:
            continue
        for k in ('emoteIds', 'actionIds', 'questBattleId'):
            if rs.get(k) and k not in st:
                st[k] = rs[k]
                added[k] += 1
    if 'instances' not in q:
        q['instances'] = [dict(cfcId=i.get('cfcId'), name=i.get('name'), territoryId=i.get('territoryId'), levelRequired=i.get('levelRequired'), evidence=i.get('label'))
                          for i in (r.get('instances') or [])]
        added['instances'] += 1 if q['instances'] else 0
doc.setdefault('enrichedBy', 'work/e25b/tools/enrich_playable.py (E25-B; additive keys only)')
json.dump(doc, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(added))
