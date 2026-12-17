"""Check the existing expansion proposals in order in a disposable Git index."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

root = Path(__file__).resolve().parents[3]
output = root / 'work/e27/suite/results'
output.mkdir(parents=True, exist_ok=True)
base = subprocess.check_output(['git','rev-parse','HEAD'], cwd=root, text=True).strip()
result = {'base': base, 'checks': []}
with tempfile.TemporaryDirectory(dir=output) as temp:
    env = os.environ.copy()
    repo = Path(temp)
    env['GIT_INDEX_FILE'] = str(repo / 'check.index')
    env['GIT_OBJECT_DIRECTORY'] = str(repo / 'objects')
    env['GIT_ALTERNATE_OBJECT_DIRECTORIES'] = str(root / '.git/objects')
    (repo / 'objects').mkdir()
    def git(*argv):
        return subprocess.run(['git', *argv], cwd=root, env=env, capture_output=True,
                              text=True, encoding='utf-8', errors='replace')

    git('read-tree', base).check_returncode()
    for tag in ['hw','sb','shb','ew','dt']:
        folder = root / 'work/codex' / (tag + '-base')
        plan = (folder / 'apply-order.md').read_text(encoding='utf-8-sig')
        patches = re.findall(r'\]\(([^()\n]+\.patch)\)', plan)
        if not patches or len(set(patches)) != len(patches):
            raise ValueError('Missing or duplicate entries in ' + tag)
        for item in patches:
            patch = (folder / item).resolve()
            if not patch.is_relative_to(folder):
                raise ValueError('Patch outside proposal folder')
            cmd = ['apply','--cached','--whitespace=nowarn']
            trial = git(*cmd,'--check',str(patch))
            if trial.returncode == 0:
                git(*cmd,str(patch)).check_returncode()
                status = 'applies'
            elif git(*cmd,'--check','--reverse',str(patch)).returncode == 0:
                status = 'already present'
            else:
                status = 'unresolved'
            row = dict(tag=tag, patch=item, status=status)
            if status == 'unresolved':
                row['error'] = trial.stderr.replace(str(root), '.').splitlines()[:3]
            result['checks'].append(row)
        print(tag, len(patches), 'unresolved', sum(r['status'] == 'unresolved'
              for r in result['checks'] if r['tag'] == tag), flush=True)
    result['routes'] = {}
    prior = {65964}
    for tag in ('hw','sb','shb','ew','dt'):
        files = [tag + '-definitions'] if tag != 'hw' else ['hw-300-definitions','hw-post-definitions']
        definitions = {}
        for stem in files:
            part = json.loads(git('show', ':data/original-client/quests/proposals/' + stem + '.json').stdout)
            if part['count'] != len(part['quests']):
                raise ValueError(stem + ' count mismatch')
            for q in part['quests']:
                key = q['questId']
                if key in definitions or key in prior:
                    raise ValueError(f'Duplicate quest {key}')
                definitions[key] = q
        route = json.loads((root/'work/codex'/f'{tag}-base/routes/main.json').read_bytes())
        if len(route) != len(definitions) or {p['id'] for p in route} != definitions.keys():
            raise ValueError(tag + ' route differs from proposal')
        unknown, external, problems = {}, set(), []
        steps = 0
        for row in route:
            key = row['id']
            q = definitions[key]
            req = q['requirements']
            previous = sorted(p['id'] if isinstance(p,dict) else p for p in row['previous'])
            if sorted(req['previous']) != previous or q['nativeId'] != row['nativeId'] or q['level'] != row['level']:
                problems.append(key)
            external.update(p for p in previous if p not in definitions)
            steps += len(q['steps'])
            count = sum(s['type']=='unresolved' for s in q['steps'])
            if count:
                unknown[key] = count
        result['routes'][tag] = dict(quests=len(route), steps=steps, unresolvedSteps=sum(unknown.values()),
                                     unresolvedByQuest=unknown, external=sorted(external),
                                     missingPrerequisites=sorted(external-prior), different=problems)
        print(tag, 'quests/steps/unresolved/affected', len(route), steps, sum(unknown.values()), len(unknown),
              'external', sorted(external), 'unmatched', len(problems), flush=True)
        prior.update(definitions)
    from collections import Counter
    codex = root / 'work/codex'
    delta = json.loads((codex / 'expansion-handoff/two-entry-gates/quest-status.json').read_bytes())
    updates = {r['id']:r for r in delta['delta']}
    if len(updates) != len(delta['delta']):
        raise ValueError('Duplicate status update')
    all_counts = Counter()
    for tag, summary in result['routes'].items():
        folder = codex / (tag + '-base')
        route = json.loads((folder / 'routes/main.json').read_bytes())
        by_id = {r['id']: r for r in route}
        status = json.loads((codex / delta['parent'] / (tag + '-quest-status.json')).read_bytes())
        if len(status) != len(by_id) or {s['id'] for s in status} != by_id.keys():
            raise ValueError('Status ID mismatch: ' + tag)
        gaps = []
        for s in status:
            key = s['id']
            s.update(updates.pop(key, {}))
            if s['era'] != tag or s['live'] is not False:
                raise ValueError(f'Review live or era status {key}')
            ref = s.get('reference')
            if ref and not (codex/ref).exists():
                raise ValueError(f'Missing historical reference {key} {ref}')
            if s['status'] not in ('paid','full'):
                gaps.append(dict(id=key, status=s['status'], gap=s.get('gap'), reference=ref))
        counts = Counter(s['status'] for s in status)
        summary['historicalOnly'] = dict(counts=counts, gaps=gaps, live=0)
        if tag=='dt':
            summary['historicalOnly']['730'] = Counter(s['status'] for s in status if by_id[s['id']]['version']==730)
        all_counts.update(counts)
        print(tag, 'prior offline status', dict(counts))
    if updates or all_counts != Counter(delta['counts']):
        raise ValueError('Status totals mismatch')
    result['historicalCounts'] = all_counts
(output / 'expansion-patch-check.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
if any(r['different'] or r['missingPrerequisites'] for r in result['routes'].values()) or any(r['status'] == 'unresolved' for r in result['checks']):
    raise SystemExit(1)
