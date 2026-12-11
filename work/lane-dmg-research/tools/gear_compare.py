import json,sys
sys.stdout.reconfigure(encoding='utf8')
P='D:/Download/remake/data/original-client/'
items=json.load(open(P+'items/items.json',encoding='utf8'))
rows={r['id']:r for r in items['rows']}
cjc=items['classJobCategories']
rec=json.load(open(P+'items/starter-and-progression.json',encoding='utf8'))['classes']
MAIN={'THM':4,'CNJ':5,'GLA':1}   # BaseParam ids: STR1 INT4 MND5 VIT3
SLOTN=['MainHand','OffHand','Head','Body','Hands','Waist','Legs','Feet','Ears','Neck','Wrists','RingRight','RingLeft']
def allowed(r,abbrs):
    j=cjc.get(str(r.get('cjc')),{}).get('jobs',[])
    return any(a in j for a in abbrs)
def stat(r,pid):
    return sum(v for p,v in r.get('params',[]) if p==pid)
def wd(r,magical): return r.get('mag' if magical else 'phys',0)
def summarize(ids,cls):
    mainp=MAIN[cls]; mag=cls!='GLA'
    tot={'main':0,'vit':0,'wd':0,'def':0,'mdef':0,'n':0,'ilvl':[]}
    for i in ids:
        r=rows[i]; tot['main']+=stat(r,mainp); tot['vit']+=stat(r,3)
        if 0 in r['slots']: tot['wd']=wd(r,mag)
        tot['def']+=r.get('defPhys',0); tot['mdef']+=r.get('defMag',0); tot['n']+=1; tot['ilvl'].append(r['ilvl'])
    return tot
def best(L,cls,window):
    abbrs={'THM':['THM','BLM'] if L>=30 else ['THM'],'CNJ':['CNJ','WHM'] if L>=30 else ['CNJ'],'GLA':['GLA','PLD'] if L>=30 else ['GLA']}[cls]
    mainp=MAIN[cls]; mag=cls!='GLA'
    out={}
    for r in rows.values():
        if not r.get('slots') or r['lvEquip']>L or r['lvEquip']<L-window: continue
        if r.get('restrict',1) not in (0,1): continue
        if not allowed(r,abbrs): continue
        if r.get('ui') in (None,) : continue
        for s in r['slots']:
            if s>12: continue
            if s==0:
                score=(wd(r,mag),stat(r,mainp))
            elif s==1: score=(0,0) if mainp!=1 else (r.get('defPhys',0),0)  # shield for GLA
            else: score=(stat(r,mainp),r['ilvl'])
            k=SLOTN[s]
            if k not in out or score>out[k][0]: out[k]=(score,r['id'])
    return {k:v[1] for k,v in out.items()}
if __name__=='__main__':
    for cls in ('THM','CNJ','GLA'):
        print('=====',cls)
        for L in (10,20,30,40,50):
            lv=str(L)
            recs=rec[cls]['recommended'][lv]
            ids=[v['item'] for v in recs['slots'].values()]
            s=summarize(ids,cls)
            print(f'L{L} RECOMMENDED({recs["equipAs"]}) main={s["main"]} vit={s["vit"]} WD={s["wd"]} def/mdef={s["def"]}/{s["mdef"]} slots={s["n"]} ilvls={sorted(s["ilvl"])}')
            for w in (4,9):
                b=best(L,cls,w); ids=list(b.values()); s=summarize(ids,cls)
                print(f'    BEST(lvEquip {L-w}..{L}, any source) main={s["main"]} vit={s["vit"]} WD={s["wd"]} slots={s["n"]}  weapon={rows[b["MainHand"]]["id"]} ilvl{rows[b["MainHand"]]["ilvl"]} lvEq{rows[b["MainHand"]]["lvEquip"]} mag{rows[b["MainHand"]].get("mag")} phys{rows[b["MainHand"]].get("phys")}')
