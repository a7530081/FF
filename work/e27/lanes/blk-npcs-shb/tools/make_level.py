"""Level sheet (TC) projection used by build_npcs_world: [id,x,y,z,yaw,radius,type,object,territory,map,eventId]. Read-only sheet, scratch output.
Usage: make_level.py <scratch_root>"""
import sys, json, collections
from pathlib import Path
SCR = Path(sys.argv[1])
sys.path.insert(0, 'D:/Download/remake/work/lane-world-data/tools/npcs')
import _sheets as S
S.SRC = Path('D:/Download/remake/tools/territory/npcs/schemas_src')
S.EXPANDED = SCR / 'schemas_expanded'
lv = S.read('Level').rows
out = [[k, r['X'], r['Y'], r['Z'], r['Yaw'], r['Radius'], r['Type'], r['Object'], r['Territory'], r.get('Map'), r.get('EventId') if 'EventId' in r else None] for k, r in lv.items()]
json.dump(out, open(SCR / 'level.json', 'w'))
print(len(out), collections.Counter(r['Type'] for r in lv.values()).most_common(6))
