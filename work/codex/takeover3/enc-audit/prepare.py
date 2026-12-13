"""Read seven new-file-only patches. Emit patches under work/e27/suite/tmp, never apply to the checkout."""
import json
from pathlib import Path
import re
import runpy

HOME = Path(__file__).resolve().parent
ROOT = HOME.parents[3]
OUT = ROOT / 'work/e27/suite/tmp/enc6a-codex/patches'
LANES = ('enc-arr-qb', 'enc-arr-d1', 'enc-arr-d2', 'enc-arr-d3', 'enc-arr-d4', 'enc-x2-d1', 'enc-x2-d2')


def files(lane):
    patch = ROOT / 'work/e27/lanes' / lane / (lane + '.patch')
    for chunk in patch.read_text('utf8').split('diff --git ')[1:]:
        lines = chunk.splitlines()
        start = next(i for i, line in enumerate(lines) if line.startswith('@@ '))
        name = lines[start-1].removeprefix('+++ b/')
        if (lines[start-2] != '--- /dev/null' or not re.fullmatch(r'(?:data/original-client/encounters|tools|tests)/[A-Za-z0-9._/-]+\.(?:json|py)', name)
                or '..' in Path(name).parts or lines[0] != f'a/{name} b/{name}'):
            raise ValueError(name)
        body = lines[start+1:]
        no_lf = body[-1] == r'\ No newline at end of file'
        if no_lf:
            body.pop()
        if lines[start] != f'@@ -0,0 +1,{len(body)} @@' or any(not l.startswith('+') for l in body):
            raise ValueError('Unexpected hunk for ' + name)
        yield name, '\n'.join(l[1:] for l in body) + ('' if no_lf else '\n')


def adapt(lane, name, text):
    if lane == 'enc-arr-d2':
        if name.endswith('/enc-12.json'):
            return None
        text = text.replace('  "enc-12.json",\n', '').replace('12: 1303, ', '')
        text = text.replace("d[12]['bosses'][2]['abilities'][1]", "d[57]['bosses'][0]['abilities'][0]")
        text = text.replace("    if idx.get('registered')", """    if data is None and (idx.get('files') != ['enc-%d.json' % c for c in FILES] or (d0 / 'enc-12.json').exists()):
        issues.append('index mismatch or duplicate CFC 12 (owned by d3)')
    if idx.get('registered')""")
    if lane in ('enc-arr-qb', 'enc-x2-d1'):
        module = HOME.parent / lane / 'portable.py'
        return runpy.run_path(str(module))['refresh'](text, name)
    if name.endswith('.py'):
        # Use the installed sibling tree or the caller's explicit sheet directory.
        depth = len(Path(name).parts)-1
        text = re.sub(r'TC sheets   .*/named_tables/exd ', 'TC sheets   E27_EXD ', text)
        text = re.sub(r"""["'][A-Z]:/[^"']+/named_tables/exd["']""",
                      lambda m: f'(Path(__file__).resolve().parents[{depth}].parent / "FINAL FANTASY XIV TC/\u7d20\u6750\u63d0\u53d6/named_tables/exd")', text)
        text = re.sub(r'^REPO = os.environ.get\("E28_REPO", "[^"]+"\)', 'REPO = os.environ.get("E28_REPO") or str(ROOT)', text, flags=re.M)
        if (lane in ('enc-arr-d3', 'enc-arr-d4') and '/build_' in name) or (lane == 'enc-arr-d3' and '/check_' in name):
            text = text.replace('from pathlib import Path', 'import os\nfrom pathlib import Path')
            text = text.replace('= Path((Path(__file__)', '= Path(os.environ.get("E27_EXD") or (Path(__file__)')
    return text


def main():
    if not OUT.resolve().is_relative_to(ROOT / 'work/e27/suite/tmp'):
        raise ValueError(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    seen = set()
    for lane in LANES:
        lines = []
        for name, source in files(lane):
            text = adapt(lane, name, source)
            if text is None:
                continue
            if name in seen or re.search(r'(?i)\b[A-Z]:[/\\]', text):
                raise ValueError(name)
            seen.add(name)
            if name.endswith('.py'):
                text = re.sub(r"""json\.load\(open\((.+?), encoding=['"]utf-?8['"]\)\)""",
                              r"json.loads(Path(\1).read_text(encoding='utf8'))", text)
                compile(text, name, 'exec')
            else:
                json.loads(text)
            body = text.splitlines()
            lines.extend([f'diff --git a/{name} b/{name}', 'new file mode 100644', '--- /dev/null', '+++ b/' + name,
                          f'@@ -0,0 +1,{len(body)} @@', *('+' + l for l in body)])
            if not text.endswith('\n'):
                lines.append(r'\ No newline at end of file')
        (OUT / (lane + '.patch')).write_bytes(('\n'.join(lines) + '\n').encode())
    print(len(seen), 'unique encounter files')


if __name__ == '__main__':
    main()
