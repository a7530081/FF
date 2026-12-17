"""tools/suite/run.py: test runner for the current route (the owner's original client + the local rules host).

Tiers (work/e27/suite/README.md explains each suite in Traditional Chinese):
  server-build  offline Release build and host artifact checks only
  limsa-smoke   isolated synthetic route samples, default 0 and 7
  fast     current-route protection only (after every implementation stage)
  full     fast + the remaining current-route suites (before a commit)
  legacy   delegates to the old runner's legacy tier: sh work/e14/run-suites.sh <out> legacy (old Godot-route checks)
  impacted reviewed offline tests for --path (repeatable) or --base (default HEAD); use --list to preview
  changed  the suites that the changed paths need (git diff --name-only <base> + untracked files, map in tools/suite/map.json);
           a path the map does not know selects the whole fast tier

One incremental build of every needed .NET project into work/e27/suite/artifacts (persistent, reused between runs), then the built
test programs run directly, in parallel, with serial groups for suites that share a resource. Each suite gets its own temp dirs.
Results: work/e27/suite/results/<run>/{result.json, summary.txt, logs/<suite>.log}; results/latest-<tier>.json.
process and retry.process track the direct launcher PID and local timestamps with offset.
Nested workers can have other PIDs. Windows exit_hex is a process exit code, not necessarily an exception code.
Exit code: 0 = no real failure (flaky-pass and skip are not failures), 1 = any fail/stale/timeout/build-fail, 2 = usage / lock.
Stdlib only; run it with work/original-client-study/venv/Scripts/python.exe.

Never does: git writes, starting the game, binding 54992-54996/17431/17480 (python tests get tools/suite/pyguard on PYTHONPATH),
installs, downloads, killing processes it did not start, deleting outside work/e27/suite/{results,tmp} of its own run.
"""
import argparse
import datetime
import glob
import hashlib
import xml.etree.ElementTree as ET
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
SUITE_DIR = os.path.join(ROOT, 'work', 'e27', 'suite')
ART = os.path.join(SUITE_DIR, 'artifacts')
RESULTS = os.path.join(SUITE_DIR, 'results')
LOCK = os.path.join(SUITE_DIR, 'run.lock')
ENGINE = os.path.join(ROOT, 'work', 'engine_route')
DOTNET = os.path.join(ENGINE, 'dotnet', 'dotnet.exe')
PY = os.path.join(ROOT, 'work', 'original-client-study', 'venv', 'Scripts', 'python.exe')
FRONT = os.path.join(ROOT, 'work', 'original-client-run')
PYGUARD = os.path.join(HERE, 'pyguard')
OLD_RUNNER = os.path.join(ROOT, 'work', 'e14', 'run-suites.sh')

# --------------------------------------------------------------------------------------------------------------------------- suites
PORT_GROUP = 'loopback-ports'      # tests that pick a free port, close it and let a child bind it later (bind/close/rebind window)
PORT_TESTS = ('test_bridge.py', 'test_charamake.py', 'test_lobby_b.py', 'test_zone_c.py', 'test_e3.py', 'test_store_web.py')
DESKTOP_TESTS = ('test_store_host.py', 'test_store_overlay.py')     # open real Edge/WebView2 windows that follow a fake game window
SHIM_TESTS = ('test_bridge.py', 'test_charamake.py')               # hard-coded work/original-front-build DLL -> fresh build (pyshim.py)
RETRY_ANY = ('py:test_e3.py',)                                      # audit 5.2: random port vs reserved port; one retry
RUNS_FLAKE = 'deferred_writer_survives_process_kills_mid_write_and_replays_operations_once'   # audit 5.2: kill timing; retried only alone
ESTIMATE = {'Server': 190, 'selftest': 140, 'JobEngine': 75, 'Combat': 72, 'roles': 105, 'starters': 77, 'rotation': 44,
            'py:test_bridge.py': 43, 'py:test_e3.py': 31, 'py:test_charamake.py': 21}

LANES = [  # name, tmp env var, tmp path marker the check insists on, takes <root> arg, extra env
    ('Items', 'REIMAGINED_ITEMS_TMP', 'lane-items', False, {}),
    ('Quests', 'REIMAGINED_QUESTS_TMP', 'lane-events', False, {}),
    ('Travel', 'REIMAGINED_TRAVEL_TMP', 'lane-travel', False, {}),
    ('Duty', 'REIMAGINED_DUTY_TMP', 'duty', False, {}),
    ('Store', 'REIMAGINED_STORE_TMP', 'lane-store-impl', True, {'REIMAGINED_STORE_DATA': os.path.join(ROOT, 'data', 'original-client', 'store', 'catalogue.json')}),
    ('IntroTour', 'REIMAGINED_INTRO_TMP', 'intro-checks', True, {}),
    ('QuestTrial', 'REIMAGINED_TRIAL_TMP', 'trial-checks', True, {}),
    ('QuestRange', 'REIMAGINED_RANGE_TMP', 'range-checks', True, {}),
    ('RoomWarp', None, None, True, {}),
    ('StationTrial', 'REIMAGINED_STATION_TMP', 'station-checks', True, {}),
    ('TradeMulti', 'REIMAGINED_TRADE_TMP', 'trade-checks', True, {}),
    ('QuestVars', 'REIMAGINED_QUESTVARS_TMP', 'questvars-checks', True, {}),
]


def bin_dll(project, artifacts=ART):
    return os.path.join(artifacts, 'bin', project, 'release', project + '.dll')


def project_of(dll):
    return os.path.basename(os.path.dirname(os.path.dirname(dll)))


class Suite:
    def __init__(self, name, tier, argv, project=None, cwd=ROOT, env=None, group=None, timeout=1800, protects='', retry=None,
                 skip=None, after=None, needs_dll=()):
        self.name, self.tier, self.argv, self.project, self.cwd = name, tier, argv, project, cwd
        self.env = env or {}
        self.group, self.timeout, self.protects, self.retry, self.skip, self.after = group, timeout, protects, retry, skip, after
        self.needs_dll = tuple(needs_dll)


BRIDGE_LOGS = {'bridge-close-guard': 'bridge-close-guard', 'py:test_bridge.py': 'py_test_bridge.py'}


def check_guarded_disconnect(results, background):
    for rec in results:
        stem = BRIDGE_LOGS.get(rec['name'])
        if not stem or rec['status'] != 'pass':
            continue
        for log, lines in background.items():
            if log in (stem + '.log', stem + '.retry.log'):
                rec.update(status='fail', first=[f'Background exception in {log} at {lines}'])
                break


