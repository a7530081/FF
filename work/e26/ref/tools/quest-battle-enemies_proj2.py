import json,sys,io
out=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
root='D:/Download/remake/data/original-client/quest-battles'
for i in sys.argv[1].split(','):
    d=json.load(open(root+'/%s.json'%i,encoding='utf-8'))
    out.write('== QB %s keys=%s\n'%(i,list(d.keys())))
    e=d['enemies']
    out.write(json.dumps({k:v for k,v in e.items() if k!='layout'},ensure_ascii=False)[:700]+'\n')
    for x in e['layout']:
        nc=x.get('nameCandidate') or {}
        out.write('  %s row=%s base=%s wave=%s name=%s %s pos=%s lbl=%s\n'%(x['param'],x.get('levelRow'),x.get('bnpcBaseId'),x.get('wave'),nc.get('bnpcNameId'),nc.get('displayNameTC'),x['position'],x.get('label')))
    out.write('entry: '+json.dumps(d.get('entry'),ensure_ascii=False)[:900]+'\n')
    for k in ('params','unresolvedParams','notes','otherParams','sheetParams'):
        if k in d: out.write(k+': '+json.dumps(d[k],ensure_ascii=False)[:1500]+'\n')
    ap=d.get('adaptedProposal') or {}
    out.write('AP waves: '+json.dumps(ap.get('waves'),ensure_ascii=False)[:600]+'\n')
out.flush()
