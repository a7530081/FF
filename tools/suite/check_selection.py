"""Exercise suite resolution without launching tests or invoking Git."""
import argparse
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import run
import impact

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
# Exercise project discovery and artifact freshness without launching MSBuild.
projects = run.all_csproj()
for s in every:
    for dll in s.needs_dll:
        assert run.project_of(dll) in projects, (s.name, dll)
with tempfile.TemporaryDirectory() as temp, patch.object(run, '_SRC_CACHE', {}), patch.object(run, 'ROOT', temp):
    root = Path(temp)
    sub = root / 'checks'
    sub.mkdir()
    name = 'Reimagined.Fixture'
    project = sub / (name + '.csproj')
    project.write_text('<Project><ItemGroup><Compile Include="../Craft*.cs" />'
                       '<Compile Include="../extra.inc" />'
                       '<None Include="replay.jsonl" CopyToOutputDirectory="PreserveNewest" />'
                       '</ItemGroup></Project>')
    fixture = sub / 'replay.jsonl'
    fixture.write_bytes(b'new')
    included = root / 'extra.inc'
    included.touch()
    linked = root / 'CraftPort.cs'
    linked.touch()
    dll = root / (name + '.dll')
    dll.touch()
    copied = root / 'replay.jsonl'
    with patch.object(run, 'all_csproj', return_value={name: str(project)}):
        def issues():
            run._SRC_CACHE.clear()
            return run.stale_check(str(dll))
        assert issues()[0][1] == 'unreadable copy'
        copied.write_bytes(b'old')
        assert issues()[0][1] == 'different output'
        copied.write_bytes(fixture.read_bytes())
        assert not issues()
        stamp = dll.stat().st_mtime + 10
        os.utime(linked, (stamp, stamp))
        assert 'CraftPort.cs' in issues()[0][2]
        linked.unlink()
        included.unlink()
        assert [issue[1] for issue in issues()] == ['missing input', 'missing input']
    with patch.object(run, 'all_csproj', return_value={}):
        assert run.stale_check(str(dll))[0][0] == 'missing project'
        assert run.build([run.Suite('missing', 'fast', [], project=name)], temp, None)['status'] == 'build-fail'
for invalid_workers in (0, -1):
    try:
        run.run_pool([], None, invalid_workers, {}, None)
    except ValueError:
        continue
    raise AssertionError(invalid_workers)