def suites(args, rundir, bin_dll=bin_dll):
    tmp = os.path.join(rundir, 'tmp')
    out = []

    def dotnet(name, project, tier, protects, argv=(), **kw):
        dll = bin_dll(project)
        out.append(Suite(name, tier, [DOTNET, dll] + list(argv), project=project, protects=protects, needs_dll=[dll], **kw))

    dotnet('Combat', 'Reimagined.Combat.Checks', 'fast', 'CombatWorld 規則（詠唱、狀態、坦克、治療、範圍、極限技），前端整個戰鬥模擬都用它', [ROOT])
    dotnet('Runs', 'Reimagined.Runs.Checks', 'fast', '存檔、晉升、外觀、結算只發一次、延遲寫入在程序被殺後重放', [ROOT], retry='runs-flake')
    dotnet('RoleActions', 'Reimagined.RoleActions.Checks', 'fast', 'Role action opt-in, job grants and level 12 confirmation', [ROOT])
    dotnet('JobEngine', 'Reimagined.JobEngine.Checks', 'fast', '各職業技能等級與任務鎖、威力表對 TC 表、Lv1/30/50 腳本戰鬥', [ROOT, '--isolated'])
    dotnet('JobQuests', 'Reimagined.JobQuests.Checks', 'fast', '職業任務編號與其解鎖的技能', [ROOT, '--isolated'])
    dotnet('JobProgression', 'Reimagined.JobQuestProgression.Checks', 'fast', 'Job hand-in, crystal ownership and switching', [ROOT])
    dotnet('Artisans', 'Reimagined.Artisan.Checks', 'fast', 'Trade enrollment, tools, passive field and return visits', [ROOT])
    probe = bin_dll('Reimagined.OriginalFront')
    out.append(Suite('services', 'fast', [PY, '-B', '-I', '-X', 'utf8', os.path.join(ROOT, 'work/codex/integration/verify_host.py'),
                      '--host', probe], needs_dll=[probe], group='arr-terrain',
                      protects='Isolated offline host with disabled flags, combined systems and twelve ARR selections'))
    dotnet('Server', 'Reimagined.Server.Checks', 'fast', 'Server 行程內：territory／field／pacing／limit（＋town，無旗標可關）；不跑 story 與 HTTP',
           env={'FFXIV_SERVER_CHECKS_SKIP_STORY': '1', 'FFXIV_SERVER_CHECKS_IN_PROCESS_ONLY': '1', 'FFXIV_SERVER_CHECKS_SKIP_WALK': '1',
                'FFXIV_SERVER_CHECKS_PARALLEL': os.environ.get('SUITE_PARALLEL_SERVER', '0')})
    for name, var, marker, rootarg, extra in LANES:
        env = dict(extra)
        if var:
            # each check refuses a path without its marker; a per-run dir keeps two runs (and run-suites.sh) apart
            env[var] = os.path.join(tmp, 'lane', name, 'tmp', marker) + os.sep
        dotnet(name, 'Reimagined.%s.Checks' % name, 'fast', LANE_TEXT.get(name, ''), [ROOT] if rootarg else [], env=env)
    overlays = dict.fromkeys(('OF_MRD_CLASS_SPEC', 'OF_GLA_SPEC_OVERLAY', 'OF_ARC_SPEC_OVERLAY',
                              'OF_THM_SPEC_OVERLAY', 'OF_CNJ_SPEC_OVERLAY'), '1')
    for name in ('RotationMRD', 'RotationGLA', 'ArcRotation', 'ThmRotation', 'CnjRotation'):
        for suffix, flags in (('', {}), ('-enabled', overlays)):
            dotnet(name + suffix, 'Reimagined.%s.Checks' % name, 'fast', 'Offline rotation rules ' + name + suffix,
                   [ROOT], env=flags)
    dotnet('overlay-pacing', 'Reimagined.Server.Checks', 'fast', 'Pacing checks with job loader overrides',
           env={**overlays, 'FFXIV_SERVER_CHECKS_IN_PROCESS_ONLY': '1', 'FFXIV_SERVER_CHECKS_ONLY_PACING': '1'})
    dotnet('LancerRotation', 'Reimagined.LancerRotation.Checks', 'fast', 'Offline LancerRotation rules', [ROOT],
           env={'TEMP': os.path.abspath(rundir), 'TMP': os.path.abspath(rundir)})
    dotnet('PglRotation', 'Reimagined.PglRotation.Checks', 'fast', 'Offline PglRotation rules', [ROOT],
           env={'TEMP': os.path.abspath(rundir), 'TMP': os.path.abspath(rundir)})
    dotnet('ArcanistRotation', 'Reimagined.ArcanistRotation.Checks', 'fast', 'Offline ArcanistRotation rules', [ROOT],
           env={'TEMP': os.path.abspath(rundir), 'TMP': os.path.abspath(rundir)})
    dotnet('selftest', 'Reimagined.OriginalFront', 'fast', '規則主機本體自我測試（怪物、數值、野外戰鬥、任務、副本、開場離場、道具欄、傳送、商城）',
           ['--self-test', '--project-root', ROOT],
           env={'SUITE_TRACE_E12': os.environ.get('SUITE_TRACE_E12', '0'),
                'SUITE_COMPARE_E12': os.environ.get('SUITE_COMPARE_E12', '0'),
                'OF_PARALLEL_WALK_GRAPH': os.environ.get('SUITE_PARALLEL_WALK', '0')})
    dotnet('route-rotation', 'Reimagined.RouteRotation', 'fast', '新：起始職業以前端實際的 OriginalKit＋SpecRotations＋client-timed 路徑自動施放的合法性',
           [ROOT, os.path.join(rundir, 'route-rotation.json')])
    host = bin_dll('Reimagined.ReplayHost')
    out.append(Suite('replay-host', 'fast', [PY, '-B', os.path.join(FRONT, 'test_live_replay_host.py')], cwd=FRONT,
                     env={'FFXIV_REPLAYHOST_DLL': host, 'REPLAY_ALLOW_STALE': '1', 'REPLAY_PROJECT_ROOT': ROOT, 'REPLAY_FRONT_DIR': FRONT},
                     protects='新：真規則主機（stdio，無埠）重放開場→66130 接取／回報→66105 入門任務目標計數', needs_dll=[host],
                     after='replay-host'))
    out.append(Suite('replay-kit', 'fast', [PY, '-B', os.path.join(FRONT, 'test_real_host_kit.py')], cwd=FRONT,
                     env={'REPLAY_PROJECT_ROOT': ROOT, 'REPLAY_FRONT_DIR': FRONT}, protects='新：重放工具本身（不開主機），含與 test_live_replay.py 封包一致'))
    front = bin_dll('Reimagined.OriginalFront')
    for path in sorted(os.listdir(FRONT)):
        if not (path.startswith('test_') and path.endswith('.py')):
            continue
        if path in ('test_live_replay_host.py', 'test_real_host_kit.py'):
            continue  # Covered by the two explicit suites above, with the built host.
        argv = [PY, '-B', os.path.join(HERE, 'pyshim.py'), path] if path in SHIM_TESTS else [PY, '-B', path]
        skip = None
        if path == 'test_e3.py' and args.desktop:
            argv.append('--desktop')
        if path in DESKTOP_TESTS and not args.desktop:
            skip = 'opens real desktop windows (Edge/WebView2 following a fake game window); run with --desktop'
        out.append(Suite('py:' + path, 'fast', argv, cwd=FRONT, env={'SUITE_FRONT_DLL': front} if path in SHIM_TESTS else {},
                         group=PORT_GROUP if path in PORT_TESTS else None, timeout=1800, skip=skip,
                         retry='any' if 'py:' + path in RETRY_ANY else None, needs_dll=[front] if path in SHIM_TESTS else (),
                         protects=PY_TEXT.get(path, '前端模組 %s 的封包與流程' % path[5:-3])))
        if path == 'test_bridge.py':
            out.append(Suite('bridge-close-guard', 'full', argv, cwd=FRONT, group=PORT_GROUP,
                             env={'SUITE_FRONT_DLL': front, 'OF_COMBAT_CLOSE_GUARD': '1'},
                             needs_dll=[front], protects='Opt-in disconnect with pending combat timers'))
    out.append(Suite('suite-selection', 'fast', [PY, '-B', os.path.join(HERE, 'check_selection.py')],
                     protects='Changed-path coverage and explicit suite selection'))
    out.append(Suite('blue-book', 'fast', [PY, '-I', '-B', '-X', 'utf8', os.path.join(FRONT, 'e27_blue_mage_test.py')],
                     protects='Inert spell catalogue and synthetic unlock replay'))
    out.append(Suite('arr-fixtures', 'fast', [PY, '-I', '-B', '-X', 'utf8',
                     'work/codex/takeover3/replay-msq/verify.py', 'tests/fixtures/e28-replay'],
                     protects='298 offline MSQ fixtures, transitions and mutation tests'))
    for check in (
        ('tools/e28/check_enc_arr_d1.py', False),
        ('tools/e28/check_enc_arr_d2.py', True),
        ('tools/e28/enc_arr_d3/check_enc_arr_d3.py', True),
        ('tools/e28/check_enc_arr_d4.py', True),
        ('tools/quest-battles/blk_qb_enemies/check_blk_qb_enemies.py', True),
        ('tools/quest-battles/e28_arr_qb/check_e28_arr_qb.py', True),
        ('tools/e27/check_enc_x2_d1.py', False),
        ('tools/e28/enc_x2_d2/check_enc_x2_d2.py', True),
    ):
        path, negative = check
        name = os.path.basename(path)[6:-3].replace('_', '-')
        out.append(Suite(name, 'fast', [PY, '-I', '-B', '-X', 'utf8', path] + (['--selftest'] if negative else []),
                         protects='Encounter data and original table consistency: ' + name))
    for name, folder, switches in (
            ('expansion-definitions', 'xdef-audit', ['--check', '--selftest']),
            ('expansion-territories', 'xter-audit', ['--check', '--selftest']),
            ('job-kit-data', 'kit-audit', ['--tree', ROOT])):
        out.append(Suite(name, 'fast', [PY, '-I', '-B', '-X', 'utf8',
                         'work/codex/takeover3/' + folder + '/prepare.py', *switches],
                         timeout=900, protects='Offline candidate consistency: ' + name))
    for key, tool in (('arr-gridania', 'arr-gridania/verify.py'),
                      ('arr-battle-coverage', 'arr-battle-coverage/audit.py')):
        out.append(Suite(key, 'fast', [PY, '-I', '-B', '-X', 'utf8', 'work/codex/takeover3/' + tool],
                         protects='ARR battle placement and registration checks'))
    for key, script in (('arr-fork-sources', 'check_fork'), ('arr-fork', 'fork'),
                        ('arr-banquet', 'banquet'), ('arr-hope', 'hope'), ('hw-gateway', 'gateway')):
        switches = [] if script == 'check_fork' else ['--check']
        out.append(Suite(key, 'fast', [PY, '-I', '-B', '-X', 'utf8',
                         'work/codex/takeover3/arr-crystal/' + script + '.py', *switches],
                         protects='ARR 2.55 and HW gateway placements, handoff and scene data'))
    for name, tier, switches in (('hw-patrol-data', 'fast', ['--check']), ('hw-patrol-replay', 'full', [])):
        out.append(Suite(name, tier, [PY, '-I', '-B', '-X', 'utf8',
                         'work/codex/takeover3/arr-crystal/check_patrol.py', *switches],
                         protects='HW branch prerequisites, patrol groups and isolated synthetic handoff'))
    out.append(Suite('registration-audit', 'fast', [PY, '-I', '-B', '-X', 'utf8',
                     'work/codex/takeover3/arr-status/coverage.py', '--check'],
                     protects='Quest identities and duty files versus the current front loader'))
    out.append(Suite('arr-status', 'fast', [PY, '-I', '-B', '-X', 'utf8',
                     'work/codex/takeover3/arr-status/recompute.py', '--check'],
                     protects='ARR status and three city station consistency'))
    dotnet('ArrLimsa', 'Reimagined.ArrLimsa.Checks', 'fast', 'Limsa class routes with optional ACN trial',
           [ROOT, os.path.abspath(tmp)])
    limsa_project = 'Reimagined.ArrLimsa.Checks'
    out.append(Suite('arr-limsa-errors', 'fast', [PY, '-B', os.path.join(HERE, 'check_city_errors.py'),
                     '--limsa', DOTNET, bin_dll(limsa_project), os.path.abspath(tmp)],
                     project=limsa_project, needs_dll=[bin_dll(limsa_project)],
                     protects='Limsa probe reports a handled failure with PID and stack'))
    # Both large routes spawn terrain workers. Overlap can starve timed route generation.
    terrain_group = 'arr-terrain' if getattr(args, 'parallel_offline', False) else None
    city_project = 'Reimagined.ArrCities.Checks'
    out.append(Suite('arr-round2', 'fast', [PY, '-I', '-B', '-X', 'utf8', 'tests/ArrRound2/check.py',
                     DOTNET, os.path.abspath(tmp)], timeout=600,
                     protects='Check duty/quest pairs, isolated bindings and handled .NET probe failures'))
    out.append(Suite('arr-worker-errors', 'fast', [PY, '-B', os.path.join(HERE, 'check_city_errors.py'),
                     DOTNET, bin_dll(city_project), os.path.abspath(tmp)], project=city_project, needs_dll=[bin_dll(city_project)],
                     protects='Worker failure propagation before route coverage checks'))
    duty_probe = dict(OF_DUTY_HP_REFERENCE='1', OF_DUTY_HP_ESTIMATES='1', OF_DUTY_HP_HISTORICAL='1',
                      OF_DUTY_CAST_TRIAL='1', OF_DUTY_COMPANION_DODGE='1', OF_COPPERBELL_ARENA='1')
    for name, mode, why in [('ArrDutyHp', '--duty-hp', 'Validate reference/estimate switches, cover, synchronized parties and trial credit'),
                            ('ArrDutyOpeners', '--duty-openers', 'Two synthetic parties through the first three duties and the town follow-up')]:
        dotnet(name, city_project, 'fast', why, [ROOT, os.path.abspath(tmp), mode],
               group=terrain_group, env=duty_probe.copy())
    # Explicit opt-in only. The ordinary continuous run retains the default balance.
    dotnet('ArrDutyContinuous', city_project, 'extra', 'Twelve synthetic routes with seven HP, cast and defeat checks each',
           [ROOT, os.path.abspath(tmp), '--parallel-limsa' if getattr(args, 'parallel_offline', False) else '--limsa-continuous'],
           group=terrain_group, env=duty_probe.copy(), timeout=3600)
    out.append(Suite('duty-hp-evidence', 'fast',
                     [PY, '-B', '-m', 'unittest', 'discover', '-s', os.path.join(ROOT, 'work', 'codex', 'takeover3', 'duty-hp')],
                     protects='Reference identity, holds, actor bounds and independent estimates'))
    dotnet('ArrCities', 'Reimagined.ArrCities.Checks', 'fast', 'Synthetic city routes without prerequisite grants',
           [ROOT, os.path.abspath(tmp)] + (['--parallel-cities'] if getattr(args, 'parallel_offline', False) else []), group=terrain_group)
    for half, name in enumerate(('ArrFrost', 'ArrFrostAlt')):
        dotnet(name, 'Reimagined.ArrCities.Checks', 'fast', '69421 through 67119 after synthetic 66984, four starting classes per half',
               [ROOT, os.path.abspath(tmp), ('--parallel-' if getattr(args, 'parallel_offline', False) else '--')
                + ('frost' if half==0 else 'frost-alt')])
    dotnet('ArrUprising', 'Reimagined.ArrCities.Checks', 'fast', '69419 seven field enemies and follow-up',
           [ROOT, os.path.abspath(tmp), '--uprising'])
    dotnet('ArrUnrest', 'Reimagined.ArrCities.Checks', 'fast', '66979 two guards, targeted soothe, four rewards',
           [ROOT, os.path.abspath(tmp), '--unrest'])
    dotnet('ArrUnderground', 'Reimagined.ArrCities.Checks', 'fast', '66898 to 66979 after synthetic 66897, letter and seven reward choices',
           [ROOT, os.path.abspath(tmp), '--underground'])
    dotnet('ArrGates', 'Reimagined.ArrCities.Checks', 'fast', '66895 four gate routes, nine field kills and three rewards through 66896',
           [ROOT, os.path.abspath(tmp), '--gates'])
    dotnet('ArrScouts', 'Reimagined.ArrCities.Checks', 'fast', '66894 medicine, three field deaths, two recoveries and four rewards',
           [ROOT, os.path.abspath(tmp), '--scouts'])
    dotnet('ArrCaravan', 'Reimagined.ArrCities.Checks', 'fast', '66888 drivers, lookout, field and four rewards through 66892',
           [ROOT, os.path.abspath(tmp), '--caravan'])
    dotnet('ArrInquiry', 'Reimagined.ArrCities.Checks', 'fast', '66883 rotated range, deliveries and six orders through 69417',
           [ROOT, os.path.abspath(tmp), '--inquiry'])
    dotnet('ArrCrystalTheft', 'Reimagined.ArrCities.Checks', 'fast', '66882 watch, four distinct spawns and three rewards',
           [ROOT, os.path.abspath(tmp), '--crystal-theft'])
    dotnet('ArrMission', 'Reimagined.ArrCities.Checks', 'fast', '69415 legacy conflict and all four rewards',
           [ROOT, os.path.abspath(tmp), '--mission'])
    dotnet('ArrWhiteTrail', 'Reimagined.ArrCities.Checks', 'fast', '66727 through 66896 after synthetic 66726',
           [ROOT, os.path.abspath(tmp), '--white-trail'])
    dotnet('ArrChase', 'Reimagined.ArrCities.Checks', 'fast', '2.1 Chase through 66725',
           [ROOT, os.path.abspath(tmp), '--chase'])
    dotnet('ArrJoin', 'Reimagined.ArrCities.Checks', 'fast', 'Both branches, recovery, lily, Manor and Limsa',
           [ROOT, os.path.abspath(tmp), '--join'])
    dotnet('ArrFloating', 'Reimagined.ArrCities.Checks', 'fast', 'Medrod, Ziz, search and five crystals',
           [ROOT, os.path.abspath(tmp), '--floating'])
    dotnet('ArrWilred', 'Reimagined.ArrCities.Checks', 'fast', '66318 clues, trade, QB58 and return',
           [ROOT, os.path.abspath(tmp), '--wilred'])
    dotnet('ArrAmbush', 'Reimagined.ArrCities.Checks', 'fast', '66311 to 66314 rescue, letter, interviews and two attackers',
           [ROOT, os.path.abspath(tmp), '--ambush'])
    dotnet('ArrBeacon', 'Reimagined.ArrCities.Checks', 'fast', '66292 beacon through 66310 antelope trades',
           [ROOT, os.path.abspath(tmp), '--beacon'])
    out.append(Suite('arr-merchant', 'fast', [PY, '-I', '-B', '-X', 'utf8', 'tools/quest_e27b/test_e27b.py'],
                     env={'E27B_MERGED': '1', 'E27B_REPO_ROOT': ROOT,
                          'E27B_DEFS': os.path.join(ROOT, 'data/original-client/quests/e27-b')},
                     protects='66284 pre-merge regression and registered merchant scenes'))
    dotnet('ArrLetter', 'Reimagined.ArrCities.Checks', 'fast', '66280 and 66282 lookout, letter, Sands arrival and bridge interviews',
           [ROOT, os.path.abspath(tmp), '--letter'])
    dotnet('ArrToto', 'Reimagined.ArrCities.Checks', 'fast', '66050 Toto-Rak final, exit, return scene and 66279 handoff',
           [ROOT, os.path.abspath(tmp), '--toto'])
    dotnet('ArrPursuit', 'Reimagined.ArrCities.Checks', 'fast', '69398 field guard, QB13, retry and report',
           [ROOT, os.path.abspath(tmp), '--pursuit'])
    dotnet('ArrSurvey', 'Reimagined.ArrCities.Checks', 'fast', '66274 five searches, two ambushes, survivors and report',
           [ROOT, os.path.abspath(tmp), '--survey'])
    dotnet('ArrWine', 'Reimagined.ArrCities.Checks', 'fast', '69397 and 66273 ambient kills and two measured trade counts',
           [ROOT, os.path.abspath(tmp), '--wine'])
    dotnet('ArrKeepsake', 'Reimagined.ArrCities.Checks', 'fast', '69396 egg and earring trades, reload and reward choices',
           [ROOT, os.path.abspath(tmp), '--keepsake'])
    dotnet('ArrTavern', 'Reimagined.ArrCities.Checks', 'fast', '69395 inventory, targeted item use, recovery and report',
           [ROOT, os.path.abspath(tmp), '--tavern'])
    dotnet('ArrClaxio', 'Reimagined.ArrCities.Checks', 'fast', '66260 QB57 waves, retries, return and 66261 handoff',
           [ROOT, os.path.abspath(tmp), '--claxio'])
    dotnet('ArrSupply', 'Reimagined.ArrCities.Checks', 'fast', '66255 interviews, field combat, trade and reload',
           [ROOT, os.path.abspath(tmp), '--supply'])
    dotnet('ArrMushrooms', 'Reimagined.ArrCities.Checks', 'fast', '69394 five objectives in every order, field combat, trade and reload',
           [ROOT, os.path.abspath(tmp), '--mushrooms'])
    dotnet('ArrForestSites', 'Reimagined.ArrCities.Checks', 'fast', '69394 isolated field deaths and mushroom ground checks',
           [ROOT, os.path.abspath(tmp), '--forest-sites'])
    dotnet('ArrContact', 'Reimagined.ArrCities.Checks', 'fast', 'First Contact, gift trade, reward choices and three sylph dances',
           [ROOT, os.path.abspath(tmp), '--contact'])
    dotnet('ArrMilkroot', 'Reimagined.ArrCities.Checks', 'fast', 'Hawthorne greetings, liquid use, field defeat and milkroot delivery',
           [ROOT, os.path.abspath(tmp), '--milkroot'])
    dotnet('ArrCompanies', 'Reimagined.ArrCities.Checks', 'fast', 'Three company rescues, retries, membership and branch locks',
           [ROOT, os.path.abspath(tmp), '--companies'])
    dotnet('ArrSpeeches', 'Reimagined.ArrCities.Checks', 'fast', '66047 three city speeches, all orders, reload and report',
           [ROOT, os.path.abspath(tmp), '--speeches'])
    dotnet('ArrLimsaContinuous', 'Reimagined.ArrCities.Checks', 'fast', 'Resume saved characters through 65879, speeches, all three company branches, Manor, Bray, candidate Titan, rider, cargo, houses, vigil, clues and inquest, meals, snow, letter, QB61, Stone Vigil and crystals and QB86 and guardian, Garuda and counterattack through the cave, both branches, the fort and council 66058 (candidate QB57 and QB58 names)',
           [ROOT, os.path.abspath(tmp), '--parallel-limsa' if getattr(args, 'parallel_offline', False) else '--limsa-continuous'], group=terrain_group)
    dotnet('ArrIfrit', 'Reimagined.ArrCities.Checks', 'fast', '65879 ambush, captive briefing, Ifrit and report',
           [ROOT, os.path.abspath(tmp), '--ifrit'])
    dotnet('ArrExchange', 'Reimagined.ArrCities.Checks', 'fast', '65808 two different trade items, room and reload after turn-in',
           [ROOT, os.path.abspath(tmp), '--exchange'])
    dotnet('ArrDisguise', 'Reimagined.ArrCities.Checks', 'fast', '66110 outfit capacity, five interviews and report',
           [ROOT, os.path.abspath(tmp), '--disguise'])
    dotnet('ArrCampRescue', 'Reimagined.ArrCities.Checks', 'fast', '66157 actual ambush deaths and 66158 leaflet chain',
           [ROOT, os.path.abspath(tmp), '--camp-rescue'])
    dotnet('ArrBurial', 'Reimagined.ArrCities.Checks', 'fast', '66156 overlapping objects, item use, reload and reward choices',
           [ROOT, os.path.abspath(tmp), '--burial'])
    dotnet('ArrRecovery', 'Reimagined.ArrCities.Checks', 'fast', '66154 site orders, encounter deaths, trade and 66155',
           [ROOT, os.path.abspath(tmp), '--recovery'])
    dotnet('ArrCopperbell', 'Reimagined.ArrCities.Checks', 'fast', 'Three dungeons, camp, QB45, Ifrit, speeches, membership, milkroot, sylph dances and forest objectives',
           [ROOT, os.path.abspath(tmp), '--parallel-copperbell' if getattr(args, 'parallel_offline', False) else '--copperbell'], group=terrain_group)
    dotnet('ArrTamTara', 'Reimagined.ArrCities.Checks', 'fast', 'Carry Sastasha party through 66213, field credit and 66214',
           [ROOT, os.path.abspath(tmp), '--tam-tara'])
    dotnet('ArrSastasha', 'Reimagined.ArrCities.Checks', 'fast', 'Trial 65781, entrance follow, field boss and quest award',
           [ROOT, os.path.abspath(tmp), '--sastasha'])
    dotnet('ArrUldahShadow', 'Reimagined.ArrCities.Checks', 'fast', 'Ul dah shadow, banquet, envoy flights, letters and sea work',
           [ROOT, os.path.abspath(tmp), '--uldah-shadow'])
    dotnet('ArrUldahCaptain', 'Reimagined.ArrCities.Checks', 'fast', 'Uldah captain battle, ally, return and dispatch',
           [ROOT, os.path.abspath(tmp), '--uldah-captain'])
    dotnet('ArrUldahCookie', 'Reimagined.ArrCities.Checks', 'fast', 'Uldah deliveries and trial golem battle',
           [ROOT, os.path.abspath(tmp), '--uldah-cookie'])
    dotnet('ArrUldahStone', 'Reimagined.ArrCities.Checks', 'fast', 'Three malachite sites, field ambushes and report',
           [ROOT, os.path.abspath(tmp), '--uldah-stone'])
    dotnet('ArrUldahOre', 'Reimagined.ArrCities.Checks', 'fast', 'Uldah ore placement and three quest enemies',
           [ROOT, os.path.abspath(tmp), '--uldah-ore'])
    dotnet('ArrLimsaEnvoy', 'Reimagined.ArrCities.Checks', 'fast', 'Envoy boarding, letters and convergence',
           [ROOT, os.path.abspath(tmp), '--limsa-envoy'])
    dotnet('ArrLimsaQB36', 'Reimagined.ArrCities.Checks', 'fast', 'Swiftperch letter, instance and dinner invitation',
           [ROOT, os.path.abspath(tmp), '--limsa-qb36'])
    dotnet('ArrLimsaQB24', 'Reimagined.ArrCities.Checks', 'fast', 'Victory shipyard guards, battle and report',
           [ROOT, os.path.abspath(tmp), '--limsa-qb24'])
    dotnet('ArrLimsaShip', 'Reimagined.ArrCities.Checks', 'fast', 'Three independent ship parts and field guards',
           [ROOT, os.path.abspath(tmp), '--limsa-ship'])
    dotnet('ArrLimsaLight', 'Reimagined.ArrCities.Checks', 'fast', 'Lighthouse placement, dedicated field enemy and handover',
           [ROOT, os.path.abspath(tmp), '--limsa-light'])
    dotnet('ArrLimsaQB29', 'Reimagined.ArrCities.Checks', 'fast', 'Limsa QB29 combat, return, reward and reload',
           [ROOT, os.path.abspath(tmp), '--limsa-qb29'])
    out.append(Suite('arr-fade-exits', 'fast', [PY, '-I', '-B', '-X', 'utf8',
                     'work/codex/takeover3/arr-status/fade_exits.py'],
                     protects='ARR fade order at normal returns, skips and cancellations'))
    out.append(Suite('arr-escort', 'fast', [PY, '-I', '-B', '-X', 'utf8',
                     'work/codex/takeover3/arr-post-chase/route.py'],
                     protects='66726 guard ownership, transformed ranges, arrival and CFC 66 return'))
    out.append(Suite('arr-offers', 'fast', [PY, '-I', '-B', '-X', 'utf8',
                     'work/codex/takeover3/arr-cities/offer_check.py'],
                     protects='Front-only city offer checks for eight starting classes and opt-in city profiles'))
    out.append(Suite('arr-entry', 'fast', [PY, '-I', '-B', '-X', 'utf8',
                     'work/codex/takeover3/arr-gridania/entry_check.py'],
                     protects='QB11 and QB35 native prerequisites and data gaps'))
    dotnet('KitHooks', 'Reimagined.E28KitHooks.Checks', 'fast', 'Detached failure and combined opt-in job checks',
           [ROOT, os.path.abspath(tmp)])
    dotnet('GeometrySynthetic', 'Reimagined.Geometry.Checks', 'fast', 'Wall-plane and flood selection checks',
           ['--synthetic'], env={'FFXIV_GEOMETRY_FULL': '1'})
    out.append(Suite('walk-arr-fake', 'fast', [PY, '-I', '-B', '-X', 'utf8', 'tools/claude/walk_arr/check_walk_arr.py'],
                     protects='Fake host walk and test aid boundaries'))
    dotnet('travel-wire', 'Reimagined.TravelChecks', 'fast', 'Travel and optional system guards', [ROOT],
           env={'TEMP': os.path.abspath(rundir), 'TMP': os.path.abspath(rundir)})
    dotnet('Crafting', 'Reimagined.Crafting.Checks', 'fast', 'Blacksmith recipe transaction rules',
           [os.path.join(ROOT, 'data/original-client/systems/crafting/recipes.sample.json')])
    dotnet('ManualCraft', 'Reimagined.ManualCraft.Checks', 'fast', 'Opt-in manual craft, inventory rollback and replay', [ROOT])
    out.append(Suite('craft-replay', 'fast', [PY, '-B', 'work/original-client-run/e27_crafting_replay.py', '--applied'],
                     protects='Crafting front and static bridge registration'))
    exd = (os.environ.get('E27_TC_EXD') or os.environ.get('TC_EXD')
           or os.path.join(tc_root(), '素材提取', 'named_tables', 'exd'))
    out.append(Suite('solo-catalogs', 'fast', [PY, '-I', '-B', '-X', 'utf8',
                     'work/codex/takeover3/pack-python/verify.py', '--installed'],
                     env={'E27_TC_EXD': exd}, protects='Housing, Gold Saucer and repair reference checks'))
    dotnet('Gathering', 'Reimagined.Gathering.Checks', 'fast', 'Static gathering points and journal')
    dotnet('AdaptMail', 'Reimagined.AdaptMail.Checks', 'fast', 'Synthetic mailbox isolation and claims',
           env={'REIMAGINED_PROJECT': ROOT, 'REIMAGINED_MAIL_DUMP': '',
                'REIMAGINED_MAIL_TMP': os.path.join(tmp, 'adapt-mail')})
    for suffix in ('', '.Glue'):
        dotnet('AdaptMarket' + suffix, 'Reimagined.E27AdaptMarket' + suffix + '.Checks', 'fast',
               'Synthetic market state and inventory',
               env={'E27_MARKET_ROOT': ROOT, 'E27_MARKET_DATA_ROOT': ROOT,
                    'E27_MARKET_TMP': os.path.join(tmp, 'adapt-market' + suffix)})
    out.append(Suite('glamour-wire', 'fast', [PY, '-I', '-B', '-X', 'utf8',
                     os.path.join(FRONT, 'e27_glamour_test.py'), '--applied'], protects='Installed glamour hooks and default parity'))
    dotnet('journals', 'Reimagined.JournalChecks', 'fast', 'Isolated leve and FATE catalog replay', [ROOT])
    out.append(Suite('fate-overlap', 'fast', [PY, '-I', '-B', '-X', 'utf8',
                     'data/original-client/e27-sys-fates/check_overlap.py'], protects='Regional FATE overlaps and refusal tests'))
    for script in ('e27_weather_time_check', 'e27_loot_coffers_test', 'e27_loot_coffers_check',
                   'e27_fates_replay_test', 'e27_leves_replay', 'e27_chocobo_companion_check',
                   'e27_chocobo_companion_replay', 'e27_repair_materia_test', 'e27_retainers_test',
                   'e27_treasure_hunt_test', 'e27_beast_tribes_test', 'e27_collections_check',
                   'e27_achievements_check', 'e27_emotes_test', 'e27_npc_check', 'e27_fishing_replay_test',
                   'e27_gathering_test_wire', 'e27_crafting_replay', 'e27_gold_saucer_test',
                   'e27_housing_replay_check', 'e27_mounts_minions_replay_test',
                   'e27_mounts_minions_hook_test', 'e27_shops_replay_test'):
        installed = script in ('e27_gathering_test_wire', 'e27_crafting_replay', 'e27_shops_replay_test')
        argv = [PY, '-I', '-B', '-X', 'utf8', os.path.join(FRONT, script + '.py')]
        out.append(Suite(script, 'fast', argv + (['--applied'] if installed else []),
                         protects='Offline replay and local data consistency: ' + script))
    out.append(Suite('travel-isolation', 'fast', [PY, '-B', '-X', 'utf8', 'work/codex/takeover3/check_travel_isolation.py'],
                     protects='Travel snapshot delivery across login, zoning and selection changes'))
    out.append(Suite('combat-close', 'fast', [PY, '-B', 'work/codex/takeover3/check_combat_close.py'],
                     protects='Deferred combat events before and after connection close'))
    out.append(Suite('battle-registers', 'fast', [PY, '-B', 'tools/suite/check_battle_registers.py'],
                     protects='Coverage, closed status and boundary ownership of 97 battle candidates'))
    out.append(Suite('job-registers', 'fast', [PY, '-B', 'tools/suite/check_job_registers.py'],
                     protects='Class, job and trade capability snapshots and isolated candidate registrations'))
    out.append(Suite('check_travel_data', 'fast', [PY, '-B', 'tools/original-client/travel/check_travel_data.py'], protects='旅行資料表自洽'))
    out.append(Suite('check_duty_data', 'fast', [PY, '-B', 'tools/check_duty_data.py'], protects='副本資料表自洽'))
    # full = fast + these
    jobsim = 'Reimagined.JobSim'
    dotnet('validate-jobs', jobsim, 'fast', 'Validate job catalog and level tables', ['validate', ROOT])
    for mode, text in (('rotation', 'JobSim THM/BLM 凍結輪替（舊 planner：FullKit、SpecRotations 關）'),
                       ('roles', 'JobSim 坦克／治療凍結輪替（舊 planner）'), ('starters', 'JobSim 起始職業凍結輪替與可招募（舊 planner）')):
        dll = bin_dll(jobsim)
        out.append(Suite(mode, 'full', [DOTNET, dll, mode, ROOT], project=jobsim, protects=text, needs_dll=[dll],
                         env={'REIMAGINED_JOBSIM_OUTPUT': os.path.abspath(rundir)}))
    # extra (only with --only Geometry): not in the old routine run, 8+ min, and its real-data cases include non-2.0 maps (a2f1 fails today)
    dotnet('Geometry', 'Reimagined.Geometry.Checks', 'extra', '幾何（碰撞、樓梯、卡點）；Combat 引用 Geometry，前端移動與碰撞都經過它')
    tables = 'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd'
    out.append(Suite('check_enemy_names', 'full', [PY, '-B', 'check_enemy_names.py'], cwd=os.path.join(ROOT, 'tools', 'job_audit'),
                     protects='可玩怪物名稱逐字對 TC BNpcName（AGENTS.md 規定）',
                     skip=None if os.path.isdir(tables) else 'the TC sheet export is absent: ' + tables))
    if getattr(args, 'tier', None) == 'impacted':
        for suite in out:
            if suite.name in ('Server', 'Combat'):
                suite.env['REIMAGINED_SUITE_OUTPUT'] = os.path.abspath(rundir)
    return out


