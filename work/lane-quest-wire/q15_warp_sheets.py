# Dump Warp / WarpCondition / ChocoboTaxi / ChocoboTaxiStand sheet column shapes and sample rows (read-only EXD).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'job_audit'))
from _q import save
import local_excel as le
out = []
for name in ('Warp', 'WarpCondition', 'ChocoboTaxi', 'ChocoboTaxiStand'):
    try:
        rows = le.read_sheet(le.Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd"), name).rows
    except Exception as e:
        out.append(f'{name}: ERROR {e}'); continue
    items = list(rows.items()) if isinstance(rows, dict) else list(enumerate(rows))
    out.append(f'== {name}: {len(items)} rows')
    for k, v in items[:4] + [x for x in items if '飛空' in str(x[1]) or '船' in str(x[1])][:8]:
        out.append(f'{k}: {v}')
save('q15_warp_sheets.txt', '\n'.join(out) + '\n'); print('\n'.join(out)[:6000])
