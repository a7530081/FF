"""Copy the replay-real-host lane (work/e27/lanes/replay-real-host/replay-real-host.patch) into tools/suite/tests/replay_host/.

The lane patch adds six new files under tests/ and work/original-client-run/. The suite may not write there, so this script
extracts the same files (byte for byte apart from one ProjectReference path) into its own folder:

  tools/suite/tests/replay_host/Reimagined.ReplayHost/{Reimagined.ReplayHost.csproj, Program.cs}   (stdio host, no socket)
  tools/suite/tests/replay_host/py/{real_host_kit.py, live_replay_data.py, test_live_replay_host.py, test_real_host_kit.py}

The python files find the real front modules through REPLAY_FRONT_DIR and the project through REPLAY_PROJECT_ROOT (both set by
tools/suite/run.py), so nothing else is changed. The sha256 of the patch is written to replay_host/SOURCE.txt; run.py warns when the
lane patch changes afterwards (rerun this script then). Stdlib only. Usage: python tools/suite/extract_replay.py
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
PATCH = os.path.join(ROOT, 'work', 'e27', 'lanes', 'replay-real-host', 'replay-real-host.patch')
OUT = os.path.join(HERE, 'tests', 'replay_host')
TARGETS = {
    'tests/Reimagined.ReplayHost/Reimagined.ReplayHost.csproj': 'Reimagined.ReplayHost/Reimagined.ReplayHost.csproj',
    'tests/Reimagined.ReplayHost/Program.cs': 'Reimagined.ReplayHost/Program.cs',
    'work/original-client-run/live_replay_data.py': 'py/live_replay_data.py',
    'work/original-client-run/real_host_kit.py': 'py/real_host_kit.py',
    'work/original-client-run/test_real_host_kit.py': 'py/test_real_host_kit.py',
    'work/original-client-run/test_live_replay_host.py': 'py/test_live_replay_host.py',
}
# the csproj sits two levels deeper than in the lane (tools/suite/tests/replay_host/X instead of tests/X)
REF_OLD = '../../src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj'
REF_NEW = '../../../../../src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj'


def new_files(text):
    """{path: content} for every '--- /dev/null' hunk of a git patch (new files only; anything else is refused)"""
    files, cur, body = {}, None, None
    for line in text.split('\n'):
        if line.startswith('diff --git '):
            if cur is not None:
                files[cur] = '\n'.join(body) + '\n'
            cur, body = None, None
        elif line.startswith('+++ b/'):
            cur, body = line[6:], []
        elif line.startswith('--- ') and line != '--- /dev/null':
            raise SystemExit('refusing: the patch edits an existing file: ' + line)
        elif cur is not None and body is not None and not line.startswith('@@'):
            if line.startswith('+'):
                body.append(line[1:])
            elif line.startswith('\\'):
                pass
            elif line == '':
                continue
            else:
                raise SystemExit('refusing: unexpected line in a new-file hunk of %s: %r' % (cur, line[:60]))
    if cur is not None:
        files[cur] = '\n'.join(body) + '\n'
    return files


def main():
    raw = open(PATCH, 'rb').read()
    text = raw.decode('utf-8').replace('\r\n', '\n')
    files = new_files(text)
    missing = [p for p in TARGETS if p not in files]
    if missing:
        raise SystemExit('lane patch lacks %s' % missing)
    for src, dst in TARGETS.items():
        body = files[src]
        if dst.endswith('.csproj'):
            if REF_OLD not in body:
                raise SystemExit('csproj ProjectReference changed in the lane patch; update extract_replay.py')
            body = body.replace(REF_OLD, REF_NEW)
        path = os.path.join(OUT, dst)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(body)
        print('wrote', os.path.relpath(path, ROOT))
    with open(os.path.join(OUT, 'SOURCE.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('work/e27/lanes/replay-real-host/replay-real-host.patch sha256 %s\n' % hashlib.sha256(raw).hexdigest())
        f.write('extracted by tools/suite/extract_replay.py; only change: the csproj ProjectReference path (%s -> %s)\n' % (REF_OLD, REF_NEW))
    return 0


if __name__ == '__main__':
    sys.exit(main())
