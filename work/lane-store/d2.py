import sys,json
sys.path.insert(0,"D:/Download/remake/work/item-data")
from _lib import *
sys.stdout.reconfigure(encoding="utf-8")
cat,_=by_src("FittingShopCategory")
for k,v in cat.items(): print(k,v)
sh,_=by_src("FittingShop")
print(sh)
sets,_=by_src("FittingShopItemSet")
n=0
for k,v in list(sets.items())[:6]+list(sets.items())[-6:]: print(k,v)
mm,_=by_src("MirageStoreSetItem")
print(list(mm.items())[:6])
