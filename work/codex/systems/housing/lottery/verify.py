"""Verify TC source rows, apply the proposal privately, then exercise winner and non-winner workflows."""
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[4]/'tools/store'))
from exdio import Exh,load_page,read_col

def sources():
    board='custom/001/CmnDefHousingSignboard_00135'
    wanted={'Addon':{6425:['不再返還'],6427:['不再返還'],7046:['同時只能參加一處','無法主動取消','取回全額','50%違約金','90天內','新加入公會的30天內'],7123:['減低50%'],7125:['逾期無法領取']},
            'LogMessage':{3497:['目前 World'],3498:['不足4人'],6099:['已參加其他抽選'],6100:['未處理完畢'],6102:['所屬公會與參加抽選時不符']},
            board:{6:['申請號碼'],8:['超過上限'],9:['已抽選土地的門牌']}}
    result=[]
    for sheet,need in wanted.items():
        h=Exh(sheet)
        found=set()
        for start,_ in h.pages:
            header,file,blob,rows=load_page(sheet,start)
            digest=hashlib.sha256(blob).hexdigest()
            for row,_,_,_,body in rows:
                if row not in need:continue
                for col,(t,off) in enumerate(h.cols):
                    if t!=0:continue
                    txt=read_col(h,body,col)
                    if all(term in txt for term in need[row]):
                        found.add(row)
                        result.append(dict(sheet=sheet,page=file.name,row=row,col=col,sha256=digest,anchors=need[row]))
        assert set(need)==found
    return result

def main():
    evidence=sources()
    with TemporaryDirectory(dir=HERE) as tmp:
        subprocess.run(['git','init','-q'],cwd=tmp,check=True)
        for flags in (['--check'],[]):
            subprocess.run(['git','apply',*flags,str(HERE/'lottery.patch')],cwd=tmp,check=True)
        assert (Path(tmp)/'estate_lottery.py').read_text(encoding='utf8').splitlines()==(HERE/'lottery.py').read_text(encoding='utf8').splitlines()
        sys.path.insert(0,tmp)
        from estate_lottery import DAY,Bid,Round,Standing,Lottery
        origin=40*DAY
        x,y=(1,2,3),(2,2,3)
        def fixture(use='either',price=100):
            return Lottery({1:Round(x,price,use,origin,origin+5*DAY,origin+9*DAY),
                            2:Round(y,100,'either',origin,origin+5*DAY,origin+9*DAY)},
                           {'a':500,'b':500},1000,{x,y},enabled=True)
        assert not Lottery({}, {}, 1000, set()).enabled
        person=Standing(True)
        guild=Standing(True,'guild-7',4,origin-30*DAY,True)
        labels=[]
        def reject(label,fn):
            try:fn()
            except (ValueError,KeyError):labels.append(label);return
            raise AssertionError(label)
        l=fixture();l.enabled=False
        reject('default-off',lambda:l.enter(1,x,'a','personal',person,1,origin))
        l.enabled=True
        for label,actor,st,at in [('not open','a',person,origin-1),('no host eligibility','a',Standing(False),origin),('window closed','a',person,origin+5*DAY)]:
            reject(label,lambda:l.enter(1,x,actor,'personal',st,1,at))
        l.purse['a']=99
        reject('insufficient funds',lambda:l.enter(1,x,'a','personal',person,1,origin))
        l.purse['a']=500
        reject('wrong placard',lambda:l.enter(1,y,'a','personal',person,1,origin))
        l.enter(1,x,'a','personal',person,11,origin)
        reject('same actor different plot',lambda:l.enter(2,y,'a','personal',person,12,origin))
        reject('duplicate ticket',lambda:l.enter(1,x,'b','personal',person,11,origin))
        l.enter(1,x,'b','personal',person,12,origin)
        result=origin+5*DAY;close=origin+9*DAY
        reject('early publication',lambda:l.publish(1,11,result-1))
        reject('no self selection',lambda:l.inspect(1,x,'a',result))
        reject('unknown winning ticket',lambda:l.publish(1,13,result))
        l.publish(1,11,result);l.publish(1,11,result)
        reject('replace published result',lambda:l.publish(1,12,result))
        reject('wrong result placard',lambda:l.inspect(1,y,'a',result))
        assert l.inspect(1,x,'b',result)=='full-refund'
        reject('loser cannot claim',lambda:l.claim(1,x,'b',person,result))
        reject('winner cannot cash out',lambda:l.settle(1,x,'a',result))
        l.purse['b']=901
        reject('refund cap',lambda:l.settle(1,x,'b',result))
        assert l.purse['b']==901 and 'b' in l.pending
        l.purse['b']=900
        assert l.settle(1,x,'b',result)==100 and l.purse['b']==1000
        reject('no repeat refund',lambda:l.settle(1,x,'b',result))
        assert l.claim(1,x,'a',person,close-1)==('personal','a') and l.purse['a']==400
        reject('no repeat claim',lambda:l.claim(1,x,'a',person,close-1))
        for delay,amount in [(4*DAY,50),(90*DAY-1,50),(90*DAY,0)]:
            l=fixture();l.enter(1,x,'a','personal',person,1,origin);l.publish(1,1,result)
            reject('late claim',lambda:l.claim(1,x,'a',person,result+delay))
            assert l.settle(1,x,'a',result+delay)==amount and not l.owners and x in l.vacant
        l=fixture('guild')
        reject('tenure restriction',lambda:l.enter(1,x,'a','personal',person,1,origin))
        for label,st in [('3 members',Standing(True,'guild-7',3,0,True)),('recent join',Standing(True,'guild-7',4,origin-30*DAY+1,True)),('no guild authority',Standing(True,'guild-7',4,0,False))]:
            reject(label,lambda:l.enter(1,x,'a','guild',st,1,origin))
        l.enter(1,x,'a','guild',guild,1,origin);l.publish(1,1,result)
        reject('changed guild',lambda:l.claim(1,x,'a',Standing(True,'guild-8',4,0,True),result))
        reject('rejoined guild',lambda:l.claim(1,x,'a',Standing(True,'guild-7',4,result-1,True),result))
        assert l.claim(1,x,'a',guild,result)==('guild','guild-7')
        l=fixture(price=101);l.enter(1,x,'a','personal',person,1,origin);l.publish(1,1,result)
        reject('unknown integer rounding',lambda:l.settle(1,x,'a',close))
        assert l.purse['a']==399 and 'a' in l.pending
        l=fixture()
        def race(ticket):
            try:return l.enter(1,x,'a','personal',person,ticket,origin)
            except ValueError:return 0
        with ThreadPoolExecutor(max_workers=2) as workers:
            accepted=list(workers.map(race,[11,12]))
        assert sum(bool(t) for t in accepted)==1 and l.purse['a']==400
        out={'sourceRows':evidence,'rejections':labels,'sameActorConcurrentApplicationsAccepted':1,'result':'passed'}
        (HERE/'verification.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
if __name__=='__main__':main()