LANE_TEXT = {
    'Items': '背包與物品：堆疊、雙手武器、裝備欄', 'Quests': '可玩任務的接取、計數器、完成與獎勵', 'Travel': '以太之光、換區線、坐騎、費用',
    'Duty': '副本報名、入場、頭目、通關、寶箱、離開', 'Store': '商城目錄品項、名稱、解鎖、套裝', 'IntroTour': '冒險者入門七個任務的表與開關',
    'QuestTrial': '試玩任務開關（預設不進正式目錄）', 'QuestRange': '任務範圍事件表與開關', 'RoomWarp': '室內房門傳送目的地在碰撞面上',
    'QuestVars': '任務變數同步及關閉時輸出比對',
    'StationTrial': '站點試玩任務與敵人事件開關', 'TradeMulti': '多件交付任務',
}
PY_TEXT = {
    'test_bridge.py': '前端＋真規則主機（新建置的 DLL，經 pyshim）連線走通', 'test_charamake.py': '選角與規則主機（新建置的 DLL，經 pyshim）',
    'test_live_replay.py': '擁有者實測封包重放（模型）', 'test_e3.py': '區伺服器 E3 流程（隨機埠，已知偶發：重試一次）',
}


# --------------------------------------------------------------------------------------------------------------------------- env
def tc_root():
    parent = os.path.dirname(ROOT)
    return os.environ.get('E27_TC') or (parent if os.path.basename(parent).casefold() == 'final fantasy xiv tc'
                                        else os.path.join(parent, 'FINAL FANTASY XIV TC'))


