"""E27-eobj (WP-B B-5.2): front / host parity report for a list of trial quests that are installed together (OF_QUEST_TRIAL).

Usage: python -B work/e26/tools/check_trial_install.py <id[,id...] | S1 | S2 | S3> [--json]
Prints per quest: trial file present, closed capabilities, the switches it needs (station-trial.json), previous quests and whether each is in
playable.json or in the same list, level, issuer (name / territory / position copied from the trial file), and the TEST AID lines the owner
needs (`/say setlevel`, `/say questgrant`). Also prints the playable.json quests whose `previous` names a quest of the list (the host's
Reachable / interim skill lock may see a different chain while the list is set: decision for the owner, spec B-5 R3).
Exit 1 when a listed id has no trial file, when two trial files claim the same quest id, or when an id is a deferred set member (S3).
Reads only project files; writes nothing.
"""
import glob
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
Q = os.path.join(ROOT, 'data', 'original-client', 'quests')


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def trial_files():
    """questId -> [file names] over trial/*.json (scene maps under trial/scenes are not quest objects)."""
    out = {}
    for p in sorted(glob.glob(os.path.join(Q, 'trial', '*.json'))):
        try:
            q = load(p)
        except (OSError, ValueError):
            out.setdefault(None, []).append(os.path.basename(p))
            continue
        out.setdefault(q.get('questId') if isinstance(q, dict) else None, []).append(os.path.basename(p))
    return out


def resolve_ids(arg, stations):
    sets = stations.get('installSets') or {}
    if arg in sets:
        return [int(x) for x in sets[arg]['questTrial'].split(',')], arg
    return [int(x) for x in arg.split(',') if x.strip().isdigit()], None


def report(ids, set_name=None):
    stations = load(os.path.join(Q, 'station-trial.json'))
    listed = {q['questId']: q for q in load(os.path.join(Q, 'playable.json'))['quests']}
    entries = {q['questId']: q for q in stations['quests']}
    deferred = {i for s in (stations.get('installSets') or {}).values() if not s.get('status', '').startswith('installable') for i in s['quests']}
    files = trial_files()
    problems, rows, switches = [], [], set()
    for qid in ids:
        names = files.get(qid) or []
        if len(names) > 1:
            problems.append('%d: %d trial files claim it (%s)' % (qid, len(names), ', '.join(names)))
        if qid in deferred:
            problems.append('%d: deferred set member (no data yet, spec B-7); do not install' % qid)
        if not names:
            problems.append('%d: no trial file data/original-client/quests/trial/%d.json' % (qid, qid))
            rows.append(dict(questId=qid, trialFile=False))
            continue
        q = load(os.path.join(Q, 'trial', names[0]))
        e = entries.get(qid) or {}
        need = list(e.get('switches') or [])
        switches.update(need)
        prev = q['requirements']['previous']
        aids = ['/say setlevel %d' % q['level']] + ['/say questgrant %d' % p for p in prev if p not in ids]
        rows.append(dict(questId=qid, name=q['name'], trialFile=True, level=q['level'], capabilities=q.get('capabilities') or [],
                         closed=e.get('closed'), switches=need, allowListed=bool(e),
                         previous=[dict(questId=p, inPlayable=p in listed, inThisList=p in ids) for p in prev],
                         issuer=dict(enpcBaseId=q['issuer']['enpcBaseId'], name=q['issuer']['name'], territoryId=q['issuer'].get('territoryId'),
                                     position=q['issuer'].get('position')),
                         aids=aids))
    downstream = sorted((p['questId'], p['name'], [x for x in p['requirements']['previous'] if x in ids]) for p in listed.values()
                        if any(x in ids for x in p['requirements']['previous']))
    return dict(ids=ids, set=set_name, questTrial=','.join(map(str, ids)), quests=rows, switchesNeeded=sorted(switches),
                downstreamPlayable=[dict(questId=a, name=b, previousInList=c) for a, b, c in downstream], problems=problems)


def text(r):
    out = ['trial install check %s (OF_QUEST_TRIAL=%s); engineering data only, nothing was run in the client' % (r['set'] or 'list', r['questTrial'])]
    for q in r['quests']:
        if not q['trialFile']:
            out.append('  %d: NO TRIAL FILE' % q['questId'])
            continue
        out.append('  %d %s Lv%d: trial file yes; capabilities %s; closed %s; switches %s%s' % (
            q['questId'], q['name'], q['level'], q['capabilities'], q['closed'], q['switches'] or '-', '' if q['allowListed'] else '; NOT on the station allow-list'))
        out.append('     previous %s' % ', '.join('%d (%s)' % (p['questId'], 'playable.json' if p['inPlayable'] else 'this list' if p['inThisList'] else 'neither: questgrant')
                                             for p in q['previous']) or '     previous none')
        i = q['issuer']
        out.append('     issuer %d %s territory %s position %s; aids: %s' % (i['enpcBaseId'], i['name'], i['territoryId'], i['position'], '; '.join(q['aids'])))
    out.append('  switches on both sides as listed in station-trial.json installSets; front needs %s' % (['OF_SCENES_NEW=1'] + r['switchesNeeded']))
    out.append('  playable.json quests whose previous is in this list (Reachable may differ while the list is set): %s'
               % (['%d %s <- %s' % (d['questId'], d['name'], d['previousInList']) for d in r['downstreamPlayable']] or 'none'))
    out += ['  PROBLEM %s' % p for p in r['problems']] or ['  no problem']
    return '\n'.join(out)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        print(__doc__)
        sys.exit(2)
    ids, name = resolve_ids(args[0], load(os.path.join(Q, 'station-trial.json')))
    r = report(ids, name)
    print(json.dumps(r, ensure_ascii=False, indent=1) if '--json' in sys.argv else text(r))
    sys.exit(1 if r['problems'] else 0)
