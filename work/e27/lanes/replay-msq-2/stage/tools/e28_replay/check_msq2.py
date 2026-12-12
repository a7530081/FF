"""Checker for tests/fixtures/e28-replay/msq-2 (engineering check of the data only; nothing is played).

python -I -B -X utf8 check_msq2.py --root <repo> [--fixtures DIR] [--rebuild] [--overlay DIR ...]
Exit 0 = pass. --rebuild runs build_msq2.py into a temp dir and compares byte for byte (quests whose
definition comes from an overlay that is not given are skipped).
"""
import argparse, json, os, subprocess, sys, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OPS = {'talk-issuer', 'talk', 'interact-eobj', 'handover', 'kill', 'quest-battle', 'enter-area', 'duty', 'emote',
       'range-listener', 'use-action', 'enter-territory'}
WALK = {'kill', 'quest-battle', 'duty', 'emote', 'enter-area', 'enter-territory'}


def load(p):
    with open(p, encoding='utf8') as f:
        return json.load(f)


def middle(msq):
    a = [q for q in msq['quests'] if q['patch'] == '2.0']
    lo = len(a) // 3
    return a[lo:lo + (len(a) - lo) // 2]


def check(root, fx):
    errs, warns = [], []
    msq = load(os.path.join(root, 'data/original-client/catalogue/msq.json'))
    mid = middle(msq)
    byid = {q['id']: q for q in msq['quests']}
    idx = load(os.path.join(fx, 'index.json'))
    want = [q['id'] for q in mid]
    if [q['questId'] for q in idx['quests']] != want:
        errs.append('index quest list differs from the catalogue selection')
    files = sorted(f for f in os.listdir(fx) if f[:-5].isdigit() and f.endswith('.json'))
    if [int(f[:-5]) for f in files] != sorted(want):
        errs.append('fixture files differ from the selection')
    for qid in want:
        p = os.path.join(fx, '%d.json' % qid)
        if not os.path.exists(p):
            continue
        f, c = load(p), byid[qid]
        e = lambda m: errs.append('%d: %s' % (qid, m))
        if f.get('schema') != 'e28-replay-quest/1':
            e('schema')
        for k in ('name', 'level', 'order'):
            if f.get(k) != c[k]:
                e('%s %r != catalogue %r' % (k, f.get(k), c[k]))
        if f['status'] == 'no-definition':
            warns.append('%d no definition' % qid)
            continue
        if f['prerequisites']['previous'] != c['previousQuests']:
            e('previous quests differ from the catalogue')
        if f['issuer']['npcId'] != c['issuer']['enpcResident'] or f['issuer']['name'] != c['issuer']['name']:
            e('issuer differs from the catalogue (%s %s)' % (f['issuer']['npcId'], f['issuer']['name']))
        if f['receiver']['npcId'] != c['receiver']['enpcResident'] or f['receiver']['name'] != c['receiver']['name']:
            e('receiver differs from the catalogue')
        st = f['steps']
        if not st or st[0]['seq'] != 0 or st[0]['type'] != 'accept' or st[-1]['seq'] != 255 or st[-1]['type'] != 'report':
            e('steps must run accept(0) ... report(255)')
            continue
        seqs = [s['seq'] for s in st]
        if seqs != sorted(set(seqs)):
            e('step seq not strictly increasing')
        for i, s in enumerate(st):
            exp = st[i + 1]['seq'] if i + 1 < len(st) else None
            if s['seqAfter'] != exp:
                e('seqAfter chain broken at seq %s' % s['seq'])
            if [a['n'] for a in s['actions']] != list(range(len(s['actions']))):
                e('action numbering at seq %s' % s['seq'])
            for a in s['actions']:
                if a['op'] not in OPS:
                    e('unknown op %r' % a['op'])
                if a['op'] in ('talk', 'talk-issuer', 'handover') and not a.get('npcId'):
                    e('talk without npcId at seq %s n %s' % (s['seq'], a['n']))
                if a['op'] == 'handover' and not a.get('items'):
                    e('handover without items at seq %s' % s['seq'])
                if a['op'] == 'kill' and not (a.get('name') and a.get('bnpcNameId')):
                    e('kill without BNpcName id/name at seq %s' % s['seq'])
                if a['op'] == 'emote' and not (a.get('emoteId') and a.get('target')):
                    e('emote without id or target at seq %s' % s['seq'])
            if not any(a.get('completesStep') or a['op'] in WALK for a in s['actions']) and s['seq'] not in (0, 255):
                warns.append('%d seq %s has no completing or walkable action (OPEN)' % (qid, s['seq']))
        refs = {(s['seq'], a['n']): a['op'] for s in st for a in s['actions']}
        for r in f['path']:
            if refs.get((r['seq'], r['n'])) != r['op']:
                e('path reference %r does not resolve' % r)
        if not f['path'] or f['path'][0]['op'] != 'talk-issuer':
            e('path must begin with the issuer talk')
        if f['rewards'] is None:
            e('no rewards block')
    return errs, warns


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--fixtures')
    ap.add_argument('--rebuild', action='store_true')
    ap.add_argument('--overlay', action='append', default=[])
    a = ap.parse_args()
    fx = a.fixtures or os.path.join(a.root, 'tests/fixtures/e28-replay/msq-2')
    errs, warns = check(a.root, fx)
    if a.rebuild:
        tmp = tempfile.mkdtemp(prefix='e28-msq2-')
        try:
            cmd = [sys.executable, '-I', '-B', '-X', 'utf8', os.path.join(HERE, 'build_msq2.py'), '--root', a.root, '--out', tmp]
            for o in a.overlay:
                cmd += ['--overlay', o]
            subprocess.run(cmd, check=True, capture_output=True)
            for fn in sorted(os.listdir(tmp)):
                q = load(os.path.join(tmp, fn)) if fn != 'index.json' else None
                if q and str(q.get('definitionSource', '')).startswith('overlay:'):
                    continue
                if fn == 'index.json':
                    continue
                with open(os.path.join(tmp, fn), 'rb') as x, open(os.path.join(fx, fn), 'rb') as y:
                    if x.read().replace(b'\r\n', b'\n') != y.read().replace(b'\r\n', b'\n'):
                        errs.append('%s: rebuild differs from the committed fixture' % fn)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    for w in warns:
        print('WARN', w)
    for e in errs:
        print('FAIL', e)
    print('%s: %d errors, %d warnings' % ('PASS' if not errs else 'FAIL', len(errs), len(warns)))
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
