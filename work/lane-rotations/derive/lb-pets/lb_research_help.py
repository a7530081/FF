"""Search in-client help/tutorial text sheets for limit gauge rules (T1). Writes _lb_help.json."""
import sys, json, os, re
sys.path.insert(0, 'D:/Download/remake/work/lane-rotations/derive/lb-pets')
from _h import sheet, R
names = sorted({re.sub(r'(_\d+)?(_tc)?\.ex[hd]$', '', f) for f in os.listdir(R) if f.endswith('.exh')})
names = [n for n in names if re.search(r'HowTo|Tutorial|Guide|Manual|Help|Tips|Hint|ContentsNote|Addon|LogMessage|Hud', n)]
hits = []
for n in names:
    try:
        rows = sheet(n).rows
    except Exception as e:
        continue
    for i, r in rows.items():
        for k, v in r.items():
            if isinstance(v, str) and ('極限槽' in v or '極限技' in v or '極限爆發' in v):
                hits.append(dict(sheet=n, row=i, col=k, text=v))
json.dump(hits, open('D:/Download/remake/work/lane-rotations/derive/lb-pets/_lb_help.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
for h in hits: print(h['sheet'], h['row'], h['col'], h['text'][:300].replace('\n', ' | '))
print(len(hits), names)