def base_env():
    env = {k: v for k, v in os.environ.items() if not (k.startswith('OF_') or k.startswith('REPLAY_') or k.startswith('FFXIV_')
                                                       or k.startswith('SUITE_') or k.startswith('REIMAGINED_'))}
    env.update(DOTNET_CLI_HOME=os.path.join(ENGINE, 'dotnet-home'), NUGET_PACKAGES=os.path.join(ENGINE, 'nuget'),
               MSBuildEnableWorkloadResolver='false', DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1', PYTHONIOENCODING='utf-8',
               PYTHONDONTWRITEBYTECODE='1')
    env['PYTHONPATH'] = PYGUARD
    env['E27_TC'] = tc_root()
    sheets = os.path.join(tc_root(), '素材提取', 'named_tables', 'exd')
    if not any(env.get(key) for key in ('E27_EXD', 'TC_EXD', 'E27_TC_EXD')):
        env['TC_EXD'] = sheets
    tables = os.path.join(os.path.dirname(tc_root()), 'nj4h96', 'tables')
    if os.path.isdir(tables):
        env.setdefault('E27_TABLES', tables)
    return env


# --------------------------------------------------------------------------------------------------------------------------- build
_CSPROJ = {}


def all_csproj():
    if _CSPROJ:
        return _CSPROJ
    found = _CSPROJ
    for top in ('src', 'tests', os.path.join('tools', 'suite', 'tests')):
        for d, dirs, files in os.walk(os.path.join(ROOT, top)):
            dirs[:] = [x for x in dirs if x not in ('bin', 'obj', '__pycache__')]
            for f in files:
                if f.endswith('.csproj'):
                    # The integrated host supersedes the earlier extracted copy.
                    if f == 'Reimagined.ReplayHost.csproj' and top != 'tests':
                        continue
                    found[f[:-7]] = os.path.join(d, f)
    return found


def write_sln(projects, path):
    """a plain solution file (no tool needed): every listed project, Debug/Release Any CPU"""
    kind = '{FAE04EC0-301F-11D3-BF4B-00C04F79EFBC}'
    lines = ['', 'Microsoft Visual Studio Solution File, Format Version 12.00', '# Visual Studio Version 17',
             'VisualStudioVersion = 17.0.31903.59', 'MinimumVisualStudioVersion = 10.0.40219.1']
    ids = {}
    for name, csproj in sorted(projects.items()):
        g = '{%s}' % str(uuid.uuid5(uuid.NAMESPACE_URL, 'reimagined-suite/' + name)).upper()
        ids[name] = g
        rel = os.path.relpath(csproj, os.path.dirname(path)).replace('/', '\\')
        lines += ['Project("%s") = "%s", "%s", "%s"' % (kind, name, rel, g), 'EndProject']
    lines += ['Global', '\tGlobalSection(SolutionConfigurationPlatforms) = preSolution', '\t\tDebug|Any CPU = Debug|Any CPU',
              '\t\tRelease|Any CPU = Release|Any CPU', '\tEndGlobalSection', '\tGlobalSection(ProjectConfigurationPlatforms) = postSolution']
    for name in sorted(ids):
        for c in ('Debug', 'Release'):
            lines += ['\t\t%s.%s|Any CPU.ActiveCfg = %s|Any CPU' % (ids[name], c, c), '\t\t%s.%s|Any CPU.Build.0 = %s|Any CPU' % (ids[name], c, c)]
    lines += ['\tEndGlobalSection', 'EndGlobal', '']
    text = '\r\n'.join(lines)
    if not os.path.isfile(path) or open(path, encoding='utf-8-sig').read().replace('\r\n', '\n') != text.replace('\r\n', '\n'):
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(text)


def build_command(sln, artifacts=ART):
    # The generated solution lists only test roots. Keep unlisted ProjectReferences on Release too.
    return [DOTNET, 'build', sln, '-c', 'Release', '--artifacts-path', artifacts, '-nologo', '-v:minimal', '-clp:ErrorsOnly;Summary',
            '-p:ShouldUnsetParentConfigurationAndPlatform=false', '--disable-build-servers', '-p:UseSharedCompilation=false']


