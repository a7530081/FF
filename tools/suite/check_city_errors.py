"""Verify parent and worker failure reporting without opening a game, map or save."""
import re
import subprocess
import sys


def check(dotnet, dll, scratch):
    # The same path cannot be both the root and a descendant suite scratch folder.
    for mode in ('--parallel-frost', '--parallel-copperbell', '--parallel-cities'):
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
    check(*sys.argv[1:])
