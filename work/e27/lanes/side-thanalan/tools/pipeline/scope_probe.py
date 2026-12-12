import json,glob,collections
qs={}
for f in glob.glob('data/story/quests/quests/*.json'):
    d=json.load(open(f,encoding='utf8')); qs[d['id']]=d
T7={130,131,140,141,145,146,147}
EXCL=lambda c: c in ('新生艾奧傑亞主線任務','無效分類','季節活動') or '職業任務' in c or '特職' in c
out=[]
for q in qs.values():
    if q['expansion']['id']!=0 or q['requirements']['classJobLevel']>50: continue
    cat=q['journal']['category']
    if EXCL(cat) or q.get('inMsq'): continue
    iss=q.get('issuer') or {}; t=(iss.get('placement') or {}).get('territoryId')
    if t in T7 or cat=='薩納蘭支線任務':
        out.append(q)
print(len(out))
print(collections.Counter((q['journal']['category'],(q['issuer'] or {}).get('placement',{}) and q['issuer']['placement'].get('territoryId')) for q in out))
print(collections.Counter(q['journal']['category'] for q in qs.values() if q['expansion']['id']==0 and q['requirements']['classJobLevel']<=50 ).most_common(40))
# issuer none?
print(sum(1 for q in out if not q.get('issuer')), sum(1 for q in out if q['issuer'] and not q['issuer'].get('placement')))
ids=sorted(q['id'] for q in out if q['journal']['category']!='第七星曆編年史：巴哈姆特')
json.dump(ids,open('C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/st/ids.json','w'))
print(len(ids))