def build(selected, rundir, args):
    needed = sorted({s.project or '' for s in selected if s.project and not s.skip} |
                    {project_of(d) for s in selected if not s.skip for d in s.needs_dll})
    needed = [n for n in needed if n]
    if not needed:
        return dict(status='skip', seconds=0.0, projects=[], missing=[])
    projects = all_csproj()
    missing = [n for n in needed if n not in projects]
    if missing:
        return dict(status='build-fail', seconds=0.0, projects=[], missing=missing,
                    errors=['Missing project: ' + n for n in missing])
    chosen = {n: projects[n] for n in needed}
    artifacts = artifact_root(args, rundir)
    os.makedirs(artifacts, exist_ok=not args.isolated)
    sln = os.path.join(artifacts, 'suite-%s.sln' % hashlib.sha1('|'.join(sorted(chosen)).encode()).hexdigest()[:10])
    write_sln(chosen, sln)
    argv = build_command(sln, artifacts)
    if args.tier in ('server-build', 'impacted'):
        argv.extend(['--source', os.path.join(ENGINE, 'nuget'), '-p:NuGetAudit=false'])
        if args.isolated:
            # Generated sources and their debug metadata otherwise include the per-run path.
            argv.append('-p:PathMap=' + artifacts + '=' + ART)
    # measured on this machine (work/e27/suite/README.md): -m (all cores) measured ~18 s cold and for an immediate repeat (first build after a test run not measured, assumed similar); -m:1 is 3-5 s only for
    # an immediate repeat and 33-41 s for a cold build or the first build after a test run. -m is not needed off for correctness
    # (MSBuild coordinates the shared ProjectReferences of one solution). --build-m 1 forces the serial node.
    warm = all(os.path.isfile(bin_dll(n, artifacts)) for n in chosen)
    m = args.build_m or ''
    argv.append('-m:%s' % m if m else '-m')
    log = os.path.join(rundir, 'logs', 'build.log')
    t0 = time.time()
    with open(log, 'wb') as f:
        f.write(('$ ' + ' '.join(argv) + '\n').encode())
        f.flush()
        rc = subprocess.call(argv, cwd=ROOT, env=base_env(), stdout=f, stderr=subprocess.STDOUT)
    secs = time.time() - t0
    text = open(log, encoding='utf-8', errors='replace').read()
    errors = [l.strip() for l in text.splitlines() if re.search(r'\berror\b', l, re.I) and 'warn' not in l.lower()]
    return dict(status='pass' if rc == 0 else 'build-fail', seconds=round(secs, 1), exit=rc, projects=sorted(chosen), missing=missing,
                errors=errors[:12], msbuild_m=m or 'all', warm=warm, isolated=args.isolated, log=os.path.relpath(log, ROOT), sln=os.path.relpath(sln, ROOT))


# --------------------------------------------------------------------------------------------------------------------------- stale guard
_SRC_CACHE = {}


def project_sources(csproj):
    """newest mtime over the project's own *.cs/*.csproj (no bin/obj) and its <Compile Include=...> files outside the folder"""
    if csproj in _SRC_CACHE:
        return _SRC_CACHE[csproj]
    d = os.path.dirname(csproj)
    best, best_path = os.path.getmtime(csproj), csproj
    for root, dirs, files in os.walk(d):
        dirs[:] = [x for x in dirs if x not in ('bin', 'obj')]
        for f in files:
            if f.endswith('.cs'):
                p = os.path.join(root, f)
                m = os.path.getmtime(p)
                if m > best:
                    best, best_path = m, p
    missing, copies = [], []
    for item in ET.parse(csproj).iter():
        inc = item.get('Include')
        if not inc or (item.get('Link') == 'BatchWriter.cs' and
                       csproj.endswith('Reimagined.OriginalFront.csproj')):
            # The standard suite never sets ServerV2. Its opt-in build has a separate artifact root.
            continue
        pattern = os.path.normpath(os.path.join(d, inc))
        if item.tag == 'Compile':
            paths = glob.glob(pattern, recursive=True) if glob.has_magic(inc) else [pattern]
            if not paths:
                missing.append(pattern)
            for p in paths:
                if not os.path.isfile(p):
                    missing.append(p)
                elif os.path.getmtime(p) > best:
                    best, best_path = os.path.getmtime(p), p
        if item.get('CopyToOutputDirectory') in ('Always', 'PreserveNewest', 'IfDifferent'):
            copies.append((pattern, item.get('TargetPath') or item.get('Link') or inc))
    result = best, best_path, missing, copies
    _SRC_CACHE[csproj] = result
    return result


def stale_check(dll):
    """Reject missing inputs, outdated assemblies and missing or different copied test data."""
    if not os.path.isfile(dll):
        return [('missing', dll, '')]
    projects = all_csproj()
    if os.path.basename(dll)[:-4] not in projects:
        return [('missing project', os.path.basename(dll), '')]
    bad = []
    folder = os.path.dirname(dll)
    for f in sorted(os.listdir(folder)):
        if not (f.startswith('Reimagined.') and f.endswith('.dll')):
            continue
        name = f[:-4]
        if name not in projects:
            continue
        newest, path, missing, copies = project_sources(projects[name])
        for p in missing:
            bad.append((name, 'missing input', os.path.relpath(p, ROOT)))
        for source, target in copies:
            output = os.path.join(folder, target)
            try:
                with open(source, 'rb') as src, open(output, 'rb') as dst:
                    if src.read() != dst.read():
                        bad.append((name, 'different output', target))
            except OSError as exc:
                bad.append((name, 'unreadable copy', str(exc)))
        built = os.path.getmtime(os.path.join(folder, f))
        if built + 1 < newest:
            bad.append((name, datetime.datetime.fromtimestamp(built).strftime('%H:%M:%S'),
                        os.path.relpath(path, ROOT) + ' ' + datetime.datetime.fromtimestamp(newest).strftime('%H:%M:%S')))
    return bad


# --------------------------------------------------------------------------------------------------------------------------- running
FAIL_RE = re.compile(r'(^|\s)(FAIL|FAILED|Unhandled exception|Traceback|Error:|Exception:|refusing)', re.I)


def failing_lines(text, n=8):
    lines = text.splitlines()
    hits = [l.strip() for l in lines if FAIL_RE.search(l) and 'PASS' not in l[:6]]
    names = re.findall(r'"name":\s*"([^"]+)",\s*"passed":\s*false', text)
    out = (['failed check: ' + x for x in names] + hits)[:n]
    return out or [l.strip() for l in lines[-n:] if l.strip()]


