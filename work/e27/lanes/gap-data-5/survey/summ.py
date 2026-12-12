import json,sys
d=json.load(open('D:/Download/remake/data/original-client/quests/definitions-e25d.json',encoding='utf-8'))['quests']
Q={q['questId']:q for q in d}
for qid in map(int,sys.argv[1:]):
  q=Q.get(qid)
  if not q: print(qid,'MISSING in e25d'); continue
  print('==',qid,q['name'],q['nativeId'],'lv',q['level'],'iss',json.dumps(q['issuer'],ensure_ascii=False),'rcv',json.dumps(q['receiver'],ensure_ascii=False))
  for s in q['steps']:
    print(' seq',s['seq'],s['type'],[t['enpcBaseId'] for t in s['targetEnpc']],[ (e['eobjId'],e.get('name')) for e in s['targetEobj']],[(t['text'],t['qty'],t['counter'],t['counterMax']) for t in s['todos']])
    for k in s['kills']: print('   kill',k['bnpcBaseId'],k['bnpcNameId'],k['name'],str(k['nameEvidence'])[:60],k.get('qty'),k.get('todoIndex'),(k.get('eventEnemy') or {}).get('levelRow'))
    for i in s['interactions']: print('   int',i['actorId'],i['actorName'],i['trigger'],i['headScene'],i['confidence'],i['completesStep'],(i.get('startsQuestBattle') or {}).get('questBattleId'))
