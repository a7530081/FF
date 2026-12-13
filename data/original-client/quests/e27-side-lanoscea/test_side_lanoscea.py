"""Negative mutations for check_side_lanoscea.py: each mutation must make the checker report an error; the clean copy must pass.
Usage: python -I -B -X utf8 test_side_lanoscea.py --defs <this folder> --repo-root <repo>   (copies to a temp dir; writes nothing else)"""
import argparse, copy, json, shutil, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_side_lanoscea as C


def run(defs, repo):
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = C.main(['--defs', str(defs), '--repo-root', str(repo), '--json'])
    return rc, json.loads(buf.getvalue())['errors']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--defs', required=True)
    ap.add_argument('--repo-root', required=True)
    a = ap.parse_args()
    src = Path(a.defs)
    reg = json.loads((src / 'register.json').read_text(encoding='utf-8'))
    rid = reg['proposedRegister'][0]['questId']
    hand = next((e['questId'] for e in reg['proposedRegister'] if e['capabilities']), rid)
    cid = reg['closed'][0]['questId']
    kill = None
    for e in reg['proposedRegister']:
        d = json.loads((src / ('%d.json' % e['questId'])).read_text(encoding='utf-8'))
        if any(k.get('name') for s in d['steps'] for k in s.get('kills', [])):
            kill = e['questId']; break
    withitems = next((e['questId'] for e in reg['proposedRegister'] + reg['conditional'] if e['reward']['items']), rid)

    def edit_file(qid, fn):
        def m(root):
            p = root / ('%d.json' % qid)
            d = json.loads(p.read_text(encoding='utf-8')); fn(d); p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        return m

    def edit_reg(fn):
        def m(root):
            p = root / 'register.json'
            d = json.loads(p.read_text(encoding='utf-8')); fn(d); p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        return m

    def kill_name(d):
        for s in d['steps']:
            for k in s.get('kills', []):
                if k.get('name'):
                    k['name'] += 'X'; return

    def item_name(d):
        for it in d['e27SideLanoscea']['rewardsSheet']['items']:
            it['name'] += 'X'; return

    muts = {
        'active-register': edit_reg(lambda d: d['register'].append(d['proposedRegister'][0])),
        'capability-drift': edit_reg(lambda d: d['servedCapabilities'].pop()),
        'candidate-growth': edit_reg(lambda d: d['proposedRegister'].append(d['conditional'][0])),
        'name': edit_file(rid, lambda d: d.update(name=d['name'] + 'X')),
        'level': edit_file(rid, lambda d: d.update(level=d['level'] + 1)),
        'gil': edit_file(rid, lambda d: d['e27SideLanoscea']['rewardsSheet'].update(gil=d['e27SideLanoscea']['rewardsSheet']['gil'] + 1)),
        'expFactor': edit_file(rid, lambda d: d['e27SideLanoscea']['rewardsSheet'].update(expFactor=d['e27SideLanoscea']['rewardsSheet']['expFactor'] + 25)),
        'expOriginal': edit_file(rid, lambda d: d['e27SideLanoscea']['rewardsSheet'].update(expOriginal=1)),
        'item-name': edit_file(withitems, item_name),
        'kill-name': edit_file(kill, kill_name) if kill else edit_file(rid, lambda d: d.update(nativeId='X')),
        'nativeId': edit_file(rid, lambda d: d.update(nativeId='SubXXX')),
        'placeName': edit_file(rid, lambda d: d['e27SideLanoscea']['hub'].update(placeName='無此地')),
        'hub-territory': edit_file(rid, lambda d: d['e27SideLanoscea']['hub'].update(territoryId=1)),
        'issuer-name': edit_file(rid, lambda d: d['issuer'].update(name='無名')),
        'register-gets-blocker': edit_file(rid, lambda d: d['e27SideLanoscea']['blockers'].append(dict(code='X', text='x', label='x'))),
        'register-gets-gate': edit_file(rid, lambda d: d.update(gates=['x'])),
        'register-unserved-cap': edit_file(rid, lambda d: d.update(capabilities=d['capabilities'] + ['unsupported-test-only'])),
        'status-flip': edit_file(rid, lambda d: d['e27SideLanoscea'].update(status='closed')),
        'closed-without-blockers': edit_file(cid, lambda d: (d['e27SideLanoscea'].update(blockers=[]), d.update(gates=[]))),
        'previous-where': edit_file(next((e['questId'] for e in reg['proposedRegister'] if e['previous']), rid), lambda d: [p.update(where='this-lane') for p in d['e27SideLanoscea']['previous']]),
        'scene-map-path': edit_file(rid, lambda d: d.update(sceneMapFile='scenes/%d.json' % rid)),
        'scene-map-missing': lambda root: (root / 'scenes' / ('%d.json' % rid)).unlink(),
        'file-missing': lambda root: (root / ('%d.json' % rid)).unlink(),
        'extra-file': lambda root: (root / '99999.json').write_text('{}', encoding='utf-8'),
        'double-listed': edit_reg(lambda d: d['closed'].append(copy.deepcopy(d['proposedRegister'][0]))),
        'count': edit_reg(lambda d: d['counts'].update(proposedRegister=d['counts']['proposedRegister'] + 1)),
        'crosslane-with-file': edit_reg(lambda d: d['crossLane'].append(dict(questId=rid, name='x', lanes=['x']))),
        'hubs-partition': edit_reg(lambda d: d['hubs'][next(iter(d['hubs']))]['ids'].pop()),
        'previous-list': edit_file(next((e['questId'] for e in reg['proposedRegister'] if e['previous']), rid), lambda d: d['e27SideLanoscea']['previous'].pop()),
    }
    bad = []
    with tempfile.TemporaryDirectory() as t:
        clean = Path(t) / 'clean'
        shutil.copytree(src, clean, ignore=shutil.ignore_patterns('__pycache__'))
        rc, errs = run(clean, a.repo_root)
        print('clean:', 'ok' if rc == 0 else 'FAIL %s' % errs[:3])
        if rc != 0:
            bad.append('clean')
        for name, m in muts.items():
            w = Path(t) / name
            shutil.copytree(src, w, ignore=shutil.ignore_patterns('__pycache__'))
            m(w)
            rc, errs = run(w, a.repo_root)
            print('%-26s %s' % (name, 'detected (%d errors)' % len(errs) if rc else 'NOT DETECTED'))
            if not rc:
                bad.append(name)
            shutil.rmtree(w)
    print('mutations %d, undetected %d' % (len(muts), len(bad) - ('clean' in bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
