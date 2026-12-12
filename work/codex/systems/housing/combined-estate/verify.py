"""Five-layer replay in a private temporary repository. No character saves, sockets or clients."""
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
import json
import sys
import subprocess

HERE=Path(__file__).resolve().parent
H=HERE.parent
def run():
    layers=[H/'rules.patch',H/'estate-services/estate-services.patch',H/'storage-evidence/storage-rule.patch',H/'lottery/lottery.patch',HERE/'combined.patch']
    groups=[]
    with TemporaryDirectory(dir=HERE) as td:
        subprocess.run(['git','init','-q'],cwd=td,check=True)
        for path in layers:
            for flags in (['--check'],[]):
                subprocess.run(['git','apply',*flags,str(path)],cwd=td,check=True)
        sys.path.insert(0,td)
        from estate_lottery import DAY,Lottery,Round,Standing
        from combined_estate import EstateWorld
        assert Path(td,'combined_estate.py').read_text(encoding='utf8').splitlines()==(HERE/'combined.py').read_text(encoding='utf8').splitlines()
        t=40*DAY
        private,guild,direct=(1,0,1),(1,0,2),(2,0,1)
        qty={a:1000 for a in ('A','B','C')}
        stock={a:{6601:2,6686:2} for a in qty}
        plots={p[1:] for p in (private,guild,direct)}
        draw=Lottery({n:Round(p,100,typ,t+(n-1)*4,t+(n-1)*4+3,t+(n-1)*4+10) for n,p,typ in
                     [(1,private,'personal'),(2,guild,'guild')]},qty,2000,{private,guild,direct},True)
        rights={'A':set(),'B':{'travel','place','deposit','withdraw'},'C':{'travel'}}
        def auth(actor,org,action):
            return org=='FC' and action in rights.get(actor,set())
        w=EstateWorld(draw,{p:'small' for p in [private,guild,direct]},
                      {private:'lottery',guild:'lottery',direct:'direct'},qty,stock,auth,
                      {'inside':{6601},'yard':{6686}},lambda p,a,pos:pos==(0,0,0,0),
                      lambda area,item: (area,item) in [('inside',6601),('yard',6686)])
        personal=Standing(True);fc=Standing(True,'FC',4,0,True)
        refusals=[]
        def refused(label,fn):
            try:fn()
            except (ValueError,KeyError):refusals.append(label);return
            raise AssertionError(label)
        refused('combined default is off',lambda:w.enter(1,private,'A','personal',personal,1,t))
        w.enabled=w.service.enabled=w.store.enabled=True
        try:
            w.direct('A',private,100,True,plots)
            raise AssertionError('direct bypass')
        except ValueError:pass
        w.enter(1,private,'A','personal',personal,1,t)
        w.enter(1,private,'B','personal',personal,2,t)
        refused('no host result',lambda:w.claim(1,private,'A',personal,t+3))
        draw.publish(1,1,t+3)
        refused('non-winner',lambda:w.claim(1,private,'B',personal,t+3))
        def claim():
            try:return w.claim(1,private,'A',personal,t+3)
            except ValueError:return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            result=[f.result() for f in [pool.submit(claim),pool.submit(claim)]]
        assert result.count(('personal','A'))==1 and result.count(None)==1 and qty['A']==900
        assert draw.owners[private]==w.service.estates[private].owner and private not in draw.vacant
        assert draw.settle(1,private,'B',t+3)==100 and qty['B']==1000
        groups.append('single debit, single winning title across registries, full losing refund')
        pos=(0,0,0,0)
        refused('wrong owner travel',lambda:w.travel('C',private,'yard'))
        for area,item in [('yard',6686),('inside',6601)]:
            start=stock['A'][item]
            w.travel('A',private,area)
            token='one-'+area
            refused('location/category mismatch',lambda:w.place('A',private,'bad',6601 if area=='yard' else 6686,pos))
            w.place('A',private,token,item,pos)
            assert stock['A'][item]==start-1
            refused('repeat placement',lambda:w.place('A',private,token,item,pos))
            refused('wrong owner store',lambda:w.deposit('C',private,token))
            w.deposit('A',private,token)
            refused('repeat deposit',lambda:w.deposit('A',private,token))
            assert token not in w.service.estates[private].furnishings and w.service.storage[private,area][token]==item
            refused('wrong owner withdraw',lambda:w.withdraw('C',private,token))
            w.withdraw('A',private,token)
            assert stock['A'][item]==start and token not in w.service.storage[private,area]
            refused('repeat withdrawal',lambda:w.withdraw('A',private,token))
            refused('replayed old token after transfer',lambda:w.place('A',private,token,item,pos))
        w.travel('A',private,'yard');w.travel('A',private,'outside')
        groups.append('yard and indoor stock conserved through placement, storage and withdrawal')
        w.enter(2,guild,'B','guild',fc,1,t+4);draw.publish(2,1,t+7)
        refused('changed guild at claim',lambda:w.claim(2,guild,'B',Standing(True,'other',4,0,True),t+7))
        assert w.claim(2,guild,'B',fc,t+7)==('guild','FC') and qty['B']==900
        w.travel('B',guild,'yard')
        w.place('B',guild,'yard-g',6686,pos);w.deposit('B',guild,'yard-g')
        refused('purchase or visitor role grants no inventory rights',lambda:w.withdraw('C',guild,'yard-g'))
        w.travel('C',guild,'yard');w.travel('C',guild,'inside')
        rights['C'].add('withdraw')
        refused('interior user cannot stand in another user yard',lambda:w.withdraw('C',guild,'yard-g'))
        rights['B'].remove('withdraw')
        refused('revoked right checked per call',lambda:w.withdraw('B',guild,'yard-g'))
        rights['B'].add('withdraw')
        w.withdraw('B',guild,'yard-g')
        assert stock['B'][6686]==2 and stock['C'][6686]==2
        groups.append('guild title, live per-operation authorization and separate actor positions')
        assert w.direct('C',direct,140,True,plots)==('personal','C') and qty['C']==860
        refused('occupied direct resale',lambda:w.direct('A',direct,140,True,plots))
        refused('cannot enter draw on direct plot',lambda:w.enter(1,direct,'A','personal',personal,9,t))
        assert draw.owners[direct]==w.service.estates[direct].owner and qty=={'A':900,'B':900,'C':860}
        refused('one player cannot occupy two estates',lambda:w.travel('C',direct,'yard'))
        w.travel('C',guild,'yard');w.travel('C',guild,'outside');w.travel('C',direct,'yard')
        w.place('C',direct,'yard-direct',6686,pos);w.deposit('C',direct,'yard-direct')
        w.ordinary=lambda area,item:False
        refused('withdrawal requiring special handling stays in storage',lambda:w.withdraw('C',direct,'yard-direct'))
        assert w.service.storage[direct,'yard']=={'yard-direct':6686} and stock['C'][6686]==1
        groups.append('distinct direct sale, exact quote charged once, shared vacancy ledger')
        result={'layers':[p.relative_to(H).as_posix() for p in layers],'scope':groups,'refused':refusals,
                'privateAndGuildEscrow':100,'directPrice':140,'wallets':qty,'doubleClaimApplied':1}
        (HERE/'verification.json').write_text(json.dumps(result,indent=1)+'\n',encoding='utf8')
if __name__=='__main__':run()
