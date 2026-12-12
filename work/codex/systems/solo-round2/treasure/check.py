from treasure import MapHunt
from native import rows,require_blocked
rank=rows("TreasureHuntRank",["ItemName","KeyItemName","MaxPartySize"],{1})
spots=rows("TreasureSpot",["Location","MapOffsetX","MapOffsetY"],{1})
level=rows("Level",["Territory","Type"],{spots[1,0]["Location"]})
assert level[4512071]=={"Territory":148,"Type":40}
bag={6688:2};s=MapHunt(True)
require_blocked(lambda:MapHunt().decipher(1,0,rank,spots,bag))
assert s.decipher(1,0,rank,spots,bag)==2001087
require_blocked(lambda:s.decipher(1,0,rank,spots,bag));assert bag[6688]==1
assert not s.dig(1) and s.dig(4512071) and not s.dig(4512071) and s.open() and not s.open()
assert not s.claim(False,True) and not s.claim(True,False) and s.claim(True,True) and not s.claim(True,True)
print("PASS rank 1 map and key item, native spot subrow and Level, single-map limit, dig and one-time claim")