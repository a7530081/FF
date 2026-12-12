"""Generate native catalogs for four independent disabled expansion proposals, and replay each applied patch."""
from pathlib import Path
from collections import Counter
import argparse,hashlib,itertools,json,runpy,subprocess,sys,tempfile
HERE=Path(__file__).resolve().parent
CODEX=HERE.parents[1]
ROOT=CODEX.parents[1]
sys.path.insert(0,str(CODEX/'sb-base/tools'))
from routes import scan
def table(n,cols):
    return dict(scan(n,cols))
def catalog(v):
    territory=table('TerritoryType',[29])
    items=table('Item',[9]) if v in ('sb','ew') else {}
    if v=='sb':
        raw=table('SpearfishingItem',[1])
        bases=table('GatheringPointBase',range(10))
        rows=[]
        for i,(z,level,b,shadow) in scan('SpearfishingNotebook',[2,0,9,1]):
            if territory.get(z)!=[2]:continue
            gatherType,baseLevel,*slots=bases[b]
            assert gatherType==5 and baseLevel==level
            fish=[dict(fishRow=f,item=raw[f][0],name=items[raw[f][0]][0]) for f in slots if f]
            rows.append(dict(notebook=i,zone=z,level=level,pointBase=b,shadow=shadow,fish=fish))
        return dict(points=rows)
    if v=='shb':
        cfc=table('ContentFinderCondition',[1,10,17,43])
        parties=table('ContentMemberType',[7,11,12,13,14])
        enpc=table('ENpcResident',[0])
        rows=[]
        for i,vals in scan('DawnContent',[0,8]+list(range(12,20))):
            c,q,*ns=vals
            if not c or territory.get(cfc[c][0])!=[3]:continue
            z,party,level,name=cfc[c]
            size,tank,heal,melee,ranged=parties[party]
            ids=[n for n in ns if n]
            assert len(ids)==len(set(ids)) and all(n in enpc and enpc[n][0] for n in ids)
            assert tank+heal+melee+ranged==size
            rows.append(dict(dawn=i,cfc=c,zone=z,minLevel=level,name=name,size=size,roles={'tank':tank,'healer':heal,'damage':melee+ranged},npcs=ids,names=[enpc[n][0] for n in ids],questCandidate=q))
        return dict(duties=rows)
    if v=='ew':
        pou=table('MJIItemPouch',[0])
        keys=table('MJIKeyItem',[0])
        mat=table('MJIRecipeMaterial',[0,1])
        rows=[]
        for i,vals in scan('MJIRecipe',range(15)):
            _,key,product,n=vals[:4]
            costs=[]
            for ref,qty in zip(vals[4:14:2],vals[5:14:2]):
                if not qty:continue
                row,extra=mat[ref]
                costs.append(dict(material=ref,pouch=row,item=pou[row][0],name=items[pou[row][0]][0],amount=qty,other=extra))
            if not costs: continue
            assert bool(key)!=bool(product) and n>0
            outItem=keys[key][0] if key else pou[product][0]
            rows.append(dict(recipe=i,key=key or None,output=None if key else product,outputItem=outItem,name=items[outItem][0],ingredients=costs,**{'yield':n},resolved=all(not m['other'] for m in costs)))
        return dict(recipes=rows)
    rows=[]
    act=table('Action',[0])
    for i,vals in scan('MKDSupportJob',[0,5,6]+list(range(7,17))):
        name,cap,j=vals[:3]
        if not name:continue
        actions=[dict(rank=rank,id=a,name=act[a][0]) for rank,a in zip(vals[3::2],vals[4::2]) if a]
        rows.append(dict(row=i,name=name,maximum=cap,jobIndex=j,actions=actions))
    c,= [i for i,(t,ct,n) in scan('ContentFinderCondition',[1,45,43]) if ct==38 and territory.get(t)==[5]]
    zone=table('ContentFinderCondition',[1])[c][0]
    return dict(jobs=rows,cfc=c,zone=zone)
