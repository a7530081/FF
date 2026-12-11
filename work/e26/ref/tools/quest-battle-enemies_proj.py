import json,glob,os,sys
root='D:/Download/remake/data/original-client/quest-battles'
idx=json.load(open(root+'/index.json',encoding='utf-8'))
for b in idx['battles']:
    p=root+'/%d.json'%b['questBattleId']
    d=json.load(open(p,encoding='utf-8'))
    e=d['enemies']; en=d.get('entry') or {}
    unb=[x['param'] for x in e['layout'] if not (x.get('nameCandidate') or {}).get('bnpcNameId')]
    flag=''
    if e['count']==0: flag+=' NOENEMY'
    if en.get('confidence') in (None,'none'): flag+=' NOENTRY'
    print(b['questBattleId'],b['questId'],b['quest'],d['territory']['territoryTypeIds'],'enemies',e['count'],'unbound',len(unb),'entry',en.get('confidence'),en.get('questSequence'),flag, 'AP' if d.get('adaptedProposal') else 'noAP')