assert run.artifact_root(SimpleNamespace(isolated=False), 'sample') == run.ART
isolated = run.artifact_root(SimpleNamespace(isolated=True), 'sample')
assert isolated == os.path.join('sample', 'tmp', 'artifacts')
isolated_suite = run.server_build(isolated, True)
assert isolated_suite.verify_cache and all(p.startswith(isolated + os.sep) for p in isolated_suite.needs_dll)
command = run.build_command('selected.sln', isolated)
assert command[command.index('--artifacts-path') + 1] == isolated
server = run.server_build()
assert server.tier == 'server-build' and not server.argv and len(set(server.needs_dll)) == 6
assert all(run.project_of(dll) in projects for dll in server.needs_dll)
with tempfile.TemporaryDirectory() as temp, patch.object(run, 'DOTNET', os.path.join(temp, 'dotnet', 'dotnet.exe')):
    paths = [Path(temp, name, 'Reimagined.' + name + '.dll') for name in run.SERVER_MODULES]
    for path in paths:
        path.parent.mkdir()
        path.write_bytes(path.name.encode())
    runtime = Path(temp, 'dotnet')
    for framework in ('Microsoft.NETCore.App', 'Microsoft.AspNetCore.App'):
        folder = runtime / 'shared' / framework / '8.0.34'
        folder.mkdir(parents=True)
        (folder / (framework + '.deps.json')).touch()
    host = paths[0]
    for path in paths[1:-1]:
        (host.parent / path.name).write_bytes(path.read_bytes())
    graph = {'OriginalFront': ['Server', 'Runs', 'Combat'], 'Server': ['Combat', 'Runs'],
             'Combat': ['Runs', 'Geometry'], 'Runs': [], 'Geometry': []}
    target = '.NETCoreApp,Version=v8.0'
    nodes = {'Reimagined.' + n + '/1.0.0': {'runtime': {'Reimagined.' + n + '.dll': {}},
             'dependencies': {'Reimagined.' + ref: '1.0.0' for ref in refs}} for n, refs in graph.items()}
    deps = {'runtimeTarget': {'name': target}, 'targets': {target: nodes},
            'libraries': {k: {'type': 'project'} for k in nodes}}
    config = {'runtimeOptions': {'tfm': 'net8.0', 'frameworks': [
        {'name': name, 'version': '8.0.0'} for name in ('Microsoft.NETCore.App', 'Microsoft.AspNetCore.App')]}}
    host.with_suffix('.deps.json').write_text(json.dumps(deps))
    settings = host.with_suffix('.runtimeconfig.json')
    settings.write_text(json.dumps(config))
    with patch.object(run, 'bin_dll', side_effect=lambda n: Path(temp, n.split('.')[-1], n + '.dll')):
        assert not run.server_inventory(paths, True)[1]
    with patch.object(run, 'bin_dll', return_value=host):
        assert len(run.server_inventory(paths, True)[1]) == 5
    refs = nodes['Reimagined.Server/1.0.0']['dependencies']
    refs['Reimagined.Combat'] = '9.9.9'
    assert any('version' in msg for msg in run.host_metadata(deps, config))
    del refs['Reimagined.Combat']
    assert any('graph mismatch' in msg for msg in run.host_metadata(deps, config))
    refs['Reimagined.Combat'] = '1.0.0'
    config['runtimeOptions']['frameworks'][1]['version'] = '8.0.35'
    assert any('Missing local runtime' in msg for msg in run.host_metadata(deps, config))
    config['runtimeOptions']['frameworks'].pop()
    assert any('AspNetCore' in msg for msg in run.host_metadata(deps, config))
    hashes, errors = run.server_inventory(paths)
    assert len(hashes) == 6 and not errors
    (host.parent / paths[1].name).write_bytes(b'wrong')
    assert run.server_inventory(paths)[1] == ['Host copy differs: Reimagined.Server.dll']
    settings.write_text('{}')
    assert len(run.server_inventory(paths)[1]) == 2
smoke = run.smoke_suites(run.RESULTS, run.limsa_samples('0,7,11'))
assert [s.name for s in smoke] == ['ArrLimsaSample00', 'ArrLimsaSample07', 'ArrLimsaSample11']
assert all(s.tier == 'limsa-smoke' and s.argv[-2:] == ['--limsa-sample', str(i)] and
           s.needs_dll == (s.argv[1],) for i, s in zip((0,7,11), smoke))
