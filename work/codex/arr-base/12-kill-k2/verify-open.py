"""Recheck an OPEN layer against an isolated, fully patched clone; leave the source checkout intact."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARR = HERE.parent
REPO = ARR.parents[2]


def run(args, checkout, env):
    proc = subprocess.run(args, cwd=checkout, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    output = proc.stdout.decode('utf-8', errors='replace')
    if proc.returncode:
        raise RuntimeError(output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('layer', choices=['12-kill-k2', '13-emote', '14-event-npc'])
    parser.add_argument('checkout', type=Path)
    parser.add_argument('--gold-dir', type=Path, required=True, help='directory containing the four previously measured files')
    args = parser.parse_args()
    root = args.checkout.resolve(strict=True)
    if not root.is_relative_to(ARR) or not (root / '.git').is_dir():
        parser.error('supply an isolated checkout within work/codex/arr-base')
    if not (root / 'docs/MASTER-SPEC-V3.1.md').is_file():
        parser.error('isolated project anchor is missing; prevent FindUp from reaching the main tree')
    layer = ARR / args.layer
    tmp = root / 'open-layer-checks' / args.layer
    tmp.mkdir(parents=True, exist_ok=True)
    config = tmp / 'NuGet.Config'
    config.write_text('<configuration><packageSources><clear/></packageSources></configuration>', encoding='utf-8')
    env = dict(os.environ, PYTHONUTF8='1', DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tmp / 'cli'), NUGET_PACKAGES=str(tmp / 'packages'),
               DOTNET_NOLOGO='1', DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1', DOTNET_CLI_TELEMETRY_OPTOUT='1',
               MSBUILDDISABLENODEREUSE='1', REIMAGINED_QUESTS_TMP=str(root / 'lane-events' / args.layer))
    py = [sys.executable, '-B', '-X', 'utf8']
    audit = json.loads(run(py + [layer / 'audit.py', root], root, env))
    if audit != json.loads((layer / 'audit.json').read_bytes()):
        raise ValueError('audit differs; inspect changed row before updating')
    route = json.loads(run(py + [ARR / '08-eobj/recount.py', root], root, env))['after']
    if route != json.loads((ARR / '11-instance-duty/route.json').read_bytes())['after']:
        raise ValueError('route changed')
    sdk = REPO / 'work/engine_route/dotnet/dotnet.exe'
    project = root / 'tests/Reimagined.Quests.Checks'
    run([sdk, 'restore', project, '--configfile', config, '--disable-build-servers'], root, env)
    log = run([sdk, 'run', '--project', project, '--no-restore', '--disable-build-servers',
               '-p:UseSharedCompilation=false'], root, env)
    counts = re.search(r'QUEST CHECKS (\d+)/(\d+)', log)
    if not counts or counts[1] != counts[2]:
        raise ValueError(log)
    suite = 'test_e19_front.py' if args.layer == '13-emote' else 'test_event_flow.py'
    checked = run(py + [root / 'work/original-client-run' / suite], root, env).strip().splitlines()[-1]
    gold = json.loads((ARR / '11-instance-duty/gold-results.json').read_bytes())['measured']
    names = {'golden': 'verification/build/golden.txt',
             'rotation': 'evidence/jobs/rotation-golden-thm-blm.txt',
             'roles': 'evidence/jobs/rotation-golden-roles.txt',
             'starters': 'evidence/jobs/rotation-golden-starters.txt'}
    verified = {}
    for mode, name in names.items():
        sample = (args.gold_dir / name).read_bytes()
        digest = hashlib.sha256(sample).hexdigest()
        if digest != gold[mode]['sha256'] or len(sample) != gold[mode]['bytes']:
            raise ValueError(f'unexpected {name}')
        verified[mode] = digest
    report = dict(main=run(['git', '-c', f'safe.directory={REPO.as_posix()}', '-C', REPO, 'rev-parse', 'origin/main'], root, env).strip(),
                  checkout=run(['git', 'rev-parse', 'HEAD'], root, env).strip(),
                  questChecks=counts[0], pythonSuite=suite, pythonResult=checked,
                  goldMethod='rehash four existing measured samples; this layer changes no runtime files',
                  sampleHashes=verified, route=route)
    stack = json.loads((root / '07c-stack.json').read_bytes())
    if stack['base'] != report['checkout'] or stack['thin'] or len(stack['stack']) != 11:
        raise ValueError('expected the full 05 through 10c and 07c checkout')
    report['patches'] = {r['patch']: r['canonical_sha256'] for r in stack['stack']}
    if report['main'] != report['checkout']:
        raise ValueError('checkout must match current origin/main at verification')
    (layer / 'verification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