def checks(v,data,rule):
    passed=0
    if v=='sb':
        for p in data['points']:
            for fish in p['fish']:
                args=dict(enabled=True,confirmed=True,territory=p['zone'],point_base=p['pointBase'],fish_row=fish['fishRow'],shadow_visible=True)
                def record(**options):return rule['record_catch'](data,set(),**(args|options))
                result=record()
                assert result==({(p['notebook'],fish['fishRow'])},fish['item'])
                assert not rule['record_catch'](data,result[0],**args)
                assert not record(enabled=False) and not record(confirmed=False) and not record(territory=-1) and not record(fish_row=-1)
                if p['shadow']: assert not record(shadow_visible=False)
                passed+=1
    elif v=='shb':
        for d in data['duties']:
            allies=list(zip(d['npcs'][:3],['healer','damage','damage']))
            if len(allies)<3:continue
            roles={n:[role] for n,role in allies}
            args=dict(enabled=True,unlocked=True,cfc=d['cfc'],zone=d['zone'],level=d['minLevel'],player_role='tank',allies=allies,eligible_roles=roles)
            def party(**options):return rule['party'](data,**(args|options))
            assert party()==tuple(allies)
            assert party(enabled=False) is None and party(unlocked=False) is None and party(zone=0) is None and party(level=d['minLevel']-1) is None
            assert party(allies=[allies[0]]*3) is None and party(eligible_roles={}) is None and party(player_role='healer') is None and party(allies=[(-1,'healer')]+allies[1:]) is None
            passed+=1
    elif v=='ew':
        for r in data['recipes']:
            bag=Counter()
            for m in r['ingredients']:bag[m['pouch']]+=m['amount']
            before=dict(bag)
            args=dict(enabled=True,unlocked=True,recipe_id=r['recipe'])
            def craft(bag=bag,keys=set(),**opts):return rule['craft'](data,bag,keys,**(args|opts))
            result=craft()
            if not r['resolved']:
                assert result is None
                continue
            inventory,keys=result
            assert before==dict(bag) and all(n>=0 for n in inventory.values())
            assert not craft(enabled=False) and not craft(unlocked=False) and not craft(bag={})
            if r['key'] is None:
                assert inventory[r['output']]==r['yield'] and not keys
            else:
                assert keys=={r['key']} and not craft(keys=keys)
            passed+=1
    else:
        for j in data['jobs']:
            args=dict(enabled=True,zone=data['zone'],cfc=data['cfc'],job_row=j['row'],unlocked={j['row']})
            def palette(rank,**options):return rule['palette'](data,rank=rank,**(args|options))
            assert palette(1,enabled=False) is None and palette(1,zone=0) is None and palette(1,unlocked=set()) is None and palette(0) is None and palette(j['maximum']+1) is None
            for n in range(1,j['maximum']+1):
                assert palette(n)==tuple(a['id'] for a in j['actions'] if a['rank']<=n)
                passed+=1
    assert passed>0
    return passed
def run(v,base):
    out=CODEX/(v+'-base/system-round2')
    target='tools/expansion-proposals/'+v+'-native-system/'
    data=catalog(v)
    def addition(path,s):
        lines=s.splitlines()
        return f'diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(lines)} @@\n'+''.join('+'+l+'\n' for l in lines)
    patch=out/'system.patch'
    patch.write_text(addition(target+'rule.py',(out/'rule.py').read_text('utf-8-sig'))+addition(target+'native.json',json.dumps(data,ensure_ascii=False,indent=1)),encoding='utf8',newline='\n')
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        tree=Path(tmp)/'copy'
        def git(cwd,*args):return subprocess.check_output(['git','-C',str(cwd),*map(str,args)]).decode().strip()
        git(ROOT,'clone','-q','--shared','--no-checkout',ROOT,tree)
        git(tree,'read-tree',base)
        sha=git(tree,'rev-parse',base)
        git(tree,'apply','--cached','--check',patch)
        git(tree,'apply','--cached',patch)
        native=json.loads(git(tree,'show',':'+target+'native.json'))
        rule=tree/'rule.py'
        rule.write_text(git(tree,'show',':'+target+'rule.py'),encoding='utf8')
        assert data==native
        count=checks(v,native,runpy.run_path(str(rule)))
    summary=dict(base=sha,records={k:len(l) for k,l in data.items() if isinstance(l,list)},replayed=count,closedByDefault=True,live=False)
    if v=='sb':
        p=native['points'][0]
        f=p['fish'][0]
        summary['sample']={'zone':p['zone'],'point':p['pointBase'],'fish':f,'notebook':p['notebook'],'result':'first confirmed catch recorded, duplicate and unconfirmed rejected'}
    elif v=='shb':
        d=native['duties'][0]
        summary['sample']={'duty':d,'hostFixtureRoles':['tank','healer','damage','damage'],'result':'native candidate and role quota accepted; duplicate, foreign, locked and role mismatch refused','unverified':'role eligibility supplied by fixture; native per-NPC flexibility and unlock conditions are not derived'}
    elif v=='ew':
        r=next(r for r in native['recipes'] if r['resolved'] and r['output'] is not None)
        summary['sample']=r
        summary['unresolved']=[r['recipe'] for r in native['recipes'] if not r['resolved']]
    else:
        j=next(j for j in native['jobs'] if j['maximum']>0)
        summary['sample']={'job':j,'rank1':[a for a in j['actions'] if a['rank']==1],'maximumRankPalette':j['actions']}
        summary['unresolved']=[j['row'] for j in native['jobs'] if j['maximum']==0]
    (out/'verified.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(v,summary)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('versions',nargs='+',choices=['sb','shb','ew','dt'])
    p.add_argument('--base',default='origin/main')
    a=p.parse_args()
    for v in a.versions:run(v,a.base)
