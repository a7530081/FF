#!/usr/bin/env python
"""Checker for lane gap-order-6 (e27): ORDER-ONLY scene mapping, slice 6 of 6.  Read-only; writes nothing.

Usage:  python -I -B -X utf8 check_gap_order_6.py [repo_root] [--no-sheets]
Default root = four levels above this file's folder (data/original-client/quests/e27-gap-order-6/ -> repo root).

What it validates (everything against local project data, not against the shipped copy):
  1. SLICE      the 28 quest ids equal [5::6] of the sorted quest-status.json entries with status OPEN whose reason contains 'order-dp'
                (skipped with a note when work/codex/arr-base/quest-status.json is absent).
  2. ROWS       every register verdict (seq, actorId, mapHead) is an interaction of data/original-client/quests/scenes/<id>.json with
                confidence 'order-dp' and that head scene; every such interaction of a non-covered quest has exactly one verdict.
  3. EVIDENCE   every machine-checkable evidence item is re-derived from data/story/scenes/<id>.json (decoded client Lua),
                definitions-e25d.json (journal text) or the installed TC sheets (ENpcResident / EObjName names):
                scene-text, scene-speakers, text-key, scene-method, bare, same-body, hook, journal, define, name.
                Labels: MEASURED needs >=1 checked non-note item; EQUIV needs bare/same-body items covering the used scene and the pool;
                OPEN / CONTRADICTED / REF-AGREES need a 'measure' text.  'note' items are INFERRED prose and are not checked.
  4. DEFINITIONS every shipped <id>.json equals the definitions-e25d object except the documented keys (e27, e27Basis, gates, and the
                step/interaction edits listed in register 'definitionEdits'); every order-dp interaction carries e27Basis whose label is
                MEASURED / INFERRED / EQUIV; confidence values are untouched (promotion is the integrator's call).
  5. SERVABLE   register 'servable' equals the quests whose capabilities are all served by work/original-client-run/event_flow.py
                SUPPORTED_CAPABILITIES and whose order rows are all cleared.
Run it from the applied data folder (the definition files exist only after the patch is applied); in the lane folder it reports 'order-cleared without definition file'.
Exit 0 = no problem.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
ROOT = Path(ARGS[0]).resolve() if ARGS else HERE.parents[3]
NO_SHEETS = '--no-sheets' in sys.argv
Q = ROOT / 'data/original-client/quests'
SCENES = ROOT / 'data/story/scenes'
TABLES = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
LABELS = {'MEASURED', 'INFERRED', 'EQUIV', 'OPEN', 'CONTRADICTED', 'REF-AGREES', 'CORRECTED'}
CLEARED = {'MEASURED', 'INFERRED', 'EQUIV', 'CORRECTED'}
errors = []


def err(msg):
    errors.append(msg)


def jload(p):
    return json.loads(Path(p).read_text('utf-8'))


_script = {}


def script(q):
    if q not in _script:
        _script[q] = jload(SCENES / ('%d.json' % q))
    return _script[q]


def scene_of(q, n):
    for s in script(q)['scenes']:
        if s['scene'] == n:
            return s
    return None


def norm(step):
    return json.dumps({k: v for k, v in step.items() if k != 'i'}, sort_keys=True, ensure_ascii=False)


def body_hash(sc):
    return hashlib.sha1('|'.join(norm(x) for x in sc['steps']).encode()).hexdigest()


def is_bare(sc):
    return all(x.get('kind') == 'return' and not x.get('args') and not x.get('condition') for x in sc['steps'])


def scene_text(sc):
    return ''.join((x.get('text') or '') for x in sc['steps'])


_def = None


def definitions():
    global _def
    if _def is None:
        _def = {x['questId']: x for x in jload(Q / 'definitions-e25d.json')['quests']}
    return _def


class Sheets:
    def __init__(self):
        self.ok = False
        if NO_SHEETS or not TABLES.exists():
            return
        sys.path.insert(0, str(ROOT / 'tools/job_audit'))
        try:
            from local_excel import read_sheet
        except ImportError:
            return
        self.read = read_sheet
        self.schema = ROOT / 'tools/engine_route/town_schemas'
        self.cache = {}
        self.ok = True

    def name(self, sheet, rid):
        key = (sheet, rid)
        if key not in self.cache:
            row = self.read(TABLES, sheet, self.schema, row_ids={rid}).rows.get(rid)
            self.cache[key] = None if row is None else (row.get('Singular') if sheet == 'ENpcResident' else row.get('Column0'))
        return self.cache[key]


SHEETS = None


def check_item(q, it, ctx):
    k = it.get('kind')
    if k == 'note':
        return False
    if k == 'scene-text':
        sc = scene_of(q, it['scene'])
        if sc is None or it['has'] not in scene_text(sc):
            err('%s: scene-text %r not in scene %s' % (ctx, it['has'], it['scene']))
    elif k == 'scene-speakers':
        sc = scene_of(q, it['scene'])
        got = sorted({x.get('speakerKey') for x in (sc or {'steps': []})['steps'] if x.get('speakerKey')})
        if sc is None or got != sorted(it['keys']):
            err('%s: scene-speakers scene %s is %s, claimed %s' % (ctx, it['scene'], got, it['keys']))
    elif k == 'text-key':
        sc = scene_of(q, it['scene'])
        nid = 'TEXT_' + script(q)['nativeId'].upper() + '_'
        keys = [x.get('textKey', '')[len(nid):] for x in (sc or {'steps': []})['steps'] if x.get('textKey')]
        if sc is None or it['has'] not in keys:
            err('%s: text-key %r not in scene %s (%s)' % (ctx, it['has'], it['scene'], keys[:4]))
    elif k == 'scene-method':
        sc = scene_of(q, it['scene'])
        if sc is None or it['method'] not in {x.get('method') for x in sc['steps']}:
            err('%s: scene %s has no call %s' % (ctx, it['scene'], it['method']))
    elif k == 'bare':
        for n in it['scenes']:
            sc = scene_of(q, n)
            if sc is None or not is_bare(sc):
                err('%s: scene %s is not a bare return handler' % (ctx, n))
    elif k == 'same-body':
        hs = {body_hash(scene_of(q, n)) if scene_of(q, n) else None for n in it['scenes']}
        if len(hs) != 1 or None in hs:
            err('%s: scenes %s do not share one decoded body' % (ctx, it['scenes']))
    elif k == 'hook':
        h = script(q).get('hooks', {}).get(it['hook'])
        conds = [x.get('condition') or '' for x in (h or {'steps': []})['steps']]
        if not any(all(s in c for s in it['has']) for c in conds):
            err('%s: no %s branch with %s' % (ctx, it['hook'], it['has']))
    elif k == 'journal':
        st = [s for s in definitions()[q]['steps'] if s['seq'] == it['seq']]
        if not st or it['has'] not in (st[0].get('journalText') or ''):
            err('%s: journal of seq %s lacks %r' % (ctx, it['seq'], it['has']))
    elif k == 'define':
        v = script(q)['defines'].get(it['name'], {}).get('value')
        if v != it['value']:
            err('%s: define %s = %s, claimed %s' % (ctx, it['name'], v, it['value']))
    elif k == 'name':
        if SHEETS.ok:
            got = SHEETS.name(it['sheet'], it['id'])
            if got != it['name']:
                err('%s: %s row %s is %r, claimed %r' % (ctx, it['sheet'], it['id'], got, it['name']))
    else:
        err('%s: unknown evidence kind %r' % (ctx, k))
        return False
    return True


def main():
    global SHEETS
    SHEETS = Sheets()
    if not SHEETS.ok:
        print('note: sheet name checks SKIPPED (sheets or --no-sheets)')
    reg = jload(HERE / 'register.json' if (HERE / 'register.json').exists() else Q / 'e27-gap-order-6/register.json')
    folder = HERE
    # 1. slice
    qs = ROOT / 'work/codex/arr-base/quest-status.json'
    if qs.exists():
        rows = sorted(e['id'] for e in jload(qs) if e.get('status') == 'OPEN' and 'order-dp' in (e.get('reason') or ''))
        if rows[5::6] != reg['slice']:
            err('slice differs from quest-status.json: %s' % rows[5::6])
    else:
        print('note: quest-status.json not found, slice not re-derived')
    if len(reg['slice']) != len(set(reg['slice'])):
        err('duplicate ids in slice')
    byid = {q['questId']: q for q in reg['quests']}
    if sorted(byid) != sorted(reg['slice']):
        err('register quests != slice')
    served = set(re.findall(r"'([^']+)'", re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', (ROOT / 'work/original-client-run/event_flow.py').read_text('utf-8'), re.M).group(1)))
    servable = []
    for qid, e in sorted(byid.items()):
        if e['status'] == 'covered-elsewhere':
            if not e.get('coveredBy'):
                err('%d: covered-elsewhere without coveredBy' % qid)
            continue
        name = definitions()[qid]['name']
        if e['name'] != name or script(qid)['name'] != name:
            err('%d: name %r vs definitions %r vs script %r' % (qid, e['name'], name, script(qid)['name']))
        caps = definitions()[qid].get('capabilities') or []
        if e['capabilities'] != caps:
            err('%d: capabilities differ from definitions-e25d' % qid)
        m = jload(Q / ('scenes/%d.json' % qid))
        dp = {(it['sequence'], it['actor']['id'], it['headScene']) for it in m['interactions'] if it['confidence'] == 'order-dp'}
        seen = set()
        for v in e['verdicts']:
            key = (v['seq'], v['actorId'], v['mapHead'])
            ctx = '%d seq %s actor %s head %s' % (qid, key[0], key[1], key[2])
            if key not in dp:
                err('%s: not an order-dp interaction of the scene map' % ctx)
            if key in seen:
                err('%s: duplicate verdict' % ctx)
            seen.add(key)
            if v['label'] not in LABELS:
                err('%s: label %r' % (ctx, v['label']))
            for n in [v['mapHead']] + list(v.get('proposed') or []):
                if scene_of(qid, n) is None:
                    err('%s: scene %s not in the decoded script' % (ctx, n))
            checked = [check_item(qid, it, ctx) for it in v.get('evidence', [])]
            if v['label'] == 'MEASURED' and not any(checked):
                err('%s: MEASURED without a checkable item' % ctx)
            if v['label'] == 'EQUIV':
                pool = set(v.get('proposed') or [])
                covered = set()
                for it in v['evidence']:
                    if it['kind'] in ('bare', 'same-body'):
                        covered |= set(it['scenes'])
                if v['use'] not in covered or not pool or not pool <= covered:
                    err('%s: EQUIV pool not covered by bare/same-body evidence' % ctx)
            if v['label'] in ('OPEN', 'CONTRADICTED', 'REF-AGREES') and not v.get('measure'):
                err('%s: %s without a measurement' % (ctx, v['label']))
            if v['label'] in CLEARED and not v.get('evidence'):
                err('%s: %s without evidence' % (ctx, v['label']))
        if seen != dp:
            err('%d: order-dp interactions without a verdict: %s' % (qid, sorted(dp - seen)))
        cleared = all(v['label'] in CLEARED for v in e['verdicts']) and not e.get('extraOpenSteps')
        if cleared != (e['status'] == 'order-cleared'):
            err('%d: status %s but verdict labels say cleared=%s (extraOpenSteps=%s)' % (qid, e['status'], cleared, e.get('extraOpenSteps')))
        if e['status'] == 'order-cleared':
            if not all(c in served for c in caps) and e['servableNow']:
                err('%d: servableNow with unserved capabilities' % qid)
            if e['servableNow']:
                servable.append(qid)
            p = folder / ('%d.json' % qid)
            if not p.exists():
                err('%d: order-cleared without definition file' % qid)
                continue
            d = jload(p)
            base = json.loads(json.dumps(definitions()[qid]))
            if d.get('gates') != [g for g in definitions()[qid].get('gates', []) if 'order-dp' not in g]:
                err('%d: gates must equal the source gates minus the order-dp gate' % qid)
            heads = {}
            for s in d['steps']:
                for it in s['interactions']:
                    if it['headScene'] is not None:
                        heads.setdefault(it['headScene'], []).append((s['seq'], it['actorId']))
            for n, users in heads.items():
                if len(users) > 1 and not (is_bare(scene_of(qid, n)) or len({(u[1]) for u in users}) == 1):
                    err('%d: non-bare head scene %s used by several interactions %s' % (qid, n, users))
            for k in ('e27', 'gates'):
                d.pop(k, None)
                base.pop(k, None)
            for s in d['steps']:
                for it in s['interactions']:
                    b = it.pop('e27Basis', None)
                    if it['confidence'] == 'order-dp' and b is None and (s['seq'], it['actorId'], it['headScene']) not in {(v['seq'], v['actorId'], v.get('proposed', [v['mapHead']])[0]) for v in e['verdicts']}:
                        err('%d: order-dp interaction without e27Basis: seq %s %s' % (qid, s['seq'], it['actorId']))
            edits = e.get('definitionEdits') or []
            if not edits and d != base:
                err('%d: definition differs from definitions-e25d beyond e27 keys and no definitionEdits listed' % qid)
            if edits:
                bsteps = {s['seq']: s for s in base['steps']}
                dsteps = {s['seq']: s for s in d['steps']}
                changed = {sq for sq in set(bsteps) | set(dsteps) if bsteps.get(sq) != dsteps.get(sq)}
                if changed - {x['seq'] for x in edits}:
                    err('%d: steps changed without a definitionEdits entry: %s' % (qid, sorted(changed - {x['seq'] for x in edits})))
                d2 = dict(d); b2 = dict(base); d2.pop('steps'); b2.pop('steps')
                if d2 != b2:
                    err('%d: top-level keys differ beyond e27/gates' % qid)
            # names verbatim
            if SHEETS.ok:
                for s in d['steps']:
                    for t in s['targetEnpc']:
                        got = SHEETS.name('ENpcResident', t['enpcBaseId'])
                        if got and got != t['name']:
                            err('%d: ENpcResident %s is %r, definition says %r' % (qid, t['enpcBaseId'], got, t['name']))
    if sorted(servable) != sorted(reg['servable']):
        err('register servable %s != derived %s' % (reg['servable'], sorted(servable)))
    for e in errors:
        print('ERROR', e)
    print('quests %d, errors %d' % (len(byid), len(errors)))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
