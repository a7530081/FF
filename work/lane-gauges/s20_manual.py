# JobHudManual (81 rows) resolved: Column0 id (Column5: 1 Action, 2 Trait, 3 ?), Column1/Column6 secondary id/kind,
# Column2 Guide row, Column3 hud id. -> jobhudmanual.json
import sys, os, json; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _sheets import *
sys.stdout.reconfigure(encoding='utf-8')
M, AC, TR = sheet('JobHudManual', False), sheet('Action'), sheet('Trait')
P = sheet('JobHudManualPriority', False)
def res(kind, i):
    if not i: return None
    if kind == 1:
        r = AC.rows.get(i); return r and dict(kind='Action', id=i, name=r['Name'], classJob=r['ClassJob'], level=r['ClassJobLevel'], unlockLink=r['UnlockLink'])
    if kind == 2:
        r = TR.rows.get(i); return r and dict(kind='Trait', id=i, name=r['Name'], classJob=r['ClassJob'], level=r['Level'], quest=r['Quest'])
    return dict(kind=f'kind{kind}', id=i)
out = {}
for rid, r in M.rows.items():
    if not rid: continue
    out[rid] = dict(primary=res(r['Column5'], r['Column0']), secondary=res(r['Column6'], r['Column1']), guide=r['Column2'], hud=r['Column3'],
                    raw=[r[f'Column{k}'] for k in range(7)])
pri = {rid: [r[f'Column{k}'] for k in range(8) if r[f'Column{k}']] for rid, r in P.rows.items() if rid}
json.dump(dict(rows=out, priority=pri), open(os.path.join(LG,'jobhudmanual.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
for rid, v in out.items():
    p = v['primary'] or {}; s = v['secondary'] or {}
    print(rid, 'hud', v['hud'], 'guide', v['guide'], p.get('kind'), p.get('id'), p.get('name'), 'cj', p.get('classJob'), 'lv', p.get('level'), 'q/link', p.get('quest', p.get('unlockLink')), '|', s.get('kind'), s.get('id'), s.get('name'))
print(pri)
