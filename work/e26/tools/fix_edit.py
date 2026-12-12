"""E26-fix helper: exact, counted text replacement that keeps a file's line endings (the edit list is a Python file given on argv)."""
import runpy
import sys


def apply(path, pairs):
    raw = open(path, 'rb').read()
    crlf = b'\r\n' in raw
    text = raw.decode('utf-8').replace('\r\n', '\n')
    for old, new in pairs:
        if text.count(old) != 1:
            raise SystemExit('%s: expected exactly one match, found %d: %r' % (path, text.count(old), old[:80]))
        text = text.replace(old, new)
    if crlf:
        text = text.replace('\n', '\r\n')
    open(path, 'wb').write(text.encode('utf-8'))
    print('edited', path, len(pairs))


if __name__ == '__main__':
    for path, pairs in runpy.run_path(sys.argv[1])['EDITS']:
        apply(path, pairs)