assert not {s.name for s in smoke}.intersection(s.name for s in every)
end = 'PASS route-complete ACN amg'
coast = 'PASS continuous coast ACN amg company=2 through=66058 reverse=False'
done = '''PASS coast death ACN quest=66425 zone=155 row=4290078
PASS coast death ACN quest=66425 zone=155 row=4290079
PASS coast death ACN quest=66425 zone=155 row=4290080
PASS saved report 66425 choice=-1
PASS cargo ACN amg guarded=0
PASS saved report 66426 choice=3
PASS saved report 66433 choice=-1
PASS houses ACN amg choice=3 visits=3
PASS coast death ACN quest=66446 zone=155 row=4293113
PASS saved report 66446 choice=-1
PASS vigil ACN amg rescues=3
PASS saved report 66447 choice=-1
PASS clues ACN amg crates=3 pair=2 reopen=unchanged
QB60 ACN field=won waves=4/4 dead=10/10 tick=1234 companions=True kit=none target=fixture
PASS saved report 66448 choice=-1
PASS saved report 69404 choice=-1
PASS saved report 66460 choice=-1
PASS inquest ACN amg field=True through=66460
PASS coast death ACN quest=66463 zone=155 row=4293214
PASS saved report 66463 choice=0
PASS ice ACN amg zone=155 kills=3 saved=3
PASS saved report 69405 choice=-1
PASS saved report 66474 choice=-1
PASS coast death ACN quest=66475 zone=155 row=4297103
PASS coast death ACN quest=66475 zone=155 row=4297106
PASS coast death ACN quest=66475 zone=155 row=4297104
PASS saved report 66475 choice=-1
PASS weapon ACN amg shop=262286 item=2169 cost=6635 replay=1
PASS saved report 66476 choice=2
QB61 ACN field=won waves=4/4 dead=10/10 tick=1234 companions=True kit=none target=fixture
PASS saved report 66477 choice=-1
PASS dragon ACN amg rejected=lost,abandoned,timeout saved=255
IC11 isolated party defeat 4001014/1455/1680 tick=1234
PASS saved report 66488 choice=-1
PASS Stone11 ACN amg field=True return=132 award=1
PASS saved report 66489 choice=2
PASS saved report 66491 choice=2
PASS saved report 66492 choice=2
PASS saved report 66495 choice=2
PASS saved report 66496 choice=-1
PASS saved report 66497 choice=-1
PASS saved report 66498 choice=-1
PASS saved report 66499 choice=-1
PASS crystals ACN amg tools=2 surveys=2 through=66499
QB86 ACN field=won waves=6/6 dead=22/22 tick=4321 companions=True kit=none target=fixture
PASS saved report 66503 choice=-1
PASS campfire ACN amg saved=4 handover=1
PASS coast death ACN quest=69406 zone=148 row=4300668
PASS saved report 69406 choice=-1
PASS saved report 66511 choice=0
IC20003 isolated party defeat 4246177/239/1644 tick=1234
PASS saved report 66055 choice=0
PASS Wind58 ACN amg field=True return=130 award=1
PASS saved report 66056 choice=0
PASS saved report 66514 choice=0
PASS saved report 66516 choice=2
PASS saved report 66517 choice=-1
PASS footprints ACN amg steps=5 reopen=2 talk=1
PASS coast death ACN quest=66518 zone=155 row=4301775
PASS coast death ACN quest=66518 zone=155 row=4301778
PASS coast death ACN quest=66518 zone=155 row=4301776
PASS saved report 66518 choice=-1
PASS cave ACN amg kills=3 saved=3
QB62 ACN field=won waves=3/3 dead=17/17 tick=1 companions=True kit=none target=fixture
PASS saved report 66519 choice=-1
PASS rescue62 ACN amg rejected=lost,abandoned,timeout saved=255
PASS saved report 66520 choice=-1
PASS coast death ACN quest=66522 zone=156 row=4301976
PASS coast death ACN quest=66522 zone=156 row=4301981
PASS coast death ACN quest=66522 zone=156 row=4301980
PASS coast death ACN quest=66522 zone=156 row=4301983
PASS saved report 66522 choice=-1
PASS marsh ACN amg kills=4 saved=4
PASS coast death ACN quest=66538 zone=156 row=4300144
PASS coast death ACN quest=66538 zone=156 row=4300145
PASS saved report 66538 choice=-1
PASS forest 62/1811 grounded=12 site=4295886 credit=1
PASS forest 64/1813 grounded=4 site=4296056 credit=1
PASS forest 63/1812 grounded=4 site=4295887 credit=1
PASS forest 55/1809 grounded=6 site=4295884 credit=1
PASS forest 61/1810 grounded=6 site=4296054 credit=1
PASS forest 55/1809 grounded=6 site=4296053 credit=1
PASS saved report 69407 choice=-1
PASS disguise ACN amg zone=156 coats=3 helmets=3 items=6223,6224
PASS coast death ACN quest=66537 zone=156 row=4300128
PASS coast death ACN quest=66537 zone=156 row=4300124
PASS coast death ACN quest=66537 zone=156 row=4300120
PASS coast death ACN quest=66537 zone=156 row=4300125
PASS saved report 66537 choice=-1
PASS relays ACN amg scans=5 kills=4 handed=1
PASS fort ACN amg first=disguise join=all
QB63 ACN field=won waves=2/2 dead=9/9 tick=1 companions=True kit=none target=fixture
PASS saved report 66540 choice=-1
QB64 ACN field=won waves=1/1 dead=4/4 tick=1 companions=True kit=none target=fixture
PASS saved report 66541 choice=-1
QB65 ACN field=won waves=2/2 dead=21/21 tick=1 companions=True kit=none target=fixture
PASS saved report 66057 choice=-1
PASS saved report 66058 choice=-1
PASS council ACN amg ride=3 salutes=3 landing=130 restored=1
''' + coast + '\n' + end
for bad in ('4290078', 'guarded=0', 'choice=3', 'visits=3', '4293113', 'rescues=3', 'crates=3', 'pair=2', 'reopen=unchanged', 'waves=4/4', 'dead=10/10', 'kit=none', 'field=True', '69404', '4293214', '66463 choice=0', 'kills=3 saved=3', '69405', '66474', '4297106', '66475 choice=-1', 'item=2169', 'cost=6635', 'replay=1', '66476 choice=2', 'QB61 ACN', '66477 choice=-1', 'saved=255', '4001014', '66488 choice=-1', 'return=132', 'award=1', '66492 choice=2', '66499 choice=-1', '66503 choice=-1', '4300668', '69406 choice=-1', '66511 choice=0', '4246177/239/1644', '66055 choice=0', 'return=130', '66056 choice=0', '66514 choice=0',
            '66516 choice=2', '66517 choice=-1', 'steps=5 reopen=2', 'row=4301778',
            '66518 choice=-1', 'PASS cave ACN amg',
            'QB62 ACN', 'dead=17/17', '66519 choice=-1', '66520 choice=-1', '4301983', '66522 choice=-1',
            'kills=4 saved=4', '4300145', '4296053', '66538 choice=-1', 'items=6223,6224', '69407 choice=-1',
            'kills=4 handed=1', 'join=all', 'first=disguise', '66537 choice=-1',
            'QB63 ACN', '66540 choice=-1', 'QB64 ACN', '66541 choice=-1',
            'QB65 ACN', '66057 choice=-1', '66058 choice=-1', 'salutes=3', 'restored=1', 'dead=22/22', 'waves=6/6', 'saved=4 handover=1', 'tools=2 surveys=2', 'company=2', 'reverse=False'):
    assert run.verdict(smoke[1], 0, done.replace(bad, 'incorrect', 1)) == 'fail'
