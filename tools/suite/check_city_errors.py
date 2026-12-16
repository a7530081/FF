"""Verify parent and worker failure reporting without opening a game, map or save."""
import re
import subprocess
import sys


def check(dotnet, dll, scratch):
    # The same path cannot be both the root and a descendant suite scratch folder.
    for mode in ('--parallel-limsa', '--parallel-frost', '--parallel-copperbell', '--parallel-cities'):
        proc = subprocess.run([dotnet, dll, scratch, scratch, mode], capture_output=True,
                              encoding='utf-8', errors='replace', timeout=45)
        summary = re.findall(r'ArrCities failed \(pid (\d+)\): System.InvalidOperationException: '
                             + re.escape(mode) + r' workers failed \((\d+) total\): ([^\r\n]+)', proc.stderr)
        errors = re.findall(r'ArrCities failed \(pid (\d+)\): System.ArgumentException: Expected suite scratch path\.', proc.stderr)
        if proc.returncode != 1 or len(summary) != 1 or proc.stdout.strip() or 'Unhandled exception' in proc.stderr:
            raise RuntimeError((mode, proc.returncode, proc.stderr[-2400:], proc.stdout[-200:]))
        parent, total, detail = summary[0]
        children = re.findall(r'#(\d+) pid (\d+) exit 1\b', detail)
        if not (1 <= int(total) <= 4 and (mode != '--parallel-cities' or total == '3')
                and [int(i) for i, _ in children] == list(range(int(total)))
                and sorted(pid for _, pid in children) == sorted(errors)
                and len(set(errors)) == int(total) and parent not in errors):
            raise RuntimeError((mode, summary, errors))
        print('PASS', mode, total, 'worker failures reported with matching PIDs and parent exit 1')


if __name__ == '__main__':
    if sys.argv[1] == '--limsa':
        dotnet, dll, scratch = sys.argv[2:]
        # Invalid parent must fail before any test character or map is loaded.
        with subprocess.Popen([dotnet, dll, scratch, scratch], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, encoding='utf-8', errors='replace') as proc:
            try:
                out, err = proc.communicate(timeout=45)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate()
                raise
            expected = f'ArrLimsa failed (pid {proc.pid}): System.ArgumentException: Expected suite scratch path'
            if (proc.returncode != 1 or out.strip() or err.count(expected) != 1
                    or 'Unhandled exception' in err or 'Program.cs.inc' not in err):
                raise RuntimeError((proc.returncode, err[-1200:], out[-200:]))
            print('PASS ArrLimsa handled invalid scratch with matching PID, stack and exit 1')
    else:
        check(*sys.argv[1:])
