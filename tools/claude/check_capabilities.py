#!/usr/bin/env python3
"""Compare the quest capability lists of the Python front and the .NET rules host.

The two lists must stay identical (request R0 of the live line): the playable-quest generator reads the C# list, the front gates offers
with the Python list, and a mismatch keeps quests off the offer list or locks class actions.

    python tools/claude/check_capabilities.py            # run from the project root
    python tools/claude/check_capabilities.py --root D:/path/to/project

Exit code 0 = identical, 1 = different, 2 = a list could not be found. Reads two source files, writes nothing.
"""
import argparse
import os
import re
import sys

PY_FILE = os.path.join('work', 'original-client-run', 'event_flow.py')
CS_FILE = os.path.join('src', 'Reimagined.Runs', 'ClientQuests.cs')

PY_RE = re.compile(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', re.M)
CS_RE = re.compile(r'FrontServedCapabilities\s*=\s*new\s+HashSet<string>\s*\([^)]*\)\s*\{([^}]*)\}')
NAME_RE = re.compile(r'''["']([a-z0-9-]+)["']''')


def parse_python(text):
    """The names in the front's SUPPORTED_CAPABILITIES set literal, or None when the assignment is not found."""
    m = PY_RE.search(text)
    return set(NAME_RE.findall(m.group(1))) if m else None


def parse_csharp(text):
    """The names in the rules host's FrontServedCapabilities initializer, or None when it is not found."""
    m = CS_RE.search(text)
    return set(NAME_RE.findall(m.group(1))) if m else None


def compare(front, host):
    """(only in the front, only in the rules host), both sorted."""
    return sorted(front - host), sorted(host - front)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--root', default='.', help='project root (default: current folder)')
    a = ap.parse_args(argv)
    lists = {}
    for label, rel, parse in (('front', PY_FILE, parse_python), ('rules host', CS_FILE, parse_csharp)):
        path = os.path.join(a.root, rel)
        try:
            with open(path, encoding='utf-8') as f:
                got = parse(f.read())
        except OSError as e:
            print('cannot read %s: %s' % (rel, e.strerror))
            return 2
        if got is None:
            print('capability list not found in %s (the declaration changed shape; update this tool)' % rel)
            return 2
        lists[label] = got
        print('%-10s %s: %s' % (label, rel.replace(os.sep, '/'), ', '.join(sorted(got)) or '(empty)'))
    only_front, only_host = compare(lists['front'], lists['rules host'])
    if not only_front and not only_host:
        print('OK: the two lists are identical (%d capabilities)' % len(lists['front']))
        return 0
    if only_front:
        print('DIFFERENT: only in the front: %s' % ', '.join(only_front))
    if only_host:
        print('DIFFERENT: only in the rules host: %s' % ', '.join(only_host))
    return 1


if __name__ == '__main__':
    sys.exit(main())
