"""Offline preflight for default catalog isolation and generated data. Never rebuilds on disk."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DATA = 'data/original-client/'
CHECKS = (
    'work/e26/tools/build_intro_tour.py',
    'tools/original-client/opening/build_opening_exits.py',
    'tools/original-client/travel/build_room_warps.py',
    'tools/original-client/quests/build_scene_flags.py',
    'tools/story/build_quest_vars.py',
)


def check(script):
    try:
        result = subprocess.run([sys.executable, '-B', script, '--check'], cwd=ROOT,
                                capture_output=True, timeout=120)
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def rows(name, key='quests', field='questId'):
    records = json.loads((ROOT / DATA / name).read_bytes())[key]
    mapping = {q[field]: q for q in records}
    if not mapping or len(mapping) != len(records):
        raise ValueError('empty or duplicate ids in ' + name)
    return mapping


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='HEAD', help='commit before the batch')
    args = parser.parse_args()
    base = subprocess.check_output(['git', 'rev-parse', '--verify', '--end-of-options',
                                    args.base + '^{commit}'], cwd=ROOT, text=True).strip()
    playable = rows('quests/playable.json')
    intro = rows('quests/intro-tour.json')
    exits = rows('opening/exits.json', 'exits', 'quest')
    attune = {i for i, q in playable.items() if 'attune' in q.get('capabilities', [])}
    checks = {'intro/attune/exits': intro.keys() == attune == exits.keys()}
    for name in ('quests/playable.json', 'quests/intro-tour.json', 'opening/exits.json'):
        original = subprocess.check_output(['git', 'show', base + ':' + DATA + name], cwd=ROOT)
        checks[name] = json.loads(original) == json.loads((ROOT / DATA / name).read_bytes())
    print('base', base[:12], 'playable', len(playable), 'intro', len(intro), 'exits', len(exits))
    with ThreadPoolExecutor(max_workers=4) as pool:
        checks.update(zip(CHECKS, pool.map(check, CHECKS)))
    for name, passed in checks.items():
        print('PASS' if passed else 'FAIL', name)
    return int(not all(checks.values()))


if __name__ == '__main__':
    raise SystemExit(main())
