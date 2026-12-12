"""Build and validate derived E27 duty proposals. No server, save or runtime access."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import os
import re
import subprocess

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
SETS = {'hw': ('03-duty-results', 14), 'sb': ('duties', 13),
        'shb': ('duty-results', 15), 'ew': ('duty-results', 18), 'dt': ('duty-results', 14)}
ABS = re.compile(r'(?i)[a-z]:[\\/]|file:/|^[/\\]|^~[/\\]|%USERPROFILE%|\$env:')
SOURCE = re.compile(r'(?m)^(\+  "source": )("(?:[^"\\]|\\.)*")(,?)$')


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read(path):
    return path.read_bytes().decode('utf-8').replace('\r\n', '\n')


def digest(text):
    return sha256(text.encode('utf-8')).hexdigest()


def unique(items):
    result = dict(items)
    require(len(items) == len(result), 'duplicate JSON key')
    return result


def documents(text, version, cfc):
    lines = text.split('\n')
    require(lines.pop() == '', 'missing final newline')
    root = 'data/original-client/proposals/' + version + '-duties/'
    i, docs = 0, {}
    while i < len(lines):
        name = lines[i+3].removeprefix('+++ b/')
        require(name.startswith(root) and re.fullmatch(
            rf'(duties/cfc-{cfc}|result-contracts/{cfc}|contracts/\d+/\d+)\.json',
            name[len(root):]) and name not in docs, 'unexpected target')
        require(lines[i:i+4] == [f'diff --git a/{name} b/{name}', 'new file mode 100644',
                                 '--- /dev/null', '+++ b/' + name], 'not a new JSON file')
        match = re.fullmatch(r'@@ -0,0 \+1,(\d+) @@', lines[i+4])
        require(match, 'unexpected hunk')
        i += 5
        count = int(match[1])
        payload = lines[i:i+count]
        require(len(payload) == count and all(s.startswith('+') for s in payload), 'invalid hunk')
        docs[name] = json.loads('\n'.join(s[1:] for s in payload), object_pairs_hook=unique)
        i += count
    return docs


def walk(obj, path=''):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk(v, path + '/' + k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, path + '/' + str(i))
    elif isinstance(obj, str) and ABS.search(obj):
        yield path


def derive(raw, version, cfc):
    expected = documents(raw, version, cfc)
    target = f'data/original-client/proposals/{version}-duties/duties/cfc-{cfc}.json'
    duty = expected[target]
    require(duty['duty']['cfc'] == cfc, 'wrong CFC')
    edits = []
    new = raw
    for name, doc in expected.items():
        hits = list(walk(doc))
        if not hits:
            continue
        require(name == target and hits == ['/layout/source'], 'unexpected absolute string')
        source = doc['layout']['source']
        normalized = source.replace('\\', '/')
        require(normalized.count('/scenes/lgb/') == 1, 'unexpected layout root')
        tail = 'scenes/lgb/' + normalized.split('/scenes/lgb/')[1]
        require(re.fullmatch(r'scenes/lgb/[\w./-]+\.json', tail)
                and all(s not in ('', '.', '..') for s in tail.split('/')), 'unsafe suffix')
        def replace(m):
            require(json.loads(m[2]) == source, 'unexpected layout value')
            return m[1] + json.dumps(tail, ensure_ascii=False) + m[3]
        new, n = SOURCE.subn(replace, new)
        require(n == 1, 'layout replacement count')
        doc['layout']['source'] = tail
        edits.extend(hits)
    if cfc == 656:
        ic = duty['instanceContent']
        link = ic['bossNameLink']
        require(version == 'shb' and ic['inferredColumns']['BNpcBaseBoss'] == 257 and
                link['bnpcNameId'] == 257 and link['tier'] == 'INFERRED' and link['tcName']
                and duty['bosses'] == [] and duty['counts']['bosses'] == 0 and
                len(duty['observedOnlyNames']) == 20 and
                all(x['bnpcNameId'] != 257 for x in duty['observedOnlyNames']), '656 evidence drift')
        contract = expected[target.replace('duties/cfc-656.json','result-contracts/656.json')]
        require(contract['registered'] is False and contract['quest'] == 69157 and
                contract['territory'] == 836 and contract['clearSequence'] == [2], '656 contract')
        for key in ('bnpcNameId', 'tcName'):
            old = json.dumps(link[key], ensure_ascii=False)
            line = f'+   "{key}": {old},'
            require(new.count(line) == 1, 'ambiguous link')
            new = new.replace(line, f'+   "{key}": null,')
            link[key] = None
            edits.append('/instanceContent/bossNameLink/' + key)
    actual = documents(new, version, cfc)
    require(json.dumps(actual) == json.dumps(expected), 'unapproved JSON changes')
    require(not list(walk(actual)), 'absolute path in output')
    return new, actual, edits


def collect():
    files, docs, rows, seen = {}, {}, [], set()
    for version, (folder, count) in SETS.items():
        sources = sorted((WORK / (version + '-base') / folder).glob('cfc-*.patch'))
        require(len(sources) == count, version + ' source count')
        for path in sources:
            cfc = int(re.fullmatch(r'cfc-(\d+)\.patch', path.name)[1])
            require(cfc not in seen and path.resolve() == path, 'duplicate CFC or redirection')
            seen.add(cfc)
            raw = read(path)
            new, targets, edits = derive(raw, version, cfc)
            require(not docs.keys() & targets.keys(), 'destination collision')
            docs.update(targets)
            name = version + '/' + path.name
            files[name] = new
            rows.append(dict(version=version, cfc=cfc, original=path.relative_to(WORK).as_posix(),
                             portable=name, originalSha256LF=digest(raw), portableSha256LF=digest(new),
                             targets=list(targets), changedFields=edits))
    require(len(rows) == 74 and len(docs) == 150 and 656 in seen, 'stack size')
    paths = sum('/layout/source' in r['changedFields'] for r in rows)
    require(paths == 72 and sum(len(r['changedFields']) for r in rows) == 74, 'edit count')
    report = dict(registered=False, live=False, patchCount=74, jsonCount=150, layoutPaths=paths,
                  open=[dict(cfc=656, field='instanceContent.bossNameLink', status='OPEN',
                             reason='Unobserved inferred name. Never bind or derive from raw field 13.')],
                  patches=rows)
    return files, docs, report


def check_apply(directory, paths, docs):
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_CEILING_DIRECTORIES=str(directory.parent), GIT_CONFIG_NOSYSTEM='1',
               GIT_CONFIG_GLOBAL=os.devnull, TMP=str(directory), TEMP=str(directory))
    for flags in (['--check'], []):
        subprocess.run(['git','-c','core.autocrlf=false','apply','--no-index',*flags,*paths],
                       cwd=directory, env=env, check=True)
    actual = {f.relative_to(directory).as_posix() for f in directory.rglob('*') if f.is_file()}
    require(actual == set(docs), 'unexpected applied file set')
    for name, expected in docs.items():
        value = json.loads(read(directory / name), object_pairs_hook=unique)
        require(json.dumps(value) == json.dumps(expected), 'applied JSON drift ' + name)


def run(generate):
    files, docs, report = collect()
    with TemporaryDirectory(dir=HERE, prefix='isolated-') as tmp:
        base = Path(tmp)
        tree = base / 'tree'
        tree.mkdir()
        staged = []
        for rel, value in files.items():
            path = base / rel if generate else HERE / rel
            if generate:
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(value.encode('utf-8'))
            require(path.resolve() == path and read(path) == value, rel)
            staged.append(path)
        check_apply(tree, staged, docs)
        files['manifest.json'] = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
        for name, text in files.items():
            path = HERE / name
            require(path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1), name)
            if generate:
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(text.encode('utf-8'))
            require(read(path) == text, name)
        require({p.relative_to(HERE).as_posix() for tag in SETS for p in (HERE/tag).glob('*.patch')}
                == set(files) - {'manifest.json'}, 'unexpected portable patch')
        for row in report['patches']:
            require(digest(read(WORK / row['original'])) == row['originalSha256LF'], 'original changed')
    print('PASS: 74 patches, 150 JSON, 72 paths, CFC 656 OPEN. No registration or live run.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--generate', action='store_true')
    run(parser.parse_args().generate)
