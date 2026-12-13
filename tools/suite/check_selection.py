"""Exercise suite resolution without launching tests or invoking Git."""
from types import SimpleNamespace
import run

every = run.suites(SimpleNamespace(desktop=False), run.RESULTS)
names = {s.name for s in every}
assert len(names) == len(every)
fast = {s.name for s in every if s.tier == 'fast'}
required = {'RoleActions', 'route-rotation', 'validate-jobs', 'PglRotation', 'ArcanistRotation',
            'LancerRotation', 'overlay-pacing', 'ThmRotation-enabled'}
for path in ('data/jobs/spec-rotations/acn.json', 'data/jobs/pugilist-starter.json',
             'src/Reimagined.Combat/Casting.cs', 'src/Reimagined.Runs/JobData.cs'):
    selected, why, unknown = run.select_changed([path], every, fast)
    assert not unknown and required <= selected <= names, (path, required - selected, selected - names)
    assert all(why[name] == path for name in selected)
assert {s.name for s in run.select_only('ThmRotation*,ThmRotation', every)} == {'ThmRotation', 'ThmRotation-enabled'}
for value in ('RoleActions,typo', 'nonexistent*', 'RoleActions,', ' '):
    try:
        run.select_only(value, every)
    except ValueError:
        continue
    raise AssertionError(value)
print('PASS changed jobs, explicit names, wildcard matching, duplicate and invalid selectors')
