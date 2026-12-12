"""Checker for the E28 lane xdef-hw-3 quest definitions (Heavensward main story slice 3, 34 quests).
Usage: python -I -B -X utf8 check.py [repo root [definitions folder]]   exit 0 = no problem.
Always checked (stdlib only): file set and register, scene accounting (every scene of data/story/scenes/<id>.json is in exactly one place: accept, a step,
turn-in, quest-battle entry or unassignedScenes with a datum), basis on every assigned scene, capability vocabulary, closedCapabilities = capabilities - served,
kill binding vocabulary, complete/open consistency.
Optional (reported as skipped when the input is absent): TC sheets (names, levels, previous quests, order), data/original-client/npcs tables of the
blk-npcs-hw lane (placement cross-check), data/story scene files."""
import json
import os
import sys

LANE = 'e28-xdef-hw-3'
SERVED = {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene'}
CAPS = {'say-phrase', 'quest-var-sync', 'cutscene', 'eobj-interact', 'event-enemies', 'instance-duty', 'quest-battle', 'emote', 'hand-over', 'scene-zone-move', 'guild-join', 'attune', 'use-action', 'event-npc'}
STEP_TYPES = {'deliver-item', 'accept', 'talk', 'report', 'kill', 'interact-eobj', 'investigate', 'wait-at-location', 'enter-area', 'use-emote', 'instance-entry', 'instance-result',
              'quest-battle', 'quest-battle-result', 'unknown'}
BIND = {'bound-script', 'candidate', 'unbound'}
CONF = {'structure', 'speaker-join', 'scene-map-inferred-order', 'inferred-elimination', 'inferred-structure'}
SLICE = [67182, 67183, 67184, 67185, 67186, 67187, 67188, 67189, 67190, 67191, 67192, 67193, 67194, 67195, 67196, 67197, 67198, 67199, 67200, 67201, 67202, 67203, 67204, 67205,
         67692, 67693, 67694, 67695, 67696, 67697, 67698, 67699, 67767, 67768]


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def run(root, folder=None):
    folder = folder or os.path.join(root, 'data', 'original-client', 'quests', LANE)
    problems, info = [], []
    bad = problems.append
    reg_p = os.path.join(folder, 'register.json')
    if not os.path.isfile(reg_p):
        return ['missing register.json'], info
    reg = load(reg_p)
    if reg.get('schema') != 'e28-xdef-register/1' or reg.get('registered') is not False or reg.get('enabled') is not False:
        bad('register must be inert (schema e28-xdef-register/1, registered=false, enabled=false)')
    if reg['slice']['ids'] != SLICE:
        bad('register slice ids differ from the 34 expected ids')
    defs = {}
    for q in SLICE:
        p = os.path.join(folder, '%d.json' % q)
        if not os.path.isfile(p):
            bad('missing %d.json' % q)
            continue
        defs[q] = load(p)
    extra = sorted(f for f in os.listdir(folder) if f.endswith('.json') and f != 'register.json' and int(f[:-5]) not in SLICE) if os.path.isdir(folder) else []
    if extra:
        bad('unexpected files %s' % extra)
    # optional inputs
    story = os.path.join(root, 'data', 'story', 'scenes')
    have_story = os.path.isdir(story)
    if not have_story:
        info.append('skipped: data/story/scenes absent (scene accounting against the script)')
    sheets = None
    try:
        sys.path.insert(0, os.path.join(root, 'tools', 'story'))
        import _msq_schema as sh
        from pathlib import Path
        exd = Path(os.path.dirname(os.path.abspath(root))) / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'
        if (exd / 'Quest.exh').is_file():
            sh.MISSING_PAGES.clear()
            sheets = dict(enpc=sh.read(exd, 'ENpcResident', want={'Column0'}), bn=sh.read(exd, 'BNpcName', want={'Column0'}))
    except Exception as e:  # sheets are optional
        info.append('skipped: TC sheets (%s)' % type(e).__name__)
    if sheets is None:
        info.append('skipped: TC sheet name checks')
    tables = {}

    def table(t):
        if t not in tables:
            p = os.path.join(root, 'data', 'original-client', 'npcs', '%d.json' % t)
            tables[t] = load(p) if os.path.isfile(p) else None
        return tables[t]

    cross, cross_skipped = 0, 0
    for q, d in defs.items():
        w = lambda m: bad('%d: %s' % (q, m))
        if d.get('schema') != 'e28-xdef-quest/1' or d['questId'] != q:
            w('schema or questId')
        caps = set(d['capabilities'])
        if not caps <= CAPS:
            w('unknown capability %s' % sorted(caps - CAPS))
        if sorted(caps - set(reg['servedCapabilities'])) != d['closedCapabilities']:
            w('closedCapabilities != capabilities - served')
        if d['questBattles'] and 'quest-battle' not in caps:
            w('quest battle listed but capability quest-battle missing')
        if d['instanceContent'] and 'instance-duty' not in caps:
            w('instance content listed but capability instance-duty missing')
        if d['cutscenes'] and 'cutscene' not in caps:
            w('cutscenes declared but capability cutscene missing')
        if d['definitionComplete'] != (not d['open']):
            w('definitionComplete != (open is empty)')
        if d['definitionComplete'] and d['sceneDispatch']['status'] != 'determined':
            w('definitionComplete with dispatch %s (only determined may be complete)' % d['sceneDispatch']['status'])
        if d['sceneDispatch']['status'] != 'determined' and not any(o.startswith('scene dispatch not determined') for o in d['open']):
            w('dispatch not determined but not listed in open')

        seqs = [s['seq'] for s in d['steps']]
        if seqs[0] != 0 or d['steps'][0]['type'] != 'accept' or len(set(seqs)) != len(seqs):
            w('step sequence malformed %s' % seqs)
        if seqs[-1] != 255 and 255 in seqs:
            w('seq 255 must be last')
        for s in d['steps']:
            if s['type'] not in STEP_TYPES:
                w('step %s unknown type %s' % (s['seq'], s['type']))
            for t in s['targetEnpc']:
                if not t.get('enpcBaseId') or not t.get('name') or not t.get('levelRow'):
                    w('step %s ENpc target without id/name/levelRow' % s['seq'])
                if sheets and sheets['enpc'].get(t['enpcBaseId'], {}).get('Column0') != t['name']:
                    w('ENpc %s name %r is not the ENpcResident sheet name' % (t['enpcBaseId'], t['name']))
                if t.get('exactInstance') is True:
                    tb = table(t['territoryId'])
                    if tb is None:
                        cross_skipped += 1
                    else:
                        cross += 1
                        if t.get('levelRowKind') == 'area':
                            ok = bool(t.get('tableRows')) and all(any(n['enpcBaseId'] == t['enpcBaseId'] and n['instanceId'] == r['instanceId'] for n in tb['npcs']) for r in t['tableRows'])
                        else:
                            ok = any(n['enpcBaseId'] == t['enpcBaseId'] and n['instanceId'] == t['levelRow'] for n in tb['npcs'])
                        if not ok:
                            w('ENpc %s (%s) claims an exact table row that the NPC table does not have' % (t['name'], t['levelRow']))
            for t in s['targetEobj']:
                if t.get('exactInstance') is True:
                    tb = table(t['territoryId'])
                    if tb is not None and not any(e['eobjBaseId'] == t['eobjId'] and e['instanceId'] == t['levelRow'] for e in tb.get('eobjs', [])):
                        w('EObj %s (%s) claims an exact table row that the NPC table does not have' % (t['eobjId'], t['levelRow']))
            for k in s['kills']:
                b = k.get('binding') or {}
                if b.get('status') not in BIND:
                    w('kill %s: binding status %r' % (k.get('slot'), b.get('status')))
                if b.get('status') == 'bound-script':
                    if not b.get('bnpcNameId') or not b.get('name') or b.get('nameplateCheck') != 'OPEN' or 'GetBattleNpcNameId' not in b.get('rule', ''):
                        w('kill %s: bound without NameId, name, script rule or nameplateCheck OPEN' % k.get('slot'))
                    if sheets and sheets['bn'].get(b['bnpcNameId'], {}).get('Column0') != b['name']:
                        w('kill %s: name %r is not BNpcName %s' % (k.get('slot'), b['name'], b['bnpcNameId']))
                elif b.get('bnpcNameId'):
                    w('kill %s: NameId present on a non-bound binding' % k.get('slot'))
                if b.get('status') != 'bound-script' and not any('BNpcName not bound' in o and str(k.get('slot')) in o for o in d['open']):
                    w('kill %s: unbound but not listed in open' % k.get('slot'))
            for sc_ in s['scenes']:
                if not sc_.get('basis') or sc_.get('confidence') not in CONF:
                    w('step %s scene %s without basis or with unknown confidence %r' % (s['seq'], sc_.get('scene'), sc_.get('confidence')))
        # scene accounting
        placed = {}
        for s in d['steps']:
            for sc_ in s['scenes']:
                placed.setdefault(sc_['scene'], []).append('step%d' % s['seq'])
        for sc_ in d['turnIn']['scenes']:
            placed.setdefault(sc_['scene'], []).append('turnIn')
            if not sc_.get('basis'):
                w('turn-in scene %s without basis' % sc_['scene'])
        for sc_ in d['questBattleEntryScenes']:
            placed.setdefault(sc_['scene'], []).append('qb-entry')
        for u in d['unassignedScenes']:
            placed.setdefault(u['scene'], []).append('unassigned')
            if not u.get('datum'):
                w('unassigned scene %s without datum' % u['scene'])
        dup = {n: v for n, v in placed.items() if len(v) > 1}
        if dup:
            w('scenes placed more than once: %s' % dup)
        script_scenes = {int(n) for n in d['scenes']}
        if have_story:
            sp = os.path.join(story, '%d.json' % q)
            if os.path.isfile(sp):
                real = {s['scene'] for s in load(sp)['scenes']}
                if real != script_scenes:
                    w('scene list differs from the decoded script')
        if set(placed) != script_scenes:
            w('scenes not accounted for: %s; unknown scenes: %s' % (sorted(script_scenes - set(placed)), sorted(set(placed) - script_scenes)))
        if d['turnIn']['rewardScene'] not in placed or 'turnIn' not in placed.get(d['turnIn']['rewardScene'], []):
            w('reward scene not in turnIn')
        st = d['sceneDispatch']['status']
        if st not in ('determined', 'inferred', 'open'):
            w('sceneDispatch.status %r' % st)
        if st == 'determined' and (d['sceneDispatch']['inferredScenes'] or d['sceneDispatch']['unassignedContentScenes'] or d['sceneDispatch']['openSteps']):
            w('determined dispatch with inferred/unassigned/open scenes')
        if st == 'open' and not d['sceneDispatch']['openSteps']:
            w('open dispatch without openSteps')
        for n in d['sceneDispatch']['inferredScenes']:
            a = [sc_ for s in d['steps'] for sc_ in s['scenes'] if sc_['scene'] == n]
            if not a or not str(a[0]['confidence']).startswith(('inferred', 'scene-map-inferred')):
                w('inferredScenes lists %s which is not an inferred assignment' % n)
        for qb in d['questBattles']:
            if not qb.get('missing') and not any('quest battle %d' % qb['questBattleId'] in o for o in d['open']):
                pass
        if sheets is not None and d['issuer'].get('enpcBaseId') and sheets['enpc'].get(d['issuer']['enpcBaseId'], {}).get('Column0') != d['issuer']['name']:
            w('issuer name not the ENpcResident sheet name')
    if cross == 0:
        info.append('skipped: NPC table cross-check (no data/original-client/npcs table of the slice territories in this tree; apply blk-npcs-hw)')
    else:
        info.append('NPC table cross-check: %d exact placements verified, %d skipped (territory table absent)' % (cross, cross_skipped))
    # register consistency
    ids_complete = sorted(q for q, d in defs.items() if d['definitionComplete'])
    if sorted(reg['complete']) != ids_complete:
        bad('register.complete differs from the quest files')
    doo = sorted(q for q, d in defs.items() if d['sceneDispatch']['status'] != 'determined' and all(o.startswith('scene dispatch not determined') for o in d['open']))
    if sorted(reg['dispatchOnlyOpen']) != doo:
        bad('register.dispatchOnlyOpen differs from the quest files')
    if sorted(o['id'] for o in reg['open']) != sorted(q for q in defs if q not in ids_complete):
        bad('register.open differs from the quest files')
    return problems, info


def main(argv):
    root = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
    folder = os.path.abspath(argv[2]) if len(argv) > 2 else None
    problems, info = run(root, folder)
    for i in info:
        print('info:', i)
    for p in problems:
        print('PROBLEM:', p)
    print('%d problem(s)' % len(problems))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
