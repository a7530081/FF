import json,glob
for f in glob.glob('data/original-client/npcs/*.json')+glob.glob('work/lane-world-data/out/npcs*/*.json'):
    d=json.load(open(f,encoding='utf8'))
    for n in d['npcs']:
        if n.get('enpcBaseId') in (1006657,1034221): print(f,n['enpcBaseId'],n['name'],d['territory'],n.get('instanceId'),n.get('position'),n['spawn']['policy'])
lv=json.load(open('work/lane-world-data/build/level.json',encoding='utf8'))
print(type(lv), list(lv)[:5] if isinstance(lv,dict) else len(lv))
