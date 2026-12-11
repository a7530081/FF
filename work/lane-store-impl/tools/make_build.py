"""Assemble an isolated build tree under work/lane-store-impl/build/ (never builds in place):
copy src/Reimagined.Runs (current, read-only source), apply the HOOKS.md State.cs edit by text replacement to the COPY, add the drop files,
the store checks and (optionally) a copy of Reimagined.OriginalFront with the Program.cs hooks applied (--front), so the hooks compile.
Usage: python -B make_build.py [--front]"""
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
LANE = os.path.join(ROOT, 'work', 'lane-store-impl')
B = os.path.join(LANE, 'build')
DROP = os.path.join(LANE, 'drop')
sys.path.insert(0, os.path.dirname(__file__))
import hooks  # noqa: E402  (the exact edits, shared with HOOKS.md)


def copytree(src, dst):
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns('bin', 'obj'))


def main():
    os.makedirs(B, exist_ok=True)
    runs = os.path.join(B, 'src', 'Reimagined.Runs')
    copytree(os.path.join(ROOT, 'src', 'Reimagined.Runs'), runs)
    hooks.apply_file(os.path.join(runs, 'State.cs'), hooks.STATE_CS)
    for f in ('ClientStore.cs', 'RunService.Store.cs'):
        shutil.copy2(os.path.join(DROP, 'src', 'Reimagined.Runs', f), os.path.join(runs, f))
    front = os.path.join(B, 'src', 'Reimagined.OriginalFront')
    if '--front' in sys.argv:
        for dep in ('Reimagined.Combat', 'Reimagined.Domain', 'Reimagined.Geometry', 'Reimagined.Server'):
            if os.path.isdir(os.path.join(ROOT, 'src', dep)):
                copytree(os.path.join(ROOT, 'src', dep), os.path.join(B, 'src', dep))
        copytree(os.path.join(ROOT, 'src', 'Reimagined.OriginalFront'), front)
        hooks.apply_file(os.path.join(front, 'Program.cs'), hooks.PROGRAM_CS)
        hooks.apply_file(os.path.join(front, 'DutyHost.cs'), hooks.DUTYHOST_CS)
    else:
        os.makedirs(front, exist_ok=True)
    shutil.copy2(os.path.join(DROP, 'src', 'Reimagined.OriginalFront', 'StoreHost.cs'), os.path.join(front, 'StoreHost.cs'))
    copytree(os.path.join(DROP, 'tests', 'Reimagined.Store.Checks'), os.path.join(B, 'tests', 'Reimagined.Store.Checks'))
    print('build tree ready:', B)


if __name__ == '__main__':
    main()
