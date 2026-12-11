import sys,json,collections
sys.path.insert(0,'D:/Download/remake/work/lane-world-data/tools/npcs')
import _sheets as S
S.SRC=__import__('pathlib').Path('D:/Download/remake/work/lane-world-data/tools/npcs/schemas_src')
S.EXPANDED=__import__('pathlib').Path('D:/Download/remake/work/lane-world-data/build/schemas_expanded')
lv=S.read('Level').rows
print(len(lv), list(lv.items())[0])
print(S.SHEET_STATUS)
out=[]
for k,r in lv.items():
    out.append([k,r['X'],r['Y'],r['Z'],r['Yaw'],r['Radius'],r['Type'],r['Object'],r['Territory'],r.get('Map'),r.get('EventId') if 'EventId' in r else None])
json.dump(out,open('D:/Download/remake/work/lane-world-data/build/level.json','w'))
print(collections.Counter(r['Type'] for r in lv.values()))
