# Read-only: dump TC 7.3 action/trait/status text for the 19 engine jobs from data/jobs/generated/<job>/*.json
# into work/lane-gauge-audit/data/job-text/<job>.txt (UTF-8) for the gauge audit. No game files are touched.
import json, os, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
OUT = os.path.join(ROOT, 'work', 'lane-gauge-audit', 'data', 'job-text')
JOBS = ['gla', 'pld', 'mrd', 'war', 'cnj', 'whm', 'thm', 'blm', 'pgl', 'mnk', 'lnc', 'drg', 'arc', 'brd', 'rog', 'nin', 'acn', 'smn', 'sch']
MAXLV = int(sys.argv[1]) if len(sys.argv) > 1 else 100


def load(job, kind):
    with open(os.path.join(ROOT, 'data', 'jobs', 'generated', job, kind + '.json'), encoding='utf-8') as fh:
        return json.load(fh)


def main():
    os.makedirs(OUT, exist_ok=True)
    for job in JOBS:
        acts = load(job, 'actions')
        lines = [f"# {job} {acts['job'].get('abbr')} {acts['job'].get('name')} parent={acts['job'].get('parentAbbr')}"]
        for a in sorted(acts['actions'], key=lambda x: (x['sheet']['unlockLevel'], x['id'])):
            if not a['flags'].get('isPlayerAction') or a['owner']['abbr'] is None and not a['flags'].get('roleAction'):
                continue
            if a['flags'].get('roleAction'):
                continue
            s = a['sheet']
            if s['unlockLevel'] > MAXLV:
                continue
            pc = s.get('primaryCost') or {}
            sc = s.get('secondaryCost') or {}
            lines.append(f"\n## A{a['id']} {a['name']} owner={a['owner']['abbr']} lv={s['unlockLevel']} gcd={s['gcd']} cast={s['castSeconds']} "
                         f"recast={s['recastSeconds']} charges={s['maxCharges']} cdg={s['cooldownGroup']} pcost={pc.get('type')}:{pc.get('value')} "
                         f"scost={sc.get('type')}:{sc.get('value')} combo<-{s.get('comboPredecessor')} gainSelf={s.get('statusGainSelf')} proc={s.get('procStatus')}")
            if a.get('gaugeHints'):
                lines.append('  gaugeHints: ' + json.dumps(a['gaugeHints'], ensure_ascii=False)[:600])
            if a.get('replacements'):
                lines.append('  replacements: ' + json.dumps(a['replacements'], ensure_ascii=False)[:400])
            for b in a['parsed'].get('levelBrackets', []):
                lines.append(f"  [{b['fromLevel']}-{b['toLevel']}] " + b['text'].replace('\n', ' / '))
        tr = load(job, 'traits')
        rows = tr.get('traits') if isinstance(tr, dict) else tr
        lines.append('\n# TRAITS')
        for t in sorted(rows or [], key=lambda x: x['sheet'].get('level', 0)):
            sh = t['sheet']
            if sh.get('level', 0) > MAXLV:
                continue
            lines.append(f"T{t['id']} {t['name']} lv={sh.get('level')} cj={sh.get('classJobId')} q={sh.get('quest')}: " + str(t.get('description') or '').replace('\n', ' / '))
        st = load(job, 'statuses')['statuses']
        lines.append('\n# STATUSES')
        for s in st:
            sh = s['sheet']
            if sh.get('statusCategory') == 'detrimental' and not any(l.get('relation') == 'granted-by-text' for l in s.get('links', [])):
                pass
            lines.append(f"S{s['id']} {s['name']} max={sh.get('maxStacks')} cat={sh.get('statusCategory')} links={[ (l.get('actionId'), l.get('relation'), l.get('durationSeconds')) for l in s.get('links', [])][:6]}: " + str(sh.get('description') or '').replace('\n', ' / ')[:200])
        with open(os.path.join(OUT, job + '.txt'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('\n'.join(lines) + '\n')
        print(job, len(lines))


if __name__ == '__main__':
    main()
