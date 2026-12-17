"""Read-only duty catalogue. Run with -B to suppress Python bytecode."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'tools/suite'))
import audit_actions
import audit_expansions
import check_duty_strength as strength

DATA = ROOT / 'data/original-client'
DUTIES = DATA / 'duties'
read = audit_actions.read
SCOPE = (
    'Static inputs only. No runtime, playability or skill-use verdict. Null means not assessed. '
    'ARR counts ambient points only, before floor checks. HP sources simulate existing '
    'check_duty_strength reference + estimate options. Layout and reference are separate '
    'per-point inputs. Observed-rank, estimate and field fallback are not independent HP. '
    'No new models or OF_DUTY_CAST_TRIAL. Action IDs include configured auto attacks, '
    'deduplicated per CFC. No match does not imply no skills. Boss identities are candidates only. '
    'Expansion proposal observations are not placements.'
)


def finalists(doc, groups):
    d = doc['duty']
    sources = [('definition', doc['bosses'])]
    path = DUTIES / f"blk-duty-bosses/boss-{d['cfc']}.json"
    if path.is_file():
        ref = read(path)
        if (ref['cfc'], ref['territoryType']) != (d['cfc'], d['territoryType']):
            raise ValueError(path)
        sources.append(('blk-duty-bosses', ref['bosses']))
    out = []
    for origin, bosses in sources:
        for b in bosses:
            if b['role'] != 'final':
                continue
            name = b['bnpcNameId']
            bases = sorted(set(b.get('placementBaseCandidates', []))
                           | {x['bnpcBase'] for x in b.get('creditBases', [])}
                           | {x['legacyBase'] for x in b.get('legacyGroups', [])})
            matches = None if groups is None else sorted({
                g['baseId'] for g in groups if g['nameId'] == name and g['baseId'] in bases})
            out.append(dict(source=origin, nameId=name, bases=bases, ambientBases=matches))
    return out


def arr_row(a, hp, indexed):
    cfc, t = a['cfc'], a['territory']
    doc = read(DUTIES / f'cfc-{cfc}.json')
    d = doc['duty']
    if (d['cfc'], d['territoryType']) != (cfc, t) or a['hasPlacement'] != (hp is not None):
        raise ValueError(f'mismatched ARR inputs {cfc}')
    gaps = []
    groups = a['groups'] if a['hasPlacement'] else None
    bosses = finalists(doc, groups)
    if not bosses:
        gaps.append('singleFinalIdentity')
    elif len({(b['nameId'], i) for b in bosses for i in b['bases']}) != 1:
        gaps.append('uniqueFinalBase')
    if not any(b['ambientBases'] for b in bosses):
        gaps.append('finalAmbientMatch')
    points = sources = action_ids = None
    if hp is not None:
        points = sum(g['points'] for g in groups)
        sources = hp['sources']
        if (hp['cfc'], hp['territory'], hp['placements'], sum(sources.values())) != (cfc, t, points, points):
            raise ValueError(f'mismatched HP counts {cfc}')
    if not points:
        gaps.extend(['ambientPoints', 'hpCoverage', 'actionCoverage'])
    else:
        if sources['layout'] + sources['reference'] != points:
            gaps.append('independentHpIncomplete')
        action_ids = a['boundIds']
        if any(not g['boundIds'] for g in groups):
            gaps.append('configuredActionsIncomplete')
    return dict(tag='arr', cfc=cfc, name=d['tcName'], kind=d['dutyClass'], players=d['totalPlayers'],
                territory=t, bg=d['bg'], inDefaultIndex=cfc in indexed, spawnFile=a['hasPlacement'],
                finals=bosses, ambientPoints=points, hpSources=sources, configuredIds=action_ids,
                groupsWithActions=sum(bool(g['boundIds']) for g in groups) if groups else None,
                ambientGroups=len(groups) if groups is not None else None,
                staticCastMatch=a['staticMatch'] if groups else None, gaps=gaps)


def proposal_row(r):
    b = r['finalCandidate']
    gaps = ['hpCoverage', 'actionCoverage', 'finalAmbientMatch']
    if not r['spawnFile']:
        gaps.append('spawnFile')
    if not r['groups']:
        gaps.append('proposalGroups')
    if not r['mechanics']:
        gaps.append('proposalMechanics')
    if not b:
        gaps.append('singleFinalIdentity')
    elif not b['pairObserved']:
        gaps.append('finalObservation')
    return dict(**r, finals=[dict(source='e27-' + r['tag'], nameId=b['nameId'],
                                  bases=[b['baseId']], ambientBases=None)] if b else [],
                ambientPoints=None, hpSources=None, configuredIds=None, gaps=gaps)


def catalog():
    hp = strength.compare(reference=True, estimates=True, duties=True)
    if hp['options']['issues'] or hp['options']['profileMissing']:
        raise ValueError(f"invalid reference inputs {hp['options']}")
    indexed = {d['cfc'] for d in read(DUTIES / 'index.json')['duties']}
    actions = audit_actions.report()['duties']
    if {x['cfc'] for x in actions} != set(strength.ARR):
        raise ValueError('different ARR routes')
    arr = [arr_row(a, hp['zones'].get(f"encounters/{a['territory']}.json"), indexed) for a in actions]
    exp = audit_expansions.audit()
    proposals = [proposal_row(r) for r in exp['rows']]
    base = {r['cfc']: r for r in arr}
    if len({r['cfc'] for r in proposals}) != len(proposals):
        raise ValueError('duplicate proposal CFC')
    overlaps = []
    for row in proposals:
        other = base.get(row['cfc'])
        row['alsoInArr'] = other is not None
        if other:
            if any(row[k] != other[k] for k in ('territory', 'bg', 'players')):
                raise ValueError(f"conflicting shared CFC {row['cfc']}")
            overlaps.append(row['cfc'])
    return dict(scope=SCOPE, sharedCfc=sorted(overlaps), distinctCfc=len(arr)+len(proposals)-len(overlaps), arr=dict(rows=arr, duties=len(arr), hp=hp['summary'],
                finals=sum(bool(r['finals']) for r in arr),
                withActions=sum(bool(r['configuredIds']) for r in arr),
                actionIdsPerDutySum=sum(len(r['configuredIds'] or []) for r in arr)),
                proposals=dict(rows=proposals, summary=exp['summary'], total=exp['total']))


def markdown(report):
    yield '# Duty catalog'
    yield ''
    yield report['scope']
    yield ''
    yield f"Distinct CFCs {report['distinctCfc']}. Shared with ARR {report['sharedCfc']}. Tags denote source plans."
    yield ''
    yield 'HP = layout/reference/observed-rank/estimate/field. Boss = name ID / candidate base IDs. ? = unknown.'
    for section, title in [('arr', 'ARR 2.0'), ('proposals', '3.0–7.3 proposals')]:
        rows = report[section]['rows']
        yield ''
        yield f'## {title} ({len(rows)})'
        yield ''
        yield '|Tag|CFC|Duty|Party|Territory / BG|Final candidate|Spawn file|Points|HP|Configured IDs|Gaps|'
        yield '|---|---|---|---|---|---|---|---|---|---|---|'
        for r in rows:
            boss = ', '.join(f"{b['nameId']}/" + ','.join(map(str, b['bases'])) for b in r['finals'])
            hp = r['hpSources']
            values = '/'.join(str(hp[k]) for k in strength.KINDS) if hp is not None else '?'
            ids = r['configuredIds']
            cells = [r['tag'], r['cfc'], r['name'], r['players'], f"{r['territory']} / {r['bg']}",
                     boss or '?', r['spawnFile'], r['ambientPoints'], values,
                     (','.join(map(str, ids)) or 'no match') if ids is not None else '?',
                     ', '.join(r['gaps'])]
            yield '|' + '|'.join('?' if v is None else str(v).replace('|', r'\|') for v in cells) + '|'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--json', action='store_true')
    group.add_argument('--markdown', action='store_true')
    args = parser.parse_args()
    report = catalog()
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else '\n'.join(markdown(report)))
