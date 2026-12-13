"""Offline SB 152-159 audit. Set E27_TC_EXD to the TC named_tables/exd directory."""
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from sb_profile import STATIC, defaults, exd_path

ROOT = Path(__file__).resolve().parents[4]
REGS = [
  "data/original-client/quests/e27-x-sb-1/register.json",
  "data/original-client/quests/e27-x-sb-2/register.json",
  "data/original-client/quests/e27-x-sb-3/register.json",
  "data/original-client/quests/e27-x-sb-4/register.json",
  "data/original-client/quests/e27-sb-jobs/register.json",
  "data/original-client/duties/e27-sb/register.json",
  "data/original-client/e27-sb-currents/register.json",
  "data/original-client/quests/e27-sb-optional/register.json"
]
TESTS = [
  [
    "data/original-client/quests/e27-x-sb-1/check.py",
    [
      "--sheets"
    ]
  ],
  [
    "data/original-client/quests/e27-x-sb-1/test_check.py",
    [
      "--sheets"
    ]
  ],
  [
    "data/original-client/quests/e27-x-sb-2/check_xsb2.py",
    [
      "--selftest"
    ]
  ],
  [
    "data/original-client/quests/e27-x-sb-3/check_x_sb_3.py",
    [
      "--selftest"
    ]
  ],
  [
    "tools/original-client/quests/e27_x_sb_4/check.py",
    []
  ],
  [
    "tools/original-client/quests/e27_x_sb_4/test_check.py",
    []
  ],
  [
    "data/original-client/quests/e27-sb-jobs/check_c5_sb_jobs.py",
    [
      "--negative"
    ]
  ],
  [
    "data/original-client/duties/e27-sb/check_e27_sb.py",
    [
      "--selftest"
    ]
  ],
  [
    "data/original-client/duties/e27-sb/test_e27_sb.py",
    []
  ],
  [
    "data/original-client/e27-sb-currents/check_sb_currents.py",
    [
      "--selftest"
    ]
  ],
  [
    "data/original-client/quests/e27-sb-optional/check.py",
    [
      "--sheets"
    ]
  ],
  [
    "data/original-client/quests/e27-sb-optional/test_check.py",
    [
      "--sheets"
    ]
  ]
]


REBUILD = [
  [
    "data/original-client/e27-sb-abilities/build_abilities.py",
    [
      ".",
      "{tmp}/regen"
    ],
    "regen/data/original-client/e27-sb-abilities",
    16
  ],
  [
    "data/original-client/e27-sb-currents/build_sb_currents.py",
    [
      "--out",
      "{tmp}/flight"
    ],
    "flight",
    1
  ]
]


def load(p):
    return json.loads(p.read_bytes())


def check(ok, why):
    if not ok:
        raise ValueError(why)


def inert(reg, index):
    rows = reg.get('quests', [])
    return (all(reg.get(k) is False for k in ('enabled', 'live', 'registered'))
            and [q['questId'] for q in rows] == (
                [68053, 68054, 68055, 68057, 68059, 68067, 68075, 68077, 68081] if index == 2 else [])
            and all(q.get('enabled') is False and q.get('blockedBy') for q in rows))


def verify():
    present = defaults(ROOT)
    seen = set()
    for i, name in enumerate(REGS):
        path = ROOT / name
        reg = load(path)
        check(inert(reg, i), name)
        for flag in ('enabled', 'registered', 'live'):
            check(not inert(dict(reg, **{flag: True}), i), flag)
        if i not in (5, 6):
            served = reg.get('served', {})
            check(sorted(reg.get('servedCapabilities', served.get('capabilities'))) == sorted(STATIC), name)
            if 'territories' in served:
                check(sorted(served['territories']) == sorted(present), name)
        if i < 4:
            ids = (reg['slice']['ids'] if 'slice' in reg else
                   [q['questId'] for q in load(path.with_name('inventory.json'))['quests']])
            check(len(set(ids)) == len(ids) == (40 if i == 3 else 41), name)
            check(seen.intersection(ids) == ({68498} if i == 3 else set()), name)
            seen.update(ids)
    playable = load(ROOT / 'data/original-client/quests/playable.json')['quests']
    check(len(seen) == 162 and not seen.intersection(q['questId'] for q in playable), 'MSQ registration')
    print('PASS: 162 unique MSQ, overlap 68498, 24 flag mutations, NPC file coverage', len(present))


def run(work, item):
    file, args = item
    env = dict(os.environ, E27_REPO=str(ROOT), REPO_ROOT=str(ROOT),
               E27_TABLES=str(exd_path()), E27_TC_EXD=str(exd_path()), TMP=work, TEMP=work, TMPDIR=work)
    proc = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(ROOT / file), *args],
                          cwd=ROOT, env=env, capture_output=True, encoding='utf8')
    if proc.returncode:
        raise ValueError(file + '\n' + proc.stdout[-1600:] + proc.stderr[-1600:])
    print('PASS', file)


if __name__ == '__main__':
    verify()
    base = ROOT / 'work/e27/suite/tmp/e27-152-159-sb'
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda item: run(tmp, item), TESTS))
        for script, args, sub, count in REBUILD:
            run(tmp, (script, [arg.replace('{tmp}', tmp) for arg in args]))
            rows = list((Path(tmp) / sub).glob('*.json'))
            check(len(rows) == count, script)
            for p in rows:
                check(load(p) == load((ROOT / script).with_name(p.name)), p.name)
        print('PASS: 17 rebuilt JSON comparisons')
