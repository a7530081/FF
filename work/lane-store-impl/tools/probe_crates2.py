import sys
sys.path.insert(0,"D:/Download/remake/work/item-data")
from _lib import *
sys.stdout.reconfigure(encoding="utf-8")
crates={36635,36636}
for sheet in ("GCScripShopItem","GilShopItem","CollectablesShopRewardItem","LotteryExchangeShop","FccShop"):
    try:
        s=sub_rows(sheet)
        for rid,subs in s.items():
            for sr in subs:
                if any(v in crates for k,v in sr.items() if k!="SubRow" and isinstance(v,int)): print(sheet,rid,sr)
    except Exception as e:
        try:
            r,_=by_src(sheet,schema=False)
            for rid,v in r.items():
                if any(x in crates for x in v.values() if isinstance(x,int)): print(sheet,rid,v)
        except Exception as e2: print(sheet,"fail",e,e2)
for sheet in ("Achievement","Quest","WeeklyBingoRewardData","MobHuntReward","TreasureHuntRank","SatisfactionSupplyReward","GCSupplyDutyReward"):
    try:
        r,_=by_src(sheet,schema=False)
        for rid,v in r.items():
            if any(x in crates for x in v.values() if isinstance(x,int) and not isinstance(x,bool)): print(sheet,rid,{k:x for k,x in v.items() if x in crates})
    except Exception as e: print(sheet,"fail",e)
