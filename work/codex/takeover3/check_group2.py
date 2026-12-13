"""Inspect added files in the local group 2 manifest without applying or running them."""
import ast
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
LANES = ROOT / 'work/e27/lanes'


def added_files(step):
    patch = (ROOT / step['patch']).resolve()
    if not patch.is_relative_to(LANES) or step.get('exclude') or step.get('include'):
        raise ValueError('unexpected folder or filter')
    raw = patch.read_bytes()
    if hashlib.sha256(raw).hexdigest() != step['sha256']:
        raise ValueError('changed patch')
    subprocess.run(['git', 'apply', '--check', str(patch)], cwd=ROOT, check=True)
    chunks = re.split(rb'(?m)^diff --git ', raw)
    if len(chunks) == 1:
        raise ValueError('no diff')
    for chunk in chunks[1:]:
        head, sep, body = chunk.partition(b'\n@@ ')
        match = re.search(rb'(?m)^\+\+\+ b/([A-Za-z0-9_./-]+)\r?$', head)
        if not sep or not match or b'new file mode 100644' not in head or b'--- /dev/null' not in head:
            raise ValueError('not a new regular file')
        name = match.group(1).decode()
        if not name.startswith(('data/original-client/quests/e27-', 'data/original-client/systems/doh-stage1/',
                                'tools/', 'tests/')) or '..' in Path(name).parts:
            raise ValueError('unexpected target ' + name)
        header, _, payload = body.partition(b'\n')
        lines = payload.splitlines()
        if lines and lines[-1].startswith(b'\\ No newline'):
            lines.pop()
        count = re.match(rb'-0,0 \+1(?:,(\d+))? @@', header)
        if not count or len(lines) != int(count[1] or 1) or any(not s.startswith(b'+') for s in lines):
            raise ValueError('unexpected hunk ' + name)
        yield name, b'\n'.join(s[1:] for s in lines).decode('utf-8-sig')


def main():
    steps = json.loads((LANES / 'integration-manifest.json').read_bytes())['applySteps'][28:60]
    if [x['step'] for x in steps] != list(range(29, 61)):
        raise ValueError('unexpected order')
    seen, counts, quest = {}, Counter(), defaultdict(list)
    for step in steps:
        for name, text in added_files(step):
            if name.casefold() in seen or (ROOT / name).exists():
                raise ValueError('duplicate or occupied ' + name)
            seen[name.casefold()] = name
            ext = Path(name).suffix
            counts[ext] += 1
            if ext == '.json':
                data = json.loads(text)
                if isinstance(data, dict) and 'questId' in data and 'steps' in data:
                    q = data['questId']
                    quest[q].append((step['lane'], data))
                    if Path(name).stem.isdecimal() and int(Path(name).stem) != q:
                        raise ValueError('id mismatch ' + name)
            elif ext == '.py':
                ast.parse(text, filename=name)
            elif ext not in ('.cs', '.csproj', '.md', '.txt'):
                raise ValueError('unexpected file type ' + name)
    print('patches', len(steps), 'files', len(seen), dict(counts))
    print('distinct standalone definitions', len(quest))
    for q, rows in sorted(quest.items()):
        if len(rows) < 2:
            continue
        fields = sorted({k for _, row in rows for k in row
                         if any(row.get(k) != other.get(k) for _, other in rows)})
        print('duplicate', q, [lane for lane, _ in rows], 'different keys', fields)
    ignored = subprocess.run(['git', 'check-ignore', '-z', '--stdin'], cwd=ROOT,
                             input=b'\0'.join(n.encode() for n in sorted(seen.values())), capture_output=True)
    if ignored.returncode not in (0, 1):
        raise ValueError('check-ignore failed')
    print('ignored paths', ignored.stdout.count(b'\0'))
    for path in ignored.stdout.split(b'\0'):
        if path:
            print('ignored', path.decode())


if __name__ == '__main__':
    main()
