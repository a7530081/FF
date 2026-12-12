"""Offline E27 entrance normalization. Read portable inputs, never edit or apply them."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
SOURCE = WORK / 'expansion-handoff/portable-duties'
EXPECTED = {
    'shb': [656, 657, 666, 676, 687, 692, 714, 738, 746],
    'ew': [783, 787, 790, 792, 796, 802, 844, 869, 886, 964],
    'dt': [826, 831, 832, 984, 1030, 1061],
}
REMOVE = '+  "marker": null,\n'


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def unique(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), 'duplicate JSON member')
    return result


def digest(text):
    return sha256(text.encode('utf8')).hexdigest()


def read(path):
    require(path.resolve() == path, 'indirect input')
    return path.read_bytes().decode('utf8').replace('\r\n', '\n')


def decode(patch, row):
    lines = patch.split('\n')
    require(lines.pop() == '', 'final newline')
    entries = {}
    n = 0
    for path in row['targets']:
        root = 'data/original-client/proposals/' + row['version'] + '-duties/'
        require(path.startswith(root) and re.fullmatch(r'(duties/cfc-\d+|result-contracts/\d+|contracts/\d+/\d+)\.json',
                                                      path[len(root):]), 'bad target')
        require(path not in entries and lines[n:n+4] == [
            f'diff --git a/{path} b/{path}', 'new file mode 100644', '--- /dev/null', '+++ b/' + path],
            'must be a single new file')
        header = re.fullmatch(r'@@ -0,0 \+1,(\d+) @@', lines[n+4])
        require(header, 'unexpected hunk header')
        count = int(header[1])
        start = n + 5
        n = start + count
        chunk = lines[start:n]
        require(len(chunk) == count and all(line.startswith('+') for line in chunk), 'hunk length')
        entries[path] = json.loads('\n'.join(line[1:] for line in chunk), object_pairs_hook=unique)
    require(n == len(lines), 'unlisted content')
    return entries


def convert(text, row):
    before = decode(text, row)
    cfc, tag = row['cfc'], row['version']
    target = f'data/original-client/proposals/{tag}-duties/duties/cfc-{cfc}.json'
    duty = before[target]
    require(duty['duty']['cfc'] == cfc, 'wrong CFC')
    entrance = duty.get('entrance', {})
    require(isinstance(entrance, dict), 'non-object entrance')
    is_null = 'marker' in entrance and entrance['marker'] is None
    require(is_null == (cfc in EXPECTED.get(tag, [])), 'changed explicit null inventory')
    if not is_null:
        return text
    require(text.count(REMOVE) == 1 and row['targets'][0] == target, 'marker scope')
    if cfc == 656:
        link = duty['instanceContent']['bossNameLink']
        require(link['bnpcNameId'] is None and link['tcName'] is None and not duty['bosses'],
                'must start with the reviewed portable version')
    # Edit one literal line and its hunk count only, retaining all other bytes after LF normalization.
    start = text.index('@@ -0,0 +1,')
    end = text.index('\n', start)
    old = text[start:end]
    size = int(re.fullmatch(r'@@ -0,0 \+1,(\d+) @@', old)[1])
    new = text[:start] + f'@@ -0,0 +1,{size-1} @@' + text[end:].replace(REMOVE, '', 1)
    del entrance['marker']
    after = decode(new, row)
    require(json.dumps(before) == json.dumps(after), 'unexpected JSON change')
    require('marker' not in after[target]['entrance'], 'marker not omitted')
    return new


def run(generate):
    manifest = json.loads(read(SOURCE / 'manifest.json'), object_pairs_hook=unique)
    stack, seen, targets, out, info = [], set(), set(), {}, []
    for row in manifest['patches']:
        tag, cfc, name = row['version'], row['cfc'], row['portable']
        require(tag in ('hw','sb','shb','ew','dt') and name == f'{tag}/cfc-{cfc}.patch' and
                type(cfc) == int and cfc not in seen, 'duplicate or unexpected patch')
        seen.add(cfc)
        require(not targets.intersection(row['targets']), 'duplicate output')
        targets.update(row['targets'])
        original = read(SOURCE / name)
        require(digest(original) == row['portableSha256LF'], 'source SHA mismatch: '+name)
        new = convert(original, row)
        if new != original:
            out[name] = new
            info.append(dict(cfc=cfc, version=tag, portable=name, replacement=name,
                             portableSha256LF=digest(original), replacementSha256LF=digest(new),
                             omitted='/entrance/marker', originalLine=original[:original.index(REMOVE)].count('\n')+1))
        stack.append(new)
    require(len(stack) == 74 and len(targets) == 150 and len(out) == 25, 'stack counts')
    require(set(out) == {f'{tag}/cfc-{number}.patch' for tag, ids in EXPECTED.items() for number in ids}, 'scope')
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_CEILING_DIRECTORIES=str(HERE.parent), GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
    for batch in (list(out.values()), stack):
        subprocess.run(['git','apply','--no-index','--check','-'], cwd=HERE, env=env,
                       input=''.join(batch).encode('utf8'), check=True)
    out['SHA256SUMS'] = ''.join(f'{digest(out[key])}  {key}\n' for key in sorted(out))
    out['manifest.json'] = json.dumps(dict(
        sourceRoot='work/codex/expansion-handoff/portable-duties', replacementRoot='work/codex/takeover2/xrev-markers',
        registered=False, live=False, staticOnly=True, replacementCount=25, retainedCount=49,
        checkedJsonCount=len(targets), entranceCoordinates='OPEN', patches=info), indent=2) + '\n'
    for rel, data in out.items():
        path = HERE / rel
        require(path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1), rel)
        if generate:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data.encode('utf8'))
        require(read(path) == data, 'output mismatch '+rel)
    require({f.relative_to(HERE).as_posix() for f in HERE.glob('**/*.patch')} ==
            set(out) - {'SHA256SUMS','manifest.json'}, 'unexpected patches')
    print('PASS: 25 null markers omitted; 49 inputs unchanged; 150 JSON; git apply --check on 25 and 74.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--generate', action='store_true')
    run(parser.parse_args().generate)
