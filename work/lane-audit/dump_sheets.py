# Read-only: dump the player-facing TC sheets used by the coverage audit into work/lane-audit/sheets/*.json.
import sys, json
from pathlib import Path
sys.path.insert(0, r'D:/Download/remake/tools/job_audit')
from local_excel import read_sheet

EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
SCHEMA = Path(r'D:/Download/remake/work/world-evidence-pack/v2/research_completion/combat_stats/repositories/xivdev__EXDSchema/source')
OUT = Path(__file__).parent / 'sheets'
OUT.mkdir(exist_ok=True)
NAMES = ['MainCommand', 'MainCommandCategory', 'GeneralAction', 'Emote', 'EmoteCategory', 'TextCommand', 'HowTo', 'HowToCategory',
         'ActionCategory', 'ClassJob', 'Mount', 'BuddyAction', 'PetAction', 'CompanyAction', 'ContentType', 'ContentFinderCondition', 'DawnContent']
summary = {}
for n in NAMES:
    try:
        try:
            sh = read_sheet(EXD, n, SCHEMA)
            how = 'schema'
        except Exception as e:
            sh = read_sheet(EXD, n, None)
            how = 'no-schema (%s)' % e
        rows = {}
        for rid, v in sh.rows.items():
            rows[rid] = {k: val for k, val in v.items() if not k.endswith('RawHex')}
        (OUT / (n + '.json')).write_text(json.dumps(dict(sheet=n, how=how, columns=[c['name'] for c in sh.columns], sources=sh.sources, rows=rows),
                                                    ensure_ascii=False, indent=0), 'utf-8')
        summary[n] = dict(rows=len(rows), how=how)
    except Exception as e:
        summary[n] = dict(error=repr(e))
print(json.dumps(summary, ensure_ascii=False, indent=1))
