"""Exercise suite resolution without launching tests or invoking Git."""
from types import SimpleNamespace
import run

command = run.build_command('selected.sln')
assert command[command.index('-c') + 1] == 'Release'
assert '-p:ShouldUnsetParentConfigurationAndPlatform=false' in command

every = run.suites(SimpleNamespace(desktop=False), run.RESULTS)
names = {s.name for s in every}
assert len(names) == len(every)
for source in ('src/Reimagined.Runs/ClientDuties.cs','src/Reimagined.OriginalFront/Program.cs',
               'src/Reimagined.OriginalFront/QuestTrial.cs','work/original-client-run/quest_trial.py',
               'data/original-client/duties/index.json','data/original-client/quests/trial/67116.json',
               'data/original-client/quest-battles/instance-qb14.json','work/codex/hw-base/quest-status.json',
               'work/codex/arr-post/scope.json','work/codex/takeover3/arr-status/coverage.py'):
    assert 'registration-audit' in run.select_changed([source], every, set())[0], source
for source in ('tools/quest_e27b/check_e27b.py', 'work/original-client-run/event_flow.py',
               'work/original-client-run/scene_flow.py', 'data/original-client/quests/playable.json',
               'data/original-client/quests/playable-blocked-e25d.json', 'data/original-client/quests/scenes/index.json'):
    assert 'arr-merchant' in run.select_changed([source], every, set())[0], source
for source in ('src/Reimagined.OriginalFront/TravelHost.cs', 'work/original-client-run/bridge_front.py', 'work/original-client-run/zone_c.py',
               'work/codex/takeover3/check_travel_isolation.py'):
    assert 'travel-isolation' in run.select_changed([source], every, set())[0], source
parallel = run.suites(SimpleNamespace(desktop=False, parallel_offline=True), run.RESULTS)
for group, flag in ((every, '--copperbell'), (parallel, '--parallel-copperbell')):
    assert next(s for s in group if s.name == 'ArrCopperbell').argv[-1] == flag
    assert next(s for s in group if s.name == 'ArrMushrooms').argv[-1] == '--mushrooms'

fast = {s.name for s in every if s.tier == 'fast'}
for prefix, suite in [('work/codex/takeover3/arr-cities/', 'arr-status'),
                      ('data/original-client/quests/playable.json', 'arr-status'),
                      ('work/codex/takeover3/kit-hooks/', 'KitHooks'),
                      ('work/codex/takeover3/xter-audit/', 'expansion-territories'),
                      ('data/original-client/quests/e28-xdef-hw-1/', 'expansion-definitions')]:
    assert suite in run.select_changed([prefix], every, fast)[0]
for path in ('src/Reimagined.Runs/QuestVars.cs', 'data/original-client/quests/quest-vars.json',
             'tests/Reimagined.QuestVars.Checks/Program.cs', 'src/Reimagined.OriginalFront/QuestTrial.cs'):
    assert 'QuestVars' in run.select_changed([path], every, fast)[0]
records = [dict(name=n, status='pass') for n in ('bridge-close-guard', 'py:test_bridge.py')]
run.check_guarded_disconnect(records, {'py_test_bridge.py.log': [1]})
assert [r['status'] for r in records] == ['pass', 'fail']
records[1]['status'] = 'pass'
run.check_guarded_disconnect(records, {'bridge-close-guard.log': [3]})
assert records[0]['status'] == 'fail' and records[1]['status'] == 'pass'
for name, stem in run.BRIDGE_LOGS.items():
    sample = run.Suite(name, 'fast', [])
    assert run.verdict(sample, 0, 'PASS\nException in thread Timer-1:') == 'fail'
    assert run.verdict(sample, 0, 'PASS') == 'pass'
    retry = dict(name=name, status='pass')
    run.check_guarded_disconnect([retry], {stem + '.retry.log': [3]})
    assert retry['status'] == 'fail'
required = {'KitHooks', 'job-kit-data', 'RoleActions', 'route-rotation', 'validate-jobs', 'PglRotation', 'ArcanistRotation',
            'LancerRotation', 'overlay-pacing', 'ThmRotation-enabled'}
for path in ('data/jobs/spec-rotations/acn.json', 'data/jobs/pugilist-starter.json',
             'src/Reimagined.Combat/Casting.cs', 'src/Reimagined.Runs/JobData.cs'):
    selected, why, unknown = run.select_changed([path], every, fast)
    assert not unknown and required <= selected <= names, (path, required - selected, selected - names)
    assert all(why[name] == path for name in selected)
assert {s.name for s in run.select_only('ThmRotation*,ThmRotation', every)} == {'ThmRotation', 'ThmRotation-enabled'}
route = {s.name for s in run.select_only('@arr-route', every)}
systems = {s.name for s in run.select_only('@arr-systems', every)}
assert {'ArrCities', 'registration-audit', 'arr-worker-errors', 'arr-limsa-errors', 'ArrLimsa', 'arr-entry', 'arr-status', 'QuestVars', 'QuestTrial', 'arr-gridania', 'py:test_qb_instance.py'} <= route
assert {'ManualCraft', 'Gathering', 'Duty', 'solo-catalogs', 'arr-round2'} <= systems
for path in ('tests/ArrRound2/check.py','src/Reimagined.Runs/DutyFinalBindings.cs',
             'src/Reimagined.Runs/ClientDuties.cs','data/original-client/duties/result-contracts/66.json',
             'tools/quest-trials/emote.py','data/original-client/quests/definitions-e25d.json'):
    assert 'arr-round2' in run.select_changed([path], every, set())[0],path
combined = run.select_only('@arr-systems,@arr-route,Quests', every)
assert len(combined) == len(systems | route)
assert all(not s.skip and s.tier == 'fast' and not s.group for s in combined)
for value in ('@arr-missing', '@arr-route,typo', 'RoleActions,typo', 'nonexistent*', 'RoleActions,', ' '):
    try:
        run.select_only(value, every)
    except ValueError:
        continue
    raise AssertionError(value)
print('PASS changed jobs, explicit names, wildcard matching, duplicate and invalid selectors')
