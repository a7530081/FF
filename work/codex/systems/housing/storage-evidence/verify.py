"""Rebuild a local isolated estate fixture and replay only the evidenced storage rules."""
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
import subprocess
import sys
import json

HERE=Path(__file__).resolve().parent
def refuse(call):
    try:call()
    except ValueError:return
    raise AssertionError("unexpected acceptance")

def main():
    with TemporaryDirectory(dir=HERE) as temp:
        subprocess.run(['git','init','-q'],cwd=temp,check=True)
        for patch in (HERE.parent/'rules.patch',HERE.parent/'estate-services/estate-services.patch',HERE/'storage-rule.patch'):
            for flags in (['--check'],[]):
                subprocess.run(['git','apply',*flags,str(patch)],cwd=temp,check=True,capture_output=True)
        sys.path.insert(0,temp)
        from housing import Estate
        from estate_services import EstateService
        from native_storage import NativeStorage
        cases=[]
        for kind,limits in [('small',(200,20)),('medium',(300,30)),('large',(400,40)),('private-room',(100,0)),('apartment',(100,0))]:
            for area,limit in zip(('inside','yard'),limits):
                key=(1,kind,1);other=(2,kind,1)
                service=EstateService(enabled=True)
                estate=Estate('owner',key,area)
                service.estates[key]=estate
                store=NativeStorage(service,{key:kind})
                service.storage[other,area]={'foreign':6}
                def place(token,item=6):
                    estate.furnishings[token]=(area,item,(0,0,0))
                place('last')
                refuse(lambda:store.store('owner',key,'last'))
                store.enabled=True
                refuse(lambda:store.store('other',key,'last'))
                assert store.storage_allows_voluntary_removal('owner',key)
                if limit:
                    service.storage[key,area]={i:6 for i in range(limit-1)}
                    store.store('owner',key,'last')
                    assert len(service.storage[key,area])==limit and 'last' not in estate.furnishings
                    assert not store.storage_allows_voluntary_removal('owner',key)
                    refuse(lambda:store.store('owner',key,'last'))
                place('over')
                before=deepcopy((service.storage,estate.furnishings))
                refuse(lambda:store.store('owner',key,'over'))
                assert before==(service.storage,estate.furnishings)
                service.storage[key,area]={}
                for blocked in (6600,7989):
                    place('blocked',blocked)
                    refuse(lambda:store.store('owner',key,'blocked'))
                    assert estate.furnishings['blocked'][1]==blocked and not service.storage[key,area]
                assert service.storage[other,area]=={'foreign':6}
                cases.append([kind,area,limit])
        store.kinds.clear()
        refuse(lambda:store.store('owner',key,'over'))
        for enabled in (False,True):
            store.enabled=enabled
            for tenure in ('personal','guild','unknown'):
                for owner in (False,True):
                    for permit in (False,True):
                        expected=enabled and ((tenure=='personal' and owner) or (tenure=='guild' and permit))
                        assert store.role_allows_relocation(tenure,owner,permit)==expected
        (HERE/'verification.json').write_text(json.dumps({'capacityCases':cases,'roleCases':24,'destructiveActionsExecuted':0},indent=1)+'\n',encoding='utf8')
if __name__=='__main__':main()
