import json, shutil, sys, importlib.util
from pathlib import Path
src = Path('applied/data/original-client/quests/e27-gap-data-2')
spec = importlib.util.spec_from_file_location('chk', src / 'check_gap_data_2.py'); chk = importlib.util.module_from_spec(spec); spec.loader.exec_module(chk)
repo = 'D:/Download/remake'
sheets = chk.Sheets(repo)
def run(name, mut):
    d = Path('neg') / name
    if d.exists(): shutil.rmtree(d)
    shutil.copytree(src, d)
    mut(d)
    errs, _ = chk.check(d, repo, sheets=sheets)
    print('%-28s %s %s' % (name, 'CAUGHT' if errs else 'MISSED', errs[:2]))
def edit(f, fn):
    def m(d):
        p = d / f; doc = json.loads(p.read_text(encoding='utf-8')); fn(doc); p.write_text(json.dumps(doc, ensure_ascii=False), encoding='utf-8')
    return m
def st(doc, seq): return next(s for s in doc['definition']['steps'] if s['seq'] == seq)
run('baseline', lambda d: None)
run('name', edit('65697.json', lambda x: x.update(name='X')))
run('qb-scene', edit('65697.json', lambda x: st(x, 3)['interactions'][0].update(headScene=6, playPlan=[dict(scene=6, playAfter=None, when=None)])))
run('wrong-listener', edit('66005.json', lambda x: st(x, 4)['interactions'][0].update(actorId=1002648)))
run('bnpcname', edit('65959.json', lambda x: x['killBinding'].update(bnpcNameId=112)))
run('gate-left', edit('66751.json', lambda x: x['definition']['gates'].append(chk.RESOLVED_GATE[66751])))
run('eobj-instance', edit('66751.json', lambda x: x['definition']['receiver'].update(instanceId=1)))
run('intro-counter', edit('65645.json', lambda x: x['introTourRow']['guild'].update(counter='UI8BH')))
run('scene90-back', edit('66260.json', lambda x: st(x, 3)['interactions'].append(dict(actorId=2000983, headScene=90, playPlan=[dict(scene=90)]))))
run('open-with-file', lambda d: (d / '65887.json').write_text(json.dumps(dict(definition=dict(questId=65887))), encoding='utf-8'))
run('not-closed', edit('66260.json', lambda x: x.update(closed=False)))
