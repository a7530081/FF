"""Round-trip editing of curated/kit JSON (indent=1, ensure_ascii=False, CRLF); refuses to write if the file does not round-trip."""
import json
def load(path):
    raw = open(path, encoding='utf-8', newline='').read()
    d = json.loads(raw)
    nl = '\r\n' if '\r\n' in raw else '\n'
    trailing = raw.endswith(nl)
    if json.dumps(d, ensure_ascii=False, indent=1).replace('\n', nl) + (nl if trailing else '') != raw:
        raise SystemExit('not round-trippable: ' + path)
    return d, nl, trailing
def save(path, d, nl, trailing):
    s = json.dumps(d, ensure_ascii=False, indent=1).replace('\n', nl) + (nl if trailing else '')
    open(path, 'w', encoding='utf-8', newline='').write(s)