assert run.verdict(next(s for s in every if s.name == 'ArrLimsaContinuous'), 0, done) == 'fail'
for incomplete in (coast, end, done.replace('through=66058 reverse', 'through=66518 reverse'), done.replace('QB61 ACN field=won waves=4/4', 'QB61 ACN field=won waves=3/4'), done.replace('4297104', '4297106'), done.replace('ACN', 'MRD', 1)):
    assert run.verdict(smoke[1], 0, incomplete) == 'fail'
assert run.verdict(smoke[1], 0, done) == 'pass'
# Synthetic log fixtures exercise the validator only. These never count as gameplay evidence.
for fight, waves, deaths, retry_name, seq in ((62, 3, '1/17', 'rescue62', 2), (63, 2, '1/9', 'fort63', 2),
                                              (64, 1, '1/4', 'fort64', 10), (65, 2, '1/21', 'fort65', 5)):
    key = f'QB{fight} ACN'
    defeat = f'{key} field=lost waves=1/{waves} dead={deaths} tick=2 companions=True kit=none target=fixture\n'
    resume = f'RETRY {retry_name} ACN amg failed=1 saved={seq}\n'
    for prefix, expected in ((defeat, 'fail'), (resume, 'fail'), (defeat + resume, 'pass'),
                             (defeat + resume.replace(f'saved={seq}', 'saved=255'), 'fail'),
                             (defeat.replace('dead=1/', 'dead=99/') + resume, 'fail')):
        assert run.verdict(smoke[1], 0, done.replace(key, prefix + key)) == expected, (fight, prefix)
assert run.verdict(smoke[1], 0, done.replace('site=4296053', 'site=4295884')) == 'fail'
loss = 'QB61 ACN field=lost waves=4/4 dead=9/10 tick=4000 companions=True kit=none target=fixture\n'
retry = 'RETRY dragon ACN amg failed=1 saved=1\n'
for seq, verdict in [(loss, 'fail'), (retry, 'fail'), (loss + retry, 'pass'),
                     (loss + retry.replace('saved=1', 'saved=255'), 'fail'), ((loss + retry) * 2, 'fail')]:
    assert run.verdict(smoke[1], 0, done.replace('QB61 ACN', seq + 'QB61 ACN')) == verdict
