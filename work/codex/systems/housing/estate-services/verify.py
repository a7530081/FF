"""Apply both unpublished proposals in a temporary directory and check transactions in memory."""
import json,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
catalog=json.loads((HERE/"catalog.json").read_bytes())
plots={(r["group"],r["slot"]):r for r in catalog["plots"]}
staff={v for r in catalog["staff"] for v in (r["male"],r["female"]) if v}
source=(HERE/"estate_services.py").read_text(encoding="utf8").splitlines()
patch=HERE/"estate-services.patch"
patch.write_text("diff --git a/estate_services.py b/estate_services.py\nnew file mode 100644\n--- /dev/null\n+++ b/estate_services.py\n@@ -0,0 +1,%d @@\n"%len(source)+"".join("+"+line+"\n" for line in source),encoding="utf8",newline="\n")
def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError("expected rejection")
with tempfile.TemporaryDirectory(dir=HERE) as tmp:
    for file in (HERE.parent/"rules.patch",patch):
        subprocess.run(["git","apply","--no-index",file],cwd=tmp,check=True,env=__import__("os").environ|{"GIT_CEILING_DIRECTORIES":str(HERE)})
    sys.path.insert(0,tmp)
    from estate_services import EstateService
    svc=EstateService()
    actor="fixture";parcel=next(iter(plots));plot=(1,*parcel);other_ward=(2,*parcel);available={plot,other_ward};price=plots[parcel]["initialPrice"]
    purse={actor:price}
    buy=lambda:svc.purchase(actor,plot,price,purse,plots,True,available)
    reject(buy);svc.enabled=True
    reject(lambda:svc.purchase(actor,plot,price+1,purse,plots,True,available))
    estate=buy();reject(buy);assert purse[actor]==0 and available=={other_ward}
    purse["other"]=price
    assert svc.purchase("other",other_ward,price,purse,plots,True,available).owner=="other" and not available
    estate.travel(actor,"yard")
    sample=json.loads((HERE.parent/"sample.json").read_bytes())
    item=sample["HousingYardObject"]["first"][0]["item"]
    inv={item:1};estate.place(actor,1,item,(0,0,0,0),inv,{"yard":{item}},lambda *args:True)
    reject(lambda:svc.store(actor,plot,1,0))
    svc.store(actor,plot,1,1);reject(lambda:svc.store(actor,plot,1,1))
    estate.travel(actor,"inside");reject(lambda:svc.withdraw(actor,plot,1,inv))
    estate.travel(actor,"yard");reject(lambda:svc.withdraw("visitor",plot,1,inv))
    svc.withdraw(actor,plot,1,inv);reject(lambda:svc.withdraw(actor,plot,1,inv));assert inv[item]==1
    base=min(staff)
    hire=lambda:svc.assign_attendant(actor,plot,1,{1},base,staff,True)
    hire();reject(hire)
    reject(lambda:svc.assign_attendant(actor,plot,2,{2},-1,staff,True))
    assert len(svc.attendants)==1
    poses={int(k) for k in catalog["retainerPoses"]}
    station=lambda:svc.station_retainer(actor,plot,2,{2},7,{7:actor},min(poses),poses)
    station();reject(station)
    reject(lambda:svc.dismiss_retainer("visitor",plot,2,7))
    svc.dismiss_retainer(actor,plot,2,7);reject(lambda:svc.dismiss_retainer(actor,plot,2,7))
print("PASS purchase, retry, funds, travel, yard, capacity, ownership, storage, withdrawal and attendant guards")
