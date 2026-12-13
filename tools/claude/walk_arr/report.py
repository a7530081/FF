"""E27 lane tool-walker: the per-quest / per-gate report (markdown + one combined JSON)."""
import collections
import json
import os
import time


def _cell(v):
    return '' if v is None else str(v).replace('|', '/').replace('\n', ' ')


def write(out_dir, reps, args=None, name='walk-report.md'):
    lines = []
    lines.append('# 2.0 chain walk (engineering only; host protocol, never the client)')
    lines.append('')
    lines.append('Generated %s by tools/claude/walk_arr/walker.py; profile `%s`; aids %s.' % (
        time.strftime('%Y-%m-%d %H:%M:%S'), getattr(args, 'profile', '?'), 'off' if getattr(args, 'no_aids', False) else 'on (labelled, after a break only)'))
    lines.append('')
    lines.append('Columns: **reach** = accepted with no TEST AID used earlier in this character; **done** = completed by host-protocol normal flow '
                 '(no aid inside the quest either); **aided** = completed only with labelled aids (quest-grant / test questkill / setlevel / travel to); '
                 '**front** = coverage-arr.json frontServed (the walker bypasses the front, so a host-side pass is not a front or client pass).')
    lines.append('')
    total = collections.Counter()
    reasons = collections.Counter()
    for rep in reps:
        res = rep.get('results') or []
        c = collections.Counter()
        for r in res:
            c['targets'] += 1
            c['registered'] += bool(r.get('registered'))
            c['reach'] += bool(r.get('reachableNormal'))
            c['done'] += bool(r.get('completedNormal'))
            c['aided'] += bool(r.get('completedAided')) and not r.get('completedNormal')
            if r.get('firstBreak'):
                reasons['%s: %s' % (r['firstBreak'].get('op'), r['firstBreak'].get('reason'))] += 1
        total.update(c)
        rep['_counts'] = c
    lines.append('## Summary')
    lines.append('')
    lines.append('| class | targets | registered | reach | done | aided | first normal break | final Lv/job | aids | seconds | abort |')
    lines.append('|---|---|---|---|---|---|---|---|---|---|---|')
    for rep in reps:
        c = rep['_counts']
        first = next((r for r in rep.get('results') or [] if not r.get('completedNormal') and r.get('role') not in ('alternative',)
                      and not (r.get('note') or '').startswith(('alternative', 'start-class', 'not applicable'))), None)
        if first and first.get('firstBreak'):
            fb = '%s %s: %s %s' % (first['questId'], first['name'], first['firstBreak'].get('op'), first['firstBreak'].get('reason'))
        elif first:
            fb = '%s %s: completed, but an aid was used inside the quest (travel or level)' % (first['questId'], first['name'])
        else:
            fb = '-'
        lines.append('| %s | %d | %d | %d | %d | %d | %s | %s %s | %s | %s | %s |' % (
            rep['abbr'], c['targets'], c['registered'], c['reach'], c['done'], c['aided'], _cell(fb), rep.get('finalLevel'), rep.get('finalJob'),
            rep.get('aids'), rep.get('seconds'), _cell(rep.get('abort'))))
    lines.append('')
    lines.append('Break reasons over all classes (op: host reason):')
    lines.append('')
    for k, v in reasons.most_common():
        lines.append('- %s x%d' % (_cell(k), v))
    lines.append('')
    lines.append('## EXP shortfalls per level gate')
    lines.append('')
    lines.append('| class | quest | gate | Lv/exp at gate | shortfall (INFERRED 100xLv) | grind spot | grind s | Lv by kills | aid |')
    lines.append('|---|---|---|---|---|---|---|---|---|')
    for rep in reps:
        for g in rep.get('gates') or []:
            lines.append('| %s | %s %s | %s | %s/%s | %s | %s | %s | %s | %s |' % (
                rep['abbr'], g['quest'], _cell(g['name']), g['gate'], g['level'], g.get('exp'), g['shortfall'],
                _cell('%s %s' % (g.get('grindTerritory'), g.get('grindName') or g.get('grindTravel') or '')), g.get('grindSeconds'),
                g.get('levelsByKills'), _cell(g.get('aid'))))
    lines.append('')
    for rep in reps:
        lines.append('## %s' % rep['abbr'])
        lines.append('')
        st = rep.get('start') or {}
        lines.append('Start: %s' % _cell(json.dumps({k: st.get(k) for k in ('city', 'classJob', 'startTerritory', 'openingTerritory', 'entered', 'catalogueSize', 'targets')}, ensure_ascii=False)))
        lines.append('')
        lines.append('| # | quest | Lv | kind | reg | front | reach | done | aided | first break (op: reason @seq) | Lv@accept |')
        lines.append('|---|---|---|---|---|---|---|---|---|---|---|')
        for i, r in enumerate(rep.get('results') or [], 1):
            fb = r.get('firstBreak') or {}
            b = '%s: %s @%s' % (fb.get('op'), fb.get('reason'), fb.get('seq')) if fb else ''
            if not fb and r.get('completedAided') and not r.get('completedNormal'):
                b = 'aid used inside the quest (travel/level), or an aid earlier in this character' if r.get('reachableNormal') else 'normal flow already broken earlier (aided history)'
            if r.get('note'):
                b = (b + ' (' + r['note'] + ')').strip()
            yn = lambda v: 'y' if v else ('n' if v is False else '?')
            lines.append('| %d | %s %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
                i, r['questId'], _cell(r['name']), r['level'], r['kind'], yn(r.get('registered')), yn(r.get('frontServed')),
                yn(r.get('reachableNormal')), yn(r.get('completedNormal')), yn(r.get('completedAided')), _cell(b), r.get('levelAtAccept')))
        lines.append('')
    path = os.path.join(out_dir, name)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    with open(os.path.join(out_dir, 'walk-all.json'), 'w', encoding='utf-8') as f:
        json.dump([{k: v for k, v in r.items() if k != '_counts'} for r in reps], f, ensure_ascii=False, indent=1)
    return path
