"""Textual (format-preserving, CRLF-safe) edits of the hand-formatted legacy catalog files."""
import json, re

def read(path):
    with open(path, encoding='utf-8', newline='') as f: return f.read()

def write(path, text):
    with open(path, 'w', encoding='utf-8', newline='') as f: f.write(text)

def entry_text(ability):
    return '    ' + json.dumps(ability, ensure_ascii=False)

def append_ability(path, abilities):
    """Append entries after the last element of the top-level "abilities" array (entries are one per line)."""
    t = read(path); nl = '\r\n' if '\r\n' in t else '\n'
    start = t.index('"abilities"')
    end = t.index(nl + '  ]', start)          # closing bracket of the abilities array
    add = ''.join(',' + nl + entry_text(a) for a in abilities)
    return write(path, t[:end] + add + t[end:])

def add_ids(path, job_id, list_name, ids):
    t = read(path)
    m = re.search(r'\{\s*"id"\s*:\s*"%s"\s*,' % re.escape(job_id), t)
    if not m: raise SystemExit('job %s not found in %s' % (job_id, path))
    k = t.index('"%s"' % list_name, m.start())
    # make sure we stayed inside this job (next job object starts with {"id"... after the list)
    open_b = t.index('[', k); close_b = t.index(']', open_b)
    body = t[open_b + 1:close_b]
    existing = json.loads('[' + body + ']')
    new = [i for i in ids if i not in existing]
    if not new: return
    ins = ''.join(',' + json.dumps(i, ensure_ascii=False) for i in new)
    write(path, t[:close_b] + ins + t[close_b:])

def append_ability_pretty(path, ability, base_indent=2):
    """For pretty-printed (indent=1) catalogs: append one object at the end of the "abilities" array in the same style."""
    t = read(path); nl = '\r\n' if '\r\n' in t else '\n'
    start = t.index('"abilities"')
    end = t.index(nl + ' ]', start)
    body = json.dumps(ability, ensure_ascii=False, indent=1).split('\n')
    text = (',' + nl) + nl.join(' ' * base_indent + line for line in body)
    write(path, t[:end] + text + t[end:])

def add_ids_pretty(path, job_id, list_name, ids):
    t = read(path); nl = '\r\n' if '\r\n' in t else '\n'
    m = re.search(r'"id"\s*:\s*"%s"' % re.escape(job_id), t)
    k = t.index('"%s"' % list_name, m.start())
    open_b = t.index('[', k); close_b = t.index(']', open_b)
    existing = json.loads('[' + t[open_b + 1:close_b] + ']')
    new = [i for i in ids if i not in existing]
    if not new: return
    ins = ''.join(',' + nl + '    ' + json.dumps(i, ensure_ascii=False) for i in new)
    last = t.rindex('"', open_b, close_b) + 1
    write(path, t[:last] + ins + t[last:])
