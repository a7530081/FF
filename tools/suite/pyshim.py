"""Run one unmodified python test so that the rules host it starts is the suite's fresh build.

test_bridge.py and test_charamake.py start `dotnet <DLL>` with a hard-coded DLL path under work/original-front-build, which nothing in the
suite rebuilds (work/e27/test-audit.md conclusion 7: it was older than at least 10 sources). Instead of editing those tests, this shim
replaces that one argv element in subprocess.Popen with SUITE_FRONT_DLL (the OriginalFront build in work/e27/suite/artifacts) and then
runs the test file as __main__ (runpy), with its real __file__, so every other line of the test is unchanged.
Usage: python -B tools/suite/pyshim.py <test.py>   (env SUITE_FRONT_DLL). Prints how many launches it redirected (stderr).
"""
import atexit
import os
import runpy
import subprocess
import sys

STALE = os.path.normcase(os.path.join('work', 'original-front-build', 'bin', 'Reimagined.OriginalFront', 'release', 'Reimagined.OriginalFront.dll'))


def main():
    target = os.path.abspath(sys.argv[1])
    fresh = os.environ.get('SUITE_FRONT_DLL')
    if not fresh or not os.path.isfile(fresh):
        print('SUITE SHIM: SUITE_FRONT_DLL is not a file: %r' % fresh, file=sys.stderr)
        return 2
    swapped = [0]
    original = subprocess.Popen.__init__

    def init(self, args, *a, **k):
        if isinstance(args, (list, tuple)):
            new = []
            for x in args:
                if isinstance(x, str) and os.path.normcase(os.path.normpath(x)).endswith(STALE):
                    x = fresh
                    swapped[0] += 1
                new.append(x)
            args = new
        original(self, args, *a, **k)

    subprocess.Popen.__init__ = init
    atexit.register(lambda: print('SUITE SHIM: %d host launch(es) redirected to %s' % (swapped[0], fresh), file=sys.stderr))
    sys.argv = [target] + sys.argv[2:]
    sys.path.insert(0, os.path.dirname(target))
    runpy.run_path(target, run_name='__main__')
    return 0


if __name__ == '__main__':
    sys.exit(main())
