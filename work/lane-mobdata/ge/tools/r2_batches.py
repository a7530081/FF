import json,sys
sys.stdout.reconfigure(encoding='utf-8')
m=json.load(open('coverage.json',encoding='utf8'))['overlapNotFetched']
re12=['Syrphid Cloud','Trickster Imp','Wild Jackal','Giant Tortoise','Mossless Goobbue','Arbor Buzzard','Magicked Bones','Wild Dodo','Goblin Hunter','Firefly','Ochu','Tree Slug']
allq=m+re12
for i in range(0,len(allq),20):
    print(i//20+1, json.dumps(allq[i:i+20],ensure_ascii=False))
