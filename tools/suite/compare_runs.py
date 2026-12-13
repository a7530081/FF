"""Compare two local suite result.json files without copying diagnostics or machine paths."""
import argparse
import json
from pathlib import Path

BAD = {'fail', 'build-fail', 'timeout', 'stale'}
OK = {'pass', 'flaky-pass'}


def index(doc):
    result = {}
    for row in doc['suites']:
        key, status = row['name'], row['status']
        if key in result or status not in BAD | OK | {'skip'}:
            raise ValueError('duplicate suite or unknown status')
        result[key] = (status, tuple(row.get('first') or ()))
    if not result:
        raise ValueError('empty run')
    return result


def compare(before, after):
    old, new = index(before), index(after)
    changes = {}
    for name in sorted(old.keys() | new.keys()):
        a, prev = old.get(name, (None, ()))
        b, now = new.get(name, (None, ()))
        if b is None or b == 'skip' and a in BAD | OK:
            tag = 'lost_coverage'
        elif b in BAD:
            tag = ('new_failure' if a not in BAD else
                   'changed_failure' if (a, prev) != (b, now) else 'persistent_failure')
        elif b == 'flaky-pass':
            tag = 'retry_pass'
        elif a in BAD and b == 'pass':
            tag = 'recovered'
        elif a is None:
            tag = 'added_' + b
        elif a != b:
            tag = 'status_change'
        else:
            continue
        changes.setdefault(tag, []).append(name)
    return changes


def background_errors(result):
    """Flag asynchronous errors separately from exit-code verdicts. Never follow log paths in JSON."""
    folder = result.parent / 'logs'
    findings = {}
    if folder.is_symlink() or folder.resolve() != result.parent.resolve() / 'logs':
        raise ValueError('unexpected log directory')
    for log in sorted(folder.glob('*.log')):
        if log.is_symlink() or log.resolve().parent != folder.resolve() or not log.is_file():
            continue
        with log.open(encoding='utf-8', errors='replace') as stream:
            hits = [i for i, line in enumerate(stream, 1)
                    if line.startswith(('Exception in thread ', 'RULES HANDLER ERROR Traceback'))]
        if hits:
            findings[log.name] = hits
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('after', type=Path)
    args = parser.parse_args()
    a, b = (json.loads(p.read_text(encoding='utf-8-sig')) for p in (args.before, args.after))
    changes = compare(a, b)
    warnings = background_errors(args.after)
    print(json.dumps(dict(background_errors=warnings, tiers=[a['tier'], b['tier']], build=b['build']['status'],
                          suites=len(b['suites']), changes=changes), indent=2))
    return int(bool(warnings) or b['build']['status'] != 'pass' or 'lost_coverage' in changes
               or any(k.endswith('_failure') for k in changes))


if __name__ == '__main__':
    raise SystemExit(main())
