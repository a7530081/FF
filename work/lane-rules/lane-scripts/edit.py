import sys
def sub(path, old, new, count=1):
    t = open(path, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in t else '\n'
    old = old.replace('\n', nl); new = new.replace('\n', nl)
    if t.count(old) != count: raise SystemExit('%s: expected %d match(es) of %r, found %d' % (path, count, old[:60], t.count(old)))
    open(path, 'w', encoding='utf-8', newline='').write(t.replace(old, new))