loss86 = 'QB86 ACN field=lost waves=6/6 dead=21/22 tick=4000 companions=True kit=none target=fixture\n'
retry86 = 'RETRY campfire ACN amg failed=1 saved=3\n'
for seq, verdict in [(loss86, 'fail'), (retry86, 'fail'), (loss86 + retry86, 'pass'),
                     (loss86 + retry86.replace('saved=3', 'saved=4'), 'fail'),
                     ((loss86 + retry86) * 2, 'fail'),
                     (loss86 + retry86 + loss86 + retry86.replace('failed=1', 'failed=2'), 'pass')]:
    assert run.verdict(smoke[1], 0, done.replace('QB86 ACN', seq + 'QB86 ACN')) == verdict
assert run.verdict(smoke[1], 1, done) == 'fail'
for log in ('', 'PASS route-complete MRD amg', done + '\n' + done):
    assert run.verdict(smoke[1], 0, log) == "fail"
for invalid in ('', '-1', '12', '1,1', '0,', '1.5', '00'):
    try:
        run.limsa_samples(invalid)
    except argparse.ArgumentTypeError:
        continue
    raise AssertionError(invalid)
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
integrated = {s.name for s in run.select_only('@integration', every)}
assert {'services', 'Artisans', 'JobProgression', 'selftest', 'AdaptMarket.Glue', 'py:test_artisan_routes.py', 'py:test_local_services.py', 'py:test_service_queries.py', 'py:test_artisan_handins.py'} <= integrated
assert all('services' in run.select_changed([p], every, set())[0]
           for p in ('src/Reimagined.OriginalFront/Program.cs', 'work/codex/integration/verify_host.py',
                     'work/original-client-run/service_queries.py',
                     'src/Reimagined.OriginalFront/BridgeServices.cs', 'src/Reimagined.OriginalFront/ActivityRouter.cs'))
assert next(s for s in every if s.name == 'JobQuests').argv[-1] == '--isolated'
assert next(s for s in every if s.name == 'JobEngine').argv[-1] == '--isolated'
services = next(s for s in every if s.name == 'services')
assert services.needs_dll == (services.argv[-1],) and services.group == 'arr-terrain'
route = {s.name for s in run.select_only('@arr-route', every)}
systems = {s.name for s in run.select_only('@arr-systems', every)}
assert {'ArrCities', 'registration-audit', 'arr-worker-errors', 'arr-limsa-errors', 'ArrLimsa', 'arr-entry', 'arr-status', 'QuestVars', 'QuestTrial', 'arr-gridania', 'py:test_qb_instance.py'} <= route
assert {'ManualCraft', 'Gathering', 'Duty', 'solo-catalogs', 'arr-round2'} <= systems
for path in ('tests/ArrRound2/check.py','src/Reimagined.Runs/DutyFinalBindings.cs',
             'src/Reimagined.Runs/ClientDuties.cs','data/original-client/duties/result-contracts/66.json',
             'tools/quest-trials/emote.py','data/original-client/quests/definitions-e25d.json'):
    assert 'arr-round2' in run.select_changed([path], every, set())[0],path
balance = run.select_only('@duty-balance', every)
for source in ('tools/suite/duty_hp_model.py','data/original-client/spawns/encounters/duty-hp-reference.json',
               'tools/suite/duty_hp_cohorts.py','tools/suite/check_duty_route.py',
               'data/original-client/spawns/encounters/duty-hp-cohorts.json',
               'src/Reimagined.Server/DutyHpCohorts.cs',
               'data/original-client/spawns/encounters/duty-cast-rules.json',
               'work/codex/takeover3/duty-hp/DutyReferenceChecks.cs.inc', 'src/Reimagined.Server/DutyCastTrial.cs',
               'src/Reimagined.Combat/CombatWorld.Formation.cs','work/codex/takeover3/arr-city-rules/Program.cs.inc'):
    assert {s.name for s in balance} <= run.select_changed([source], every, set())[0],source
