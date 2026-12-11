import sys,json,re
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel as L
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
az=L.read_sheet(R,'AozAction',None); at=L.read_sheet(R,'AozActionTransient',None)
pn=L.read_sheet(R,'PlaceName',None,source_columns={0}).rows
gen={a['id']:a for a in json.load(open('data/jobs/generated/blu/actions.json',encoding='utf-8'))['actions']}
def dec(hexs):
    b=bytes.fromhex(hexs)
    # replace line-break payload 02 10 01 03 with \n, strip other payloads
    b=b.replace(bytes.fromhex('02100103'),b'\n')
    b=re.sub(rb'\x02[^\x03]*\x03',b'',b)
    return b.decode('utf-8','replace')
out=[]
for k in sorted(az.rows):
    a=az.rows[k]
    if not a['Column0']: continue
    t=at.rows[k]; g=gen.get(a['Column0'])
    out.append({'aozRow':k,'actionId':a['Column0'],'stars':a['Column1'],'name':g['name'] if g else None,
      'stats':dec(t['Column0RawHex']),'flavour':dec(t['Column1RawHex']),'image':t['Column2'],
      'col3':t['Column3'],'col4':t['Column4'],'col5':t['Column5'],'locationName':pn.get(t['Column5'],{}).get('Column0') if t['Column5'] else None,
      'number':t['Column6'],'col7':t['Column7'],'flags':[c for c in range(8,20) if t[f'Column{c}']],'col20plus':{c:t.get(f'Column{c}') for c in t if c.startswith('Column') and c[6:].isdigit() and int(c[6:])>=20 and t[c]}})
json.dump(out,open('work/lane-blu/base.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
for o in sorted(out,key=lambda o:o['number']): print(o['number'],o['actionId'],o['name'],o['stars'],o['col3'],o['col4'],o['col5'],o['locationName'],o['col7'],o['flags'],o['col20plus'],'|',o['stats'].replace('\n',' / '))