def kill_tree(p):
    if p.poll() is None:
        subprocess.call(['taskkill', '/T', '/F', '/PID', str(p.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run_once(s, logpath, rundir):
    env = base_env()
    env.update(s.env)
    for k, v in s.env.items():
        if k.startswith('REIMAGINED_') and k.endswith('_TMP'):
            os.makedirs(v, exist_ok=True)     # the per-run temp dir of a lane check (inside <run>/tmp)
    started = datetime.datetime.now().astimezone().isoformat(timespec='milliseconds')
    t0 = time.monotonic()
    with open(logpath, 'wb') as f:
        f.write(('$ ' + ' '.join(s.argv) + '\n').encode('utf-8'))
        f.flush()
        p = subprocess.Popen(s.argv, cwd=s.cwd, env=env, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        try:
            rc = p.wait(timeout=s.timeout)
        except subprocess.TimeoutExpired:
            kill_tree(p)
            rc = 'timeout'
    # Record only the direct child. A timeout can precede actual process exit.
    process = dict(pid=p.pid, started=started,
                   observed_end=datetime.datetime.now().astimezone().isoformat(timespec='milliseconds'))
    if isinstance(rc, int) and rc != 0 and os.name == 'nt':
        process['exit_hex'] = f'0x{rc & 0xffffffff:08x}'
    elapsed = time.monotonic() - t0
    with open(logpath, encoding='utf-8', errors='replace') as output:
        return rc, elapsed, output.read(), process


def route_label(i):
    order = ('agm', 'amg', 'gam', 'gma', 'mag', 'mga')[i % 6]
    return ('MRD' if i < 6 else 'ACN') + ' ' + order


def route_issue(s, text):
    """Check each route's milestones together, even when workers finish out of order."""
    if s.name == 'ArrDutyContinuous':
        import check_duty_route
        try:
            check_duty_route.verify(text)
        except ValueError as error:
            return str(error)
        return None
    if s.tier == 'limsa-smoke':
        indices = [int(s.argv[-1])]
    elif s.name == 'ArrLimsaContinuous':
        indices = range(12)
    else:
        return None
    remaining = {route_label(i): i for i in indices}
    events = []
    for line in text.splitlines():
        if line.startswith('PASS route-complete '):
            label = line[len('PASS route-complete '):]
            if label not in remaining:
                return 'Unexpected or duplicate route: ' + label
            i = remaining.pop(label)
            job, order = label.split()
            company = dict(a=2, g=1, m=3)[order[0]]
            expected = [f'PASS coast death {job} quest=66425 zone=155 row={row}' for row in range(4290078, 4290081)]
            expected += ['PASS saved report 66425 choice=-1',
                         f"PASS cargo {label} guarded={order.index('a')}",
                         f'PASS saved report 66426 choice={i % 4}',
                         'PASS saved report 66433 choice=-1',
                         f'PASS houses {label} choice={i % 4} visits=3',
                         f'PASS coast death {job} quest=66446 zone=155 row=4293113',
                         'PASS saved report 66446 choice=-1',
                         f'PASS vigil {label} rescues=3',
                         'PASS saved report 66447 choice=-1',
                         f'PASS clues {label} crates=3 pair=2 reopen=unchanged',
                         f'QB60 {job} confirmed',
                         'PASS saved report 66448 choice=-1',
                         'PASS saved report 69404 choice=-1',
                         'PASS saved report 66460 choice=-1',
                         f'PASS inquest {label} field=True through=66460',
                         f'PASS coast death {job} quest=66463 zone=155 row=4293214',
                         f'PASS saved report 66463 choice={int(order[0] != "a")}',
                         f'PASS ice {label} zone=155 kills=3 saved=3',
                         'PASS saved report 69405 choice=-1',
                         'PASS saved report 66474 choice=-1',
                         *(f'PASS coast death {job} quest=66475 zone=155 row={row}'
                           for row in (dict(a=4297103, g=4297104, m=4297106)[ch] for ch in order)),
                         'PASS saved report 66475 choice=-1',
                         f'PASS weapon {label} shop=262286 item={1781 if job=="MRD" else 2169} cost={7725 if job=="MRD" else 6635} replay=1',
                         f'PASS saved report 66476 choice={dict(agm=1, amg=2, gam=3).get(order, 0)}',
                         f'QB61 {job} confirmed',
                         'PASS saved report 66477 choice=-1',
                         f'PASS dragon {label} rejected=lost,abandoned,timeout saved=255',
                         'IC11 final confirmed',
                         'PASS saved report 66488 choice=-1',
                         f'PASS Stone11 {label} field=True return=132 award=1',
                         *(f'PASS saved report {q} choice={dict(agm=1, amg=2, gam=3).get(order, 0)}'
                           for q in (66489, 66491, 66492, 66495)),
                         *(f'PASS saved report {q} choice=-1' for q in (66496, 66497, 66498, 66499)),
                         f'PASS crystals {label} tools=2 surveys=2 through=66499',
                         f'QB86 {job} confirmed',
                         'PASS saved report 66503 choice=-1',
                         f'PASS campfire {label} saved=4 handover=1',
                         f'PASS coast death {job} quest=69406 zone=148 row=4300668',
                         'PASS saved report 69406 choice=-1',
                         f'PASS saved report 66511 choice={"agm".index(order[0])}',
                         'IC20003 final confirmed',
                         'PASS saved report 66055 choice=0',
                         f'PASS Wind58 {label} field=True return=130 award=1',
                         f'PASS saved report 66056 choice={"agm".index(order[0])}',
                         f'PASS saved report 66514 choice={"agm".index(order[0])}',
                         f'PASS saved report 66516 choice={dict(agm=1, amg=2, gam=3).get(order, 0)}',
                         'PASS saved report 66517 choice=-1',
                         f'PASS footprints {label} steps=5 reopen=2 talk=1',
                         *(f'PASS coast death {job} quest=66518 zone=155 row={row}'
                           for row in (dict(a=4301775, g=4301776, m=4301778)[ch] for ch in order)),
                         'PASS saved report 66518 choice=-1',
                         f'PASS cave {label} kills=3 saved=3',
                         f'PASS continuous coast {label} company={company} through=66058 reverse={order[0] > order[1]}']
            # A real defeat must be paired with persisted seq 1 before a fresh attempt.
            index = expected.index(f'QB61 {job} confirmed')
            for attempt in (1, 2):
                if events[index:index + 1] != [f'QB61 {job} lost']:
                    break
                expected[index:index] = [f'QB61 {job} lost', f'RETRY dragon {label} failed={attempt} saved=1']
                index += 2
            index = expected.index(f'QB86 {job} confirmed')
            for attempt in (1, 2):
                if events[index:index + 1] != [f'QB86 {job} lost']:
                    break
                expected[index:index] = [f'QB86 {job} lost', f'RETRY campfire {label} failed={attempt} saved=3']
                index += 2
            if events != expected:
                return 'Route evidence mismatch for ' + label + ': ' + next(
                    (want for want, got in zip(expected, events) if want != got),
                    f'expected {len(expected)} events, got {len(events)}')
            events = []
        elif line.startswith('IC20003 isolated party defeat '):
            events.append('IC20003 final confirmed' if re.fullmatch(
                r'IC20003 isolated party defeat 4246177/239/1644 tick=[0-9]+', line) else line)
        elif line.startswith('IC11 isolated party defeat '):
            events.append('IC11 final confirmed' if re.fullmatch(
                r'IC11 isolated party defeat 4001014/1455/1680 tick=[0-9]+', line) else line)
        elif line.startswith('QB86 '):
            match = re.fullmatch(r'QB86 (ACN|MRD) field=(won waves=6/6 dead=22/22|lost waves=[1-6]/6 dead=([0-9]|1[0-9]|2[01])/22) tick=[0-9]+ companions=True kit=none target=.+', line)
            events.append(f'QB86 {match.group(1)} ' + ('confirmed' if match.group(2).startswith('won') else 'lost') if match else line)
        elif line.startswith(('RETRY dragon ', 'RETRY campfire ', 'PASS campfire ', 'PASS saved report 66503 ', 'PASS saved report 69406 ', 'PASS saved report 66511 ', 'PASS saved report 66055 ', 'PASS Wind58 ', 'PASS saved report 66056 ', 'PASS saved report 66514 ',
                              'PASS saved report 66516 ', 'PASS saved report 66517 ', 'PASS footprints ',
                              'PASS saved report 66518 ', 'PASS cave ')):
            events.append(line)
        elif re.fullmatch(r'QB61 (ACN|MRD) field=lost waves=[1-4]/4 dead=[0-9]/10 tick=[0-9]+ companions=True kit=none target=.+', line):
            events.append(' '.join(line.split()[:2]) + ' lost')
        elif line.startswith(('QB60 ', 'QB61 ')):
            match = re.fullmatch(r'(QB60|QB61) (ACN|MRD) field=won waves=4/4 dead=10/10 tick=[0-9]+ companions=True kit=none target=.+', line)
            events.append(f'{match.group(1)} {match.group(2)} confirmed' if match else line)
        elif line.startswith(('PASS cargo ', 'PASS houses ', 'PASS continuous coast ',
                              'PASS saved report 66425 ', 'PASS saved report 66426 ', 'PASS saved report 66433 ',
                              'PASS vigil ', 'PASS clues ', 'PASS saved report 66446 ', 'PASS saved report 66447 ',
                              'PASS ice ', 'PASS weapon ', 'PASS inquest ', 'PASS saved report 66448 ', 'PASS saved report 69404 ', 'PASS saved report 66460 ',
                              'PASS saved report 66463 ', 'PASS saved report 69405 ', 'PASS saved report 66474 ',
                              'PASS saved report 66475 ', 'PASS saved report 66476 ',
                              'PASS saved report 66477 ', 'PASS dragon ', 'PASS Stone11 ', 'PASS saved report 66488 ',
                              'PASS crystals ', 'PASS saved report 66489 ', 'PASS saved report 66491 ',
                              'PASS saved report 66492 ', 'PASS saved report 66495 ', 'PASS saved report 66496 ',
                              'PASS saved report 66497 ', 'PASS saved report 66498 ', 'PASS saved report 66499 ')) or (
                line.startswith('PASS coast death ') and any(f' quest={q} ' in line for q in (66425, 66446, 66463, 66475, 69406, 66518))):
            events.append(line)
    if remaining:
        return 'Missing routes: ' + ', '.join(remaining)
    if events:
        return 'Trailing route evidence'
    from check_arr_continuous import post_cave_issue
    return post_cave_issue(text, {route_label(i) for i in indices})


def verdict(s, rc, text):
    if rc == 'timeout':
        return 'timeout'
    if rc == 0 and route_issue(s, text):
        return 'fail'
    if s.name in BRIDGE_LOGS and re.search(r'^Exception in thread ', text, re.M):
        return 'fail'
    if s.after == 'replay-host':
        if re.search(r'^\s*SKIP\b', text, re.M) and 'REAL HOST REPLAY' not in text:
            return 'fail'            # we gave it the DLL: a SKIP means it did not run (never a pass)
    if 'SUITE_FRONT_DLL' in s.env and rc == 0:
        # pyshim must have swapped at least one host launch, else the test ran (or skipped) on the stale work/original-front-build DLL
        m = re.search(r'SUITE SHIM: (\d+) host launch', text)
        if not m or int(m.group(1)) == 0:
            return 'fail'
    return 'pass' if rc == 0 else 'fail'


def retry_allowed(s, text):
    if s.retry == 'any':
        return True
    if s.retry == 'runs-flake':
        names = set(re.findall(r'"name":\s*"([^"]+)",\s*"passed":\s*false', text))
        return names == {RUNS_FLAKE}
    return False


def execute(s, rundir):
    log = os.path.join(rundir, 'logs', re.sub(r'[^A-Za-z0-9_.-]', '_', s.name) + '.log')
    rec = dict(name=s.name, tier=s.tier, group=s.group, protects=s.protects, log=os.path.relpath(log, ROOT))
    if s.skip:
        rec.update(status='skip', reason=s.skip, seconds=0.0)
        return rec
    for dll in s.needs_dll:
        bad = stale_check(dll)
        if bad:
            rec.update(status='stale', seconds=0.0, first=['%s: %s / %s' % b for b in bad][:6])
            return rec
    if s.tier == 'server-build':
        start = time.monotonic()
        try:
            rec['verify_cache'] = s.verify_cache
            rec['sha256'], errors = server_inventory(s.needs_dll, s.verify_cache)
        except (OSError, ValueError) as exc:
            errors = [str(exc)]
        rec.update(status='fail' if errors else 'pass', seconds=round(time.monotonic() - start, 2))
        if errors:
            rec['first'] = errors
        with open(log, 'w', encoding='utf-8') as out:
            json.dump(rec, out, indent=2)
        return rec
    rc, secs, text, process = run_once(s, log, rundir)
    status = verdict(s, rc, text)
    rec.update(status=status, exit=rc, seconds=round(secs, 1), process=process)
    if s.tier == 'limsa-smoke':
        marks = re.findall(r'^ROUTE .*?stage=(\w+) elapsedMs=(\d+)$', text, re.M)
        rec['stage_ms'] = {key: int(end) - int(start) for (key, start), (_, end) in zip(marks, marks[1:])}
        if marks:
            rec['last_stage'] = marks[-1][0]
    if status != 'pass':
        issue = route_issue(s, text) if rc == 0 else None
        rec['first'] = [issue] if issue else failing_lines(text)
        if status == 'fail' and retry_allowed(s, text):
            log2 = log[:-4] + '.retry.log'
            rc2, secs2, text2, retry_process = run_once(s, log2, rundir)
            rec['retry'] = dict(exit=rc2, seconds=round(secs2, 1), process=retry_process,
                                log=os.path.relpath(log2, ROOT))
            rec['seconds'] = round(secs + secs2, 1)
            if verdict(s, rc2, text2) == 'pass':
                rec['status'] = 'flaky-pass'
            else:
                rec['retry']['first'] = failing_lines(text2)
    return rec


def run_pool(selected, rundir, workers, estimates, progress):
    if workers < 1:
        raise ValueError('worker pool must have at least one worker')
    pending = sorted(selected, key=lambda s: -(estimates.get(s.name) or ESTIMATE.get(s.name) or 5))
    busy_groups, results, lock = set(), [], threading.Lock()
    cond = threading.Condition(lock)
    running = [0]

    def pick():
        for i, s in enumerate(pending):
            if s.group is None or s.group not in busy_groups:
                return pending.pop(i)
        return None

    def worker(s):
        try:
            rec = execute(s, rundir)
        except Exception as e:  # the runner itself must never hide a suite
            rec = dict(name=s.name, tier=s.tier, status='fail', seconds=0.0, first=['runner error: %r' % e])
        with cond:
            results.append(rec)
            if s.group:
                busy_groups.discard(s.group)
            running[0] -= 1
            progress(rec, len(results), len(selected))
            cond.notify_all()

    with cond:
        while pending or running[0]:
            s = pick() if running[0] < workers else None
            if s is None:
                cond.wait(1.0)
                continue
            if s.group:
                busy_groups.add(s.group)
            running[0] += 1
            threading.Thread(target=worker, args=(s,), daemon=True).start()
    return results


# --------------------------------------------------------------------------------------------------------------------------- changed tier
def changed_paths(base):
    def git(*a):
        r = subprocess.run(['git', *a], cwd=ROOT, capture_output=True)
        if r.returncode:
            raise SystemExit('git %s failed: %s' % (a[0], r.stderr.decode('utf-8', 'replace').strip()))
        return r.stdout.decode('utf-8')

    # Only a commit identifier goes into diff. Include both ends of a rename and
    # preserve whitespace and non-ASCII file names exactly.
    commit = git('rev-parse', '--verify', '--end-of-options', base + '^{commit}').strip()
    if not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', commit):
        raise SystemExit('invalid base commit')
    tracked = git('diff', '--no-ext-diff', '--no-textconv', '--no-renames', '--name-only', '-z', commit, '--')
    other = git('ls-files', '--others', '--exclude-standard', '-z')
    return sorted(set((tracked + other).split('\0')) - {''})


def front_imports():
    mods = {f[:-3] for f in os.listdir(FRONT) if f.endswith('.py')}
    imports = {}
    for m in mods:
        try:
            with open(os.path.join(FRONT, m + '.py'), encoding='utf-8', errors='replace') as f:
                src = f.read()
        except OSError:
            continue
        found = set()
        for line in src.splitlines():
            line = line.strip()
            if line.startswith('import ') or line.startswith('from '):
                for tok in re.findall(r'[A-Za-z_][A-Za-z0-9_]*', line):
                    if tok in mods:
                        found.add(tok)
        imports[m] = found
    return imports


def py_dependents(module, imports=None):
    """Tests importing module transitively. Reuse one static scan for the whole batch."""
    if imports is None:
        imports = front_imports()
    users, frontier = {module}, [module]
    while frontier:
        cur = frontier.pop()
        for m, deps in imports.items():
            if cur in deps and m not in users:
                users.add(m)
                frontier.append(m)
    return sorted('py:%s.py' % m for m in users if m.startswith('test_'))


# Explicit, headless ARR subsets for a short feedback cycle. Fast/full stay unchanged.
ARR_GROUPS = {
    '@integration': ('services', 'Artisans', 'JobProgression', 'JobQuests', 'selftest', 'AdaptMail',
                     'AdaptMarket', 'AdaptMarket.Glue', 'Items', 'Store', 'Quests', 'Travel', 'Duty', 'JobEngine',
                     'py:test_arr_profile.py', 'py:test_local_services.py', 'py:test_service_queries.py', 'py:test_expansion_quests.py', 'py:test_unlock_routes.py',
                     'py:test_artisan_routes.py', 'py:test_artisan_handins.py', 'py:test_event_flow.py', 'py:test_quest_trial.py', 'suite-selection'),
    '@duty-balance': ('duty-hp-evidence', 'ArrDutyHp', 'ArrDutyOpeners', 'Combat', 'Duty', 'py:test_duty_director.py'),
    '@arr-route': ('ArrCities', 'arr-worker-errors', 'arr-limsa-errors', 'ArrLimsa', 'ArrLimsaQB29', 'ArrLimsaLight', 'ArrLimsaShip', 'ArrLimsaQB24', 'ArrLimsaQB36', 'ArrLimsaEnvoy', 'ArrUldahOre', 'ArrUldahCookie', 'ArrUldahStone', 'ArrUldahCaptain', 'ArrUldahShadow', 'ArrSastasha', 'ArrTamTara', 'ArrCopperbell', 'ArrRecovery', 'ArrBurial', 'ArrCampRescue', 'ArrDisguise', 'ArrExchange', 'ArrLimsaContinuous', 'ArrIfrit', 'ArrSpeeches', 'ArrCompanies', 'ArrMilkroot', 'ArrContact', 'ArrForestSites', 'ArrMushrooms', 'ArrSupply', 'ArrClaxio', 'ArrTavern', 'ArrKeepsake', 'ArrWine', 'ArrSurvey', 'ArrPursuit', 'ArrToto', 'ArrLetter', 'arr-merchant', 'ArrBeacon', 'ArrAmbush', 'ArrWilred', 'ArrFloating', 'ArrJoin', 'ArrChase', 'ArrWhiteTrail', 'ArrMission', 'ArrCrystalTheft', 'ArrInquiry', 'ArrCaravan', 'ArrScouts', 'ArrGates', 'ArrUnderground', 'ArrUnrest', 'ArrUprising', 'ArrFrost', 'ArrFrostAlt', 'arr-fork-sources', 'arr-fork', 'arr-banquet', 'arr-hope', 'hw-gateway', 'hw-patrol-data', 'arr-fade-exits', 'arr-escort', 'arr-offers', 'arr-entry', 'QuestTrial', 'QuestVars', 'IntroTour', 'StationTrial', 'TradeMulti',
                   'QuestRange', 'Quests', 'Travel', 'registration-audit', 'arr-status', 'arr-fixtures', 'arr-gridania',
                   'arr-battle-coverage', 'walk-arr-fake', 'blk-qb-enemies', 'e28-arr-qb',
                   'battle-registers', 'py:test_opening*', 'py:test_intro_tour.py', 'py:test_quest*',
                   'py:test_qb*', 'py:test_trade_multi.py', 'py:test_station_flow.py',
                   'py:test_scene_flow.py', 'py:test_event_abort.py', 'py:test_eobj_install.py', 'suite-selection'),
    '@arr-systems': ('Travel', 'travel-wire', 'Quests', 'ManualCraft', 'Crafting', 'craft-replay',
                     'Gathering', 'solo-catalogs', 'check_travel_data', 'Duty', 'check_duty_data', 'arr-round2',
                     'enc-arr-d*', 'suite-selection'),
}


def select_only(patterns, every):
    names = {s.name for s in every}
    chosen = set()
    tokens = [token.strip() for token in patterns.split(',')]
    for p in (item for token in tokens for item in ARR_GROUPS.get(token, (token,))):
        matches = {name for name in names if name == p or p.endswith('*') and name.startswith(p[:-1])}
        if not matches:
            raise ValueError('unknown suite or empty pattern: ' + repr(p))
        chosen.update(matches)
    return [s for s in every if s.name in chosen]


def mapped_paths(paths, all_suites, base_fast, *, offline=False):
    with open(os.path.join(HERE, 'map.json'), encoding='utf-8') as f:
        data = json.load(f)
    rules = data['impact_rules'] + data['rules'] if offline else data['rules']
    rules.sort(key=lambda r: -len(r['prefix']))
    groups = data.get('groups', {})
    names = {s.name for s in all_suites}
    imports = None

    def expand(token, path):
        nonlocal imports
        if token == '@fast':
            return set(base_fast)
        if token == '@py-module':
            if not path.endswith('.py'):
                return set()
            if imports is None:
                imports = front_imports()
            return set(py_dependents(os.path.basename(path)[:-3], imports))
        if token in groups:
            return set().union(*(expand(t, path) for t in groups[token]))
        if token.endswith('*'):
            return {n for n in names if n.startswith(token[:-1])}
        return {token}

    for path in paths:
        key = path.replace('\\', '/')
        rule = next((r for r in rules if key.startswith(r['prefix']) and
                     (not offline or not r['prefix'].endswith(('.cs', '.cmd', '.ps1', '.py', '.json'))
                      or key == r['prefix'])), None)
        if rule is None:
            yield path, None, set(base_fast)
        else:
            yield path, rule['prefix'], set().union(*(expand(t, path) for t in rule['suites']))


def select_changed(paths, all_suites, base_fast):
    chosen, why, unknown = set(), {}, []
    for path, prefix, picked in mapped_paths(paths, all_suites, base_fast):
        if prefix is None:
            unknown.append(path)
        for n in picked:
            why.setdefault(n, path)
        chosen |= picked
    return chosen, why, unknown


# --------------------------------------------------------------------------------------------------------------------------- foreign runs
FOREIGN = re.compile(r'run-suites\.sh|Reimagined\.[A-Za-z]+\.Checks\.dll|Reimagined\.JobSim\.dll|--self-test', re.I)


def foreign_runs():
    """read-only: command lines of suite processes this runner did not start (full command lines, not truncated)"""
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command',
                            'Get-CimInstance Win32_Process | ForEach-Object { "$($_.ProcessId)`t$($_.ParentProcessId)`t$($_.CommandLine)" }'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return []
    mine = {os.getpid()}
    rows = [l.split('\t', 2) for l in r.stdout.splitlines() if l.count('\t') >= 2]
    children = {}
    for pid, ppid, _ in rows:
        children.setdefault(ppid, []).append(pid)
    frontier = [str(os.getpid())]
    while frontier:
        cur = frontier.pop()
        for c in children.get(cur, []):
            if int(c) not in mine:
                mine.add(int(c)); frontier.append(c)
    def exe(cmd):
        cmd = (cmd or '').strip()
        first = cmd[1:].split('"', 1)[0] if cmd.startswith('"') else cmd.split(' ', 1)[0]
        return os.path.basename(first).lower()
    # only real test processes count (dotnet running a check, sh running run-suites.sh, its timeout wrapper); a shell or powershell whose
    # command text merely mentions run-suites.sh (somebody's wait loop) is not a suite run
    return ['%s %s' % (pid, cmd[:200]) for pid, ppid, cmd in rows
            if exe(cmd) in ('dotnet.exe', 'dotnet', 'sh.exe', 'timeout.exe') and FOREIGN.search(cmd or '') and int(pid) not in mine]


# --------------------------------------------------------------------------------------------------------------------------- main
def take_lock(force):
    os.makedirs(SUITE_DIR, exist_ok=True)
    if os.path.isfile(LOCK) and not force:
        try:
            pid = int(open(LOCK).read().split()[0])
            alive = subprocess.run(['tasklist', '/FI', 'PID eq %d' % pid, '/NH'], capture_output=True, text=True).stdout
            if str(pid) in alive:
                raise SystemExit('another tools/suite/run.py (pid %d) holds %s; wait or pass --force' % (pid, LOCK))
        except (ValueError, IndexError):
            pass
    with open(LOCK, 'w') as f:
        f.write('%d %s\n' % (os.getpid(), datetime.datetime.now().isoformat()))


def drop_lock():
    try:
        if open(LOCK).read().split()[0] == str(os.getpid()):
            os.remove(LOCK)
    except (OSError, IndexError):
        pass


def legacy(args, rundir):
    """the old runner's legacy tier, unchanged: its own build, output dir under this run, summary parsed for real failures"""
    if not os.path.isfile(OLD_RUNNER) or 'legacy)' not in open(OLD_RUNNER, encoding='utf-8').read():
        print('work/e14/run-suites.sh has no legacy tier; run the old full set with: sh work/e14/run-suites.sh <outdir> all')
        return 2
    if not args.desktop:
        print('the legacy tier of run-suites.sh always runs test_store_host.py / test_store_overlay.py, which open real desktop windows;')
        print('pass --desktop to run it (or run it yourself: sh work/e14/run-suites.sh <outdir> legacy)')
        return 2
    out = os.path.join(rundir, 'legacy').replace('\\', '/')
    env = base_env()
    # its Server HTTP part listens on 17449 by default; give it a free ephemeral loopback port instead
    import socket
    s = socket.socket(); s.bind(('127.0.0.1', 0)); env['FFXIV_SERVER_TEST_PORT'] = str(s.getsockname()[1]); s.close()
    sh = shutil.which('sh') or 'C:/Program Files/Git/bin/sh.exe'
    t0 = time.time()
    rc = subprocess.call([sh, OLD_RUNNER.replace('\\', '/'), out, 'legacy'], cwd=ROOT, env=env)
    summary = os.path.join(out, 'logs', 'summary.txt')
    lines = open(summary, encoding='utf-8', errors='replace').read().splitlines() if os.path.isfile(summary) else []
    bad = [l for l in lines if l.startswith('BUILD FAIL') or re.search(r' exit (?!0\b)\S+', l)]
    print('legacy: %.1f min, %d summary lines, %d not passing (%s)' % ((time.time() - t0) / 60, len(lines), len(bad), summary))
    for l in bad:
        print('  ' + l)
    return 1 if bad or rc != 0 or not lines else 0


SERVER_MODULES = ('OriginalFront', 'Server', 'Runs', 'Combat', 'Geometry', 'Domain')


def artifact_root(args, rundir):
    return os.path.join(rundir, 'tmp', 'artifacts') if args.isolated else ART


def server_build(artifacts=ART, verify_cache=False):
    dlls = [bin_dll('Reimagined.' + name, artifacts) for name in SERVER_MODULES]
    suite = Suite('ServerArtifacts', 'server-build', [], needs_dll=dlls,
                 protects='Release assembly inventory and host dependency copies (no server launch)')
    suite.verify_cache = verify_cache
    return suite


def host_metadata(deps, config):
    """Compare the published host graph with direct references in the projects."""
    errors = []
    projects = all_csproj()
    host = 'Reimagined.OriginalFront'
    options = config['runtimeOptions']
    framework = ET.parse(projects[host]).findtext('.//TargetFramework')
    target = deps['runtimeTarget']['name']
    if options['tfm'] != framework or target != '.NETCoreApp,Version=v' + framework.removeprefix('net'):
        errors.append('Host target framework mismatch')
    runtimes = {item['name']: item['version'] for item in options['frameworks']}
    for name in ('Microsoft.NETCore.App', 'Microsoft.AspNetCore.App'):
        version = runtimes.get(name, '')
        if not re.fullmatch(r'\d+\.\d+\.\d+', version) or version.rsplit('.', 1)[0] != framework[3:]:
            errors.append('Wrong framework version: ' + name)
            continue
        folder = os.path.join(os.path.dirname(DOTNET), 'shared', name)
        if not any(v.startswith(framework[3:] + '.') and v.split('.')[-1].isdigit() and
                   int(v.split('.')[-1]) >= int(version.split('.')[-1]) and
                   os.path.isfile(os.path.join(folder, v, name + '.deps.json'))
                   for v in os.listdir(folder)):
            errors.append('Missing local runtime: ' + name + ' ' + version)
    entries = deps['targets'][target]
    todo = [host]
    seen = set()
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        keys = [k for k in entries if k.partition('/')[0] == name]
        if len(keys) != 1 or deps['libraries'][keys[0]]['type'] != 'project':
            errors.append('Invalid host project: ' + name)
            continue
        node = entries[keys[0]]
        if name + '.dll' not in node['runtime']:
            errors.append('Missing runtime DLL: ' + name)
        refs = {os.path.splitext(os.path.basename(item.attrib['Include']))[0]
                for item in ET.parse(projects[name]).iter('ProjectReference')}
        declared = node.get('dependencies', {})
        if {n for n in declared if n.startswith('Reimagined.')} != refs:
            errors.append('Project graph mismatch: ' + name)
        for ref in refs:
            if ref + '/' + declared.get(ref, '') not in entries:
                errors.append('Missing dependency version: ' + name + ' -> ' + ref)
        todo.extend(refs)
    return errors


def server_inventory(dlls, verify_cache=False):
    front = os.path.dirname(dlls[0])
    hashes, errors = {}, []
    for path in dlls:
        name = os.path.basename(path)
        with open(path, 'rb') as src:
            hashes[name] = hashlib.sha256(src.read()).hexdigest()
        if verify_cache:
            with open(bin_dll(os.path.splitext(name)[0]), 'rb') as cached:
                if hashlib.sha256(cached.read()).hexdigest() != hashes[name]:
                    errors.append('Cached DLL differs: ' + name)
        if name not in ('Reimagined.Domain.dll', 'Reimagined.OriginalFront.dll'):
            with open(os.path.join(front, name), 'rb') as copied:
                if hashlib.sha256(copied.read()).hexdigest() != hashes[name]:
                    errors.append('Host copy differs: ' + name)
    stem = os.path.splitext(dlls[0])[0]
    with open(stem + '.deps.json', encoding='utf-8-sig') as deps, \
            open(stem + '.runtimeconfig.json', encoding='utf-8-sig') as config:
        try:
            errors.extend(host_metadata(json.load(deps), json.load(config)))
        except (KeyError, TypeError, AttributeError, ValueError) as exc:
            errors.append('Invalid host metadata: ' + str(exc))
    return hashes, errors


def limsa_samples(value):
    indices = value.split(',')
    if any(v not in {str(i) for i in range(12)} for v in indices) or len(indices) != len(set(indices)):
        raise argparse.ArgumentTypeError('expected distinct route indices 0..11, e.g. 0,7')
    return [int(v) for v in indices]


def smoke_suites(rundir, indices):
    project = 'Reimagined.ArrCities.Checks'
    dll = bin_dll(project)
    scratch = os.path.abspath(os.path.join(rundir, 'tmp'))
    return [Suite('ArrLimsaSample%02d' % i, 'limsa-smoke',
                  [DOTNET, dll, ROOT, scratch, '--limsa-sample', str(i)],
                  project=project, needs_dll=[dll],
                  protects='Single synthetic route %s (not full coverage)' % route_label(i)) for i in indices]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('tier', choices=('fast', 'full', 'legacy', 'changed', 'impacted', 'limsa-smoke', 'server-build'))
    ap.add_argument('--samples', type=limsa_samples, help='limsa-smoke only: route indices 0..11 (default 0,7)')
    source = ap.add_mutually_exclusive_group()
    source.add_argument('--base', default='HEAD', help='changed or impacted: git diff commit (default HEAD)')
    source.add_argument('--path', action='append', help='impacted only: repository-relative file, repeatable instead of Git')
    ap.add_argument('--desktop', action='store_true', help='also run the tests that open real desktop windows')
    ap.add_argument('--workers', type=int, default=0, help='parallel suites (default: logical CPUs / 2, at most 16)')
    ap.add_argument('--build-m', default='', help='msbuild -m value (default: msbuild decides)')
    ap.add_argument('--only', default='', help='comma list of names, prefix*, @arr-route or @arr-systems instead of the tier set')
    ap.add_argument('--verify-cache', action='store_true', help='compare isolated outputs with existing incremental DLLs')
    ap.add_argument('--isolated', action='store_true', help='use an empty artifact tree for server-build (automatic for impacted)')
    ap.add_argument('--no-build', action='store_true', help='reuse the artifacts as they are (the stale guard still applies)')
    ap.add_argument('--keep-tmp', action='store_true')
    ap.add_argument('--wait-idle', type=float, default=0, help='minutes to wait until no foreign suite process runs')
    ap.add_argument('--force', action='store_true', help='ignore a lock held by a live run.py')
    ap.add_argument('--list', action='store_true', help='print the selected suites and exit')
    ap.add_argument('--parallel-offline', action='store_true',
                    help='isolate Combat timing first, then parallelize city and Copperbell routes, Server checks and selftest regional walk graphs')
    args = ap.parse_args()
    if args.verify_cache:
        args.isolated = True
    if args.path and args.tier != 'impacted':
        ap.error('--path requires impacted')
    if args.tier == 'impacted':
        if args.only or args.desktop or args.force or args.no_build or args.verify_cache or args.wait_idle:
            ap.error('impacted uses only the reviewed offline selection with a fresh build and the regular lock')
        if args.build_m and not re.fullmatch('[1-9][0-9]*', args.build_m):
            ap.error('--build-m requires a positive integer')
        args.isolated = True
    elif args.isolated and args.tier != 'server-build':
        ap.error('--isolated requires server-build')
    if args.workers < 0:
        ap.error('--workers requires a nonnegative integer')
    if args.tier == 'limsa-smoke':
        if args.only or args.desktop:
            ap.error('limsa-smoke uses --samples, no desktop and nonnegative workers')
        args.workers = min(args.workers or 2, 2)
    elif args.samples is not None:
        ap.error('--samples requires limsa-smoke')
    if args.tier == 'server-build' and (args.only or args.desktop or args.no_build or args.parallel_offline):
        ap.error('server-build requires a build and accepts no suite filter or runtime flags')
    if args.parallel_offline:
        if args.desktop or args.tier == 'legacy':
            ap.error('--parallel-offline is for headless current-route tests only')
        os.environ.update(SUITE_PARALLEL_SERVER='1', SUITE_PARALLEL_WALK='1')

    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    rundir = os.path.join(RESULTS, '%s-%s' % (stamp, args.tier))
    if args.tier == 'impacted':
        rundir += '-' + uuid.uuid4().hex[:8]
    if args.tier == 'legacy':
        if args.list:
            print('legacy: sh %s <run dir>/legacy legacy  (needs --desktop; FFXIV_SERVER_TEST_PORT = an ephemeral port)'
                  % os.path.relpath(OLD_RUNNER, ROOT).replace('\\', '/'))
            return 0
        take_lock(args.force)
        os.makedirs(rundir, exist_ok=True)
        try:
            return legacy(args, rundir)
        finally:
            drop_lock()
            if os.path.isdir(rundir) and not os.listdir(rundir):
                os.rmdir(rundir)     # refused before anything ran: leave no empty result folder
    if args.tier == 'server-build':
        every = [server_build(artifact_root(args, rundir), args.verify_cache)]
    elif args.tier == 'limsa-smoke':
        every = smoke_suites(rundir, args.samples or [0, 7])
    elif args.tier == 'impacted':
        every = suites(args, rundir, lambda name: bin_dll(name, artifact_root(args, rundir)))
    else:
        every = suites(args, rundir)
    fast = [s.name for s in every if s.tier == 'fast']
    why, unknown = {}, []
    if args.tier in ('limsa-smoke', 'server-build'):
        selected = every
    elif args.only:
        try:
            selected = select_only(args.only, every)
        except ValueError as exc:
            ap.error(str(exc))
    elif args.tier == 'impacted':
        import impact
        try:
            paths = sorted(set(impact.relative_path(p) for p in (args.path or changed_paths(args.base))))
            selected, why, details = impact.plan(mapped_paths(paths, every, impact.REVIEWED, offline=True), every, PORT_GROUP)
        except ValueError as exc:
            ap.error(str(exc))
        details.update(paths=paths, base=None if args.path else args.base)
        unknown = [p for p, cause in details['fallback'].items() if cause == 'unmapped']
        print('impacted: %d paths, %d/%d reviewed offline suites' % (len(paths), len(selected), len(impact.REVIEWED)))
        for p, cause in details['fallback'].items():
            print('  all offline (%s): %s' % (cause, p))
        if details['excluded']:
            print('  outside offline selection: ' + ', '.join(details['excluded']))
        if not selected:
            print('No runnable changes. No tests performed.')
            return 0
        for s in selected:
            print('  %-28s <- %s' % (s.name, why[s.name]))
        if args.list:
            return 0
    elif args.tier == 'changed':
        paths = changed_paths(args.base)
        chosen, why, unknown = select_changed(paths, every, fast)
        selected = [s for s in every if s.name in chosen]
        print('changed: %d paths vs %s, %d unknown to map.json (-> fast)%s' % (len(paths), args.base, len(unknown),
              (': ' + ', '.join(unknown[:5]) + (' ...' if len(unknown) > 5 else '')) if unknown else ''))
    else:
        selected = [s for s in every if s.tier == 'fast' or args.tier == 'full' and s.tier == 'full']
    if args.list:
        for s in selected:
            print('%-28s %-5s %-15s %s%s' % (s.name, s.tier, s.group or '', s.protects, ('  [skip: %s]' % s.skip) if s.skip else ''))
        return 0
    take_lock(args.force)
    try:
        if args.wait_idle:
            deadline = time.time() + args.wait_idle * 60
            while foreign_runs() and time.time() < deadline:
                time.sleep(20)
        foreign = [] if args.tier == 'impacted' else foreign_runs()
        if foreign:
            print('NOTE: %d suite process(es) not started by this runner are running (timings will be slower; Combat/Runs/'
                  'JobSim write fixed evidence/ files that a concurrent run-suites.sh also writes):' % len(foreign))
            for f in foreign[:6]:
                print('   ' + f)
        os.makedirs(os.path.join(rundir, 'logs'), exist_ok=True)
        t0 = time.time()
        if args.no_build:
            b = dict(status='skip', seconds=0.0, reason='--no-build')
        else:
            print('build: %s into %s ...' % ('isolated' if args.isolated else 'incremental',
                  os.path.relpath(artifact_root(args, rundir), ROOT)), flush=True)
            b = build(selected, rundir, args)
            print('build: %s in %.1f s (%d projects)%s' % (b['status'], b['seconds'], len(b.get('projects', [])),
                  ''.join('\n   ' + e for e in b.get('errors', [])[:6])), flush=True)
        results = []
        if b['status'] == 'build-fail':
            results = [dict(name=s.name, tier=s.tier, status='build-fail' if s.needs_dll else 'not-run', seconds=0.0,
                            first=b.get('errors') or ['the build failed; see ' + b.get('log', '')]) for s in selected if s.needs_dll]
            selected = [s for s in selected if not s.needs_dll]
        workers = args.workers or max(2, min(16, (os.cpu_count() or 4) // 2))
        estimates = {}
        last = os.path.join(RESULTS, 'latest-full.json')
        if os.path.isfile(last):
            try:
                estimates = {r['name']: r.get('seconds') for r in json.load(open(last, encoding='utf-8'))['suites']}
            except (ValueError, KeyError):
                pass

        def progress(rec, done, total):
            if rec['status'] != 'pass':
                print('  [%d/%d] %-26s %-10s %6.1fs  %s' % (done, total, rec['name'], rec['status'], rec.get('seconds', 0),
                      (rec.get('first') or [rec.get('reason', '')])[0][:110]), flush=True)
        print('run: %d suites, %d workers' % (len(selected), workers), flush=True)
        t1 = time.time()
        timed = [s for s in selected if args.parallel_offline and s.name == 'Combat']
        if timed:
            print('isolating Combat timing before the parallel pool', flush=True)
            results += run_pool(timed, rundir, 1, estimates, lambda rec, n, _: progress(rec, n, len(selected)))
        remaining = [s for s in selected if s not in timed]
        results += run_pool(remaining, rundir, workers, estimates,
                            lambda rec, n, _: progress(rec, n + len(timed), len(selected)))
        wall = time.time() - t0
        order = {s.name: i for i, s in enumerate(every)}
        results.sort(key=lambda r: order.get(r['name'], 999))
        from pathlib import Path
        from compare_runs import background_errors
        background = background_errors(Path(rundir) / 'result.json')
        check_guarded_disconnect(results, background)
        real = [r for r in results if r['status'] in ('fail', 'stale', 'timeout', 'build-fail')]
        counts = {}
        for r in results:
            counts[r['status']] = counts.get(r['status'], 0) + 1
        doc = dict(background_errors=background, tier=args.tier, started=stamp, wall_seconds=round(wall, 1), test_seconds=round(time.time() - t1, 1),
                   build=b, workers=workers, counts=counts, foreign_processes=foreign, changed_unknown=unknown, changed_reason=why,
                   isolated_timing=[s.name for s in timed],
                   test_options={name: os.environ.get(name) == '1' for name in
                                 ('SUITE_PARALLEL_SERVER', 'SUITE_PARALLEL_WALK', 'SUITE_COMPARE_E12', 'SUITE_TRACE_E12')},
                   suites=results)
        if args.tier == 'impacted':
            doc['impact'] = details
        with open(os.path.join(rundir, 'result.json'), 'w', encoding='utf-8') as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
        shutil.copyfile(os.path.join(rundir, 'result.json'), os.path.join(RESULTS, 'latest-%s.json' % args.tier))
        table = ['%-28s %-10s %7s  %s' % ('suite', 'status', 'seconds', 'first failing line / reason')]
        for r in results:
            first = (r.get('first') or [r.get('reason', '')])[0] if r['status'] != 'pass' else ''
            table.append('%-28s %-10s %7.1f  %s' % (r['name'], r['status'], r.get('seconds', 0), first[:120]))
        table.append('')
        for log_name, lines in background.items():
            table.append('BACKGROUND ERROR %s lines %s (reported separately from exit status)' %
                         (log_name, ', '.join(map(str, lines))))
        table.append('tier %s: wall %.1f min (build %.1f s), %s; result %s' % (
            args.tier, wall / 60, b.get('seconds', 0), ', '.join('%s %d' % kv for kv in sorted(counts.items())),
            os.path.relpath(os.path.join(rundir, 'result.json'), ROOT)))
        text = '\n'.join(table)
        with open(os.path.join(rundir, 'summary.txt'), 'w', encoding='utf-8') as f:
            f.write(text + '\n')
        print(text)
        if not args.keep_tmp:
            shutil.rmtree(os.path.join(rundir, 'tmp'), ignore_errors=True)
        return 1 if real else 0
    finally:
        drop_lock()


if __name__ == '__main__':
    sys.exit(main())