assert {s.name for s in balance} == {'duty-hp-evidence', 'ArrDutyHp', 'ArrDutyOpeners', 'Combat', 'Duty', 'py:test_duty_director.py'}
assert all(s.env.get('OF_DUTY_CAST_TRIAL')=='1' for s in balance if s.name.startswith('ArrDuty'))
assert all('OF_DUTY_CAST_TRIAL' not in s.env for s in every if not s.name.startswith('ArrDuty'))
optional, = run.select_only('ArrDutyContinuous', every)
assert optional.tier == 'extra' and optional.name not in fast | route | systems
assert optional.argv[-1] == '--limsa-continuous' and optional.env == next(s.env for s in balance if s.name == 'ArrDutyHp')
assert set(optional.env) == {'OF_DUTY_HP_REFERENCE', 'OF_DUTY_HP_ESTIMATES', 'OF_DUTY_HP_HISTORICAL',
                             'OF_DUTY_CAST_TRIAL', 'OF_DUTY_COMPANION_DODGE', 'OF_COPPERBELL_ARENA'}
assert set(optional.env.values()) == {'1'} and run.verdict(optional, 0, done) == 'fail'
manual, = run.select_only('ArrDutyContinuous', parallel)
assert manual.group == 'arr-terrain' and manual.argv[-1] == '--parallel-limsa' and manual.env == optional.env
combined = run.select_only('@arr-systems,@arr-route,Quests', every)
assert len(combined) == len(systems | route)
assert all(not s.skip and s.tier == 'fast' and not s.group for s in combined)
for value in ('@arr-missing', '@arr-route,typo', 'RoleActions,typo', 'nonexistent*', 'RoleActions,', ' '):
    try:
        run.select_only(value, every)
    except ValueError:
        continue
    raise AssertionError(value)
# Only reviewed offline suites may run in the selective tier. Never invoke a
# changed filename, a listener, a desktop test or a newly discovered test.
def impact_for(*paths):
    mapped = run.mapped_paths(paths, every, impact.REVIEWED, offline=True)
    selected, causes, details = impact.plan(mapped, every, run.PORT_GROUP)
    assert set(causes) == {s.name for s in selected}
    assert all(not s.skip and s.group != run.PORT_GROUP and s.tier == 'fast' for s in selected)
    return set(causes), details


assert impact.relative_path(r'.\src\abc def.cs') == 'src/abc def.cs'
for bad in ('', '  ', r'..\\a.cs', '/foo', 'z:folder', r'\\share\file', 'A/*', 'a/../b', 'a/./b', 'x\ny'):
    try:
        impact.relative_path(bad)
    except ValueError:
        continue
    raise AssertionError(bad)

assert not impact_for()[0] and not impact_for('docs/tasks.md', 'work/codex/integration/README.md')[0]
assert impact_for('tests/Reimagined.Duty.Checks/Program.cs')[0] == {'Duty'}
assert impact_for('tools/suite/impact.py')[0] == {'suite-selection'}
assert impact_for('tools/suite/check_battle_registers.py')[0] == {'battle-registers'}
assert impact_for('tools/suite/check_job_registers.py')[0] == {'job-registers'}
assert impact_for('work/codex/integration/verify_host.py')[0] == {'services'}
assert impact_for('tools/suite/impact.py', 'tests/Reimagined.Duty.Checks/Program.cs')[0] == {'suite-selection', 'Duty'}
for file in ('src/Reimagined.Domain/Rules.cs', 'src/Reimagined.Server/FieldWorld.cs',
             'src/Reimagined.OriginalFront/Program.cs', 'src/Reimagined.Runs/RunService.Quests.cs',
             'new/unknown.cs', 'work/codex/unlisted.py', 'tools/suite/unmapped.py', 'tools/suite/run.py.bak.py',
             'tests/Reimagined.Duty.Checks/Project.csproj', 'work/original-client-run/test_not_reviewed.py'):
    chosen, detail = impact_for(file)
    assert chosen == impact.REVIEWED and file in detail['fallback'], file
