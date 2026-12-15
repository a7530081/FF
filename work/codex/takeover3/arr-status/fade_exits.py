"""Read-only exit audit. Source order is evidence of a risk, not a client trace."""
import argparse
import collections
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SCENES = ROOT / 'data/story/scenes'
MAPS = ROOT / 'data/original-client/quests/scenes'
KNOWN = {(66728,4), (66882,3), (66882,11), (66882,14), (66883,4)}


def read(path):
    return json.loads(path.read_bytes())


def exits(steps):
    # Keep conditional paths separate. Unknown predicates may be true or false.
    # Returns are flattened in exported scripts: an unguarded return is not
    # proof that any later source line is unreachable.
    candidates = {None}
    ambiguous = False
    result = []
    for ordinal, step in enumerate(steps):
        method = step.get('method')
        at = step.get('i',ordinal)
        guard = step.get('condition')
        if method in ('FadeIn','WhiteFadeIn','FadeOut','WhiteFadeOut'):
            if not guard:
                candidates = {(at,method)}
                ambiguous = False
            else:
                candidates.add((at,method))
                ambiguous = True
        if method in ('return','CancelEventScene','Skip') or ordinal==len(steps)-1:
            dark = sorted(v[0] for v in candidates if v and v[1] in ('FadeOut','WhiteFadeOut'))
            if dark:
                result.append(dict(exit=method, at=at, fade=dark,
                                   conditional=bool(guard or ambiguous),
                                   skip=method=='Skip'))
    return result


def audit():
    tasks = read(HERE/'arr-quest-status-v3.json')['quests']
    ids = sorted({t['id'] for t in tasks if t['kind']=='main'})
    post = {t['id'] for t in read(ROOT/'work/codex/arr-post/scope.json')['quests']}
    if len(ids)!=298 or len(post)!=80 or not post.issubset(ids):
        raise ValueError('unexpected ARR route population')
    missing, unmapped, findings = [], [], []
    total = 0
    for q in ids:
        path = SCENES/f'{q}.json'
        if not path.exists():
            missing.append(q)
            continue
        src = read(path)
        if src['questId']!=q:
            raise ValueError(path)
        mapping = MAPS/f'{q}.json'
        flags = collections.defaultdict(set)
        if mapping.exists():
            doc = read(mapping)
            if doc['questId']!=q:
                raise ValueError(mapping)
            for it in doc['interactions']:
                for sc in it.get('scenes',[]):
                    flags[sc['scene']].add(sc.get('fadeOutWithoutFadeIn'))
        else:
            unmapped.append(q)
        for scene in src['scenes']:
            total+=1
            endings=exits(scene['steps'])
            if not endings:
                continue
            n=scene['scene']
            label = {frozenset([False]):'unflagged',frozenset([True]):'flagged',
                     frozenset():'no-binding'}.get(frozenset(flags[n]),'mixed')
            findings.append(dict(quest=q, scene=n, group='2.x' if q in post else '2.0',
                                 baseMap=label, exits=endings))
    observed={(v['quest'],v['scene']) for v in findings}
    if not KNOWN.issubset(observed):
        raise ValueError('review changed scene endings: '+str(KNOWN-observed))
    return dict(quests=len(ids),missingSource=missing,missingBaseMap=unmapped,scenes=total,
                counts=dict(sorted(collections.Counter(v['baseMap'] for v in findings).items())),
                risks=findings)


def check():
    def sample(*steps):
        return exits([{'method':v} if isinstance(v,str) else v for v in steps])
    assert not sample('FadeOut','WhiteFadeIn','return')
    assert not sample('Transparency','WaitForFade','return')
    assert sample('FadeIn','FadeOut','return')[0]['fade']==[1]
    assert sample('FadeOut',dict(method='FadeIn',condition='choice'),'return')[0]['conditional']
    assert [v['exit'] for v in sample('FadeOut','Skip','CancelEventScene','FadeIn','return')]==['Skip','CancelEventScene']
    assert sample('FadeOut','return','FadeIn','return')[0]['at']==1


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    check()
    report=audit()
    path=HERE/'fade-exits.json'
    if args.write:
        path.write_bytes((json.dumps(report,ensure_ascii=False,indent=1)+'\n').encode())
    elif read(path)!=report:
        raise SystemExit('stale fade audit: review source or base map changes')
    print('PASS ARR fade exit audit', {k:v for k,v in report.items() if k!='risks'})