for file in ('work/original-client-run/content_profiles.py', 'work/original-client-run/arr_profile.py',
             'work/original-client-run/local_services.py', 'work/codex/integration/arr-continuation/continuation.py'):
    chosen, detail = impact_for(file)
    assert not detail['fallback'] and {'services', 'py:test_content_profiles.py', 'py:test_arr_profile.py'} <= chosen, file
for file in ('src/Reimagined.Runs/ExpansionQuestTrials.cs', 'work/codex/integration/scene-review-5x/clips.json'):
    assert {'services', 'Quests', 'py:test_expansion_fields.py', 'py:test_expansion_scene_proof.py'} <= impact_for(file)[0]

for file in ('src/Reimagined.Runs/ExpansionQuestTrials.Compiled.cs',
             'data/original-client/quests/expansion-routes.json', 'work/original-client-run/compiled_routes.py'):
    selected, details = impact_for(file)
    assert not details['fallback'] and {'py:test_compiled_routes.py', 'services', 'Quests'} <= selected, file
for file in ('src/Reimagined.Runs/QuestContest.cs', 'data/original-client/quest-battles/instance-qb59.json'):
    selected, details = impact_for(file)
    assert not details['fallback'] and {'py:test_qb59_contest.py', 'py:test_content_profiles.py', 'ArrCities'} <= selected, file

# Multiple changed scripts share a single import index. Follow transitive and
# cyclic imports but never execute unreviewed tests (even if the map says so).
with patch.object(run, 'front_imports', return_value={
        'foo': {'bar'}, 'bar': {'foo'}, 'test_expansion_scene_proof': {'bar'},
        'test_bridge': {'foo'}, 'test_store_overlay': {'foo'}, 'test_new': {'foo'}}) as scan:
    chosen, detail = impact_for('work/original-client-run/foo.py', 'work/original-client-run/bar.py')
    assert scan.call_count == 1 and chosen == {'py:test_expansion_scene_proof.py'}
    assert set(detail['excluded']) == {'py:test_bridge.py', 'py:test_store_overlay.py', 'py:test_new.py'}
for file in ('work/original-client-run/test_bridge.py', 'work/original-client-run/test_store_overlay.py'):
    chosen, detail = impact_for(file)
    assert 'py:' + os.path.basename(file) in detail['excluded']
    assert not any('py:' + name in chosen for name in run.PORT_TESTS + run.DESKTOP_TESTS)
with patch.object(next(s for s in every if s.name == 'Duty'), 'group', run.PORT_GROUP):
    try:
        impact_for('tests/Reimagined.Duty.Checks/Program.cs')
    except ValueError as exc:
        assert 'Duty' in str(exc)
    else:
        raise AssertionError('unsafe suite was not refused')

with patch.object(run.subprocess, 'run', side_effect=[
        SimpleNamespace(returncode=0, stdout=b'a'*40+b'\n'),
        SimpleNamespace(returncode=0, stdout=b'old name.cs\0new.cs\0'),
        SimpleNamespace(returncode=0, stdout='new.cs\0文件.py\0'.encode())]) as git:
    assert run.changed_paths('HEAD~1') == ['new.cs', 'old name.cs', '文件.py']
    assert '--end-of-options' in git.call_args_list[0].args[0]
    assert '--no-renames' in git.call_args_list[1].args[0]
    assert all('-z' in call.args[0] for call in git.call_args_list[1:])
args = SimpleNamespace(desktop=False, tier='impacted', isolated=True)
art = run.artifact_root(args, run.RESULTS)
offline = run.suites(args, run.RESULTS, lambda name: run.bin_dll(name, art))
assert all(dll.startswith(art + os.sep) for s in offline for dll in s.needs_dll)
assert {s.name for s in offline if s.env.get('REIMAGINED_SUITE_OUTPUT') == run.RESULTS} == {'Server', 'Combat'}
assert not any('REIMAGINED_SUITE_OUTPUT' in s.env for s in every)
assert next(s for s in offline if s.name == 'Server').env['FFXIV_SERVER_CHECKS_IN_PROCESS_ONLY'] == '1'
print('PASS suite selection, offline impact, stale inputs, server dependency copies and route completion guards')
