"""Extract inert kit data only. Verify each lane against the TC sheets, independent of shared hooks."""
from pathlib import Path
import json,re,os,hashlib,collections
root=Path(__file__).resolve().parents[4]
lanes=root/'work/e27/lanes'
work=root/'work/codex/takeover3/kit-audit'
out=root/'work/e27/suite/tmp/kit6b-codex'
if not out.resolve().is_relative_to(root/'work/e27/suite/tmp'):
    raise ValueError(out)
def jobs():
 for d in sorted(lanes.glob("kit-???")):
    p=list(d.glob('*.patch')) or list(d.rglob('*.patch'))
    if len(p)!=1: raise ValueError(p)
    entries={}
    for chunk in p[0].read_text('utf8').split('diff --git ')[1:]:
        lines=chunk.splitlines()
        i=next(i for i,s in enumerate(lines) if s.startswith('@@ '))
        name=lines[i-1].removeprefix('+++ b/')
        body=lines[i+1:]
        no_lf=body[-1]==r'\ No newline at end of file'
        if no_lf:body.pop()
        if (lines[i-2]!='--- /dev/null' or lines[i]!=f'@@ -0,0 +1,{len(body)} @@' or not all(x.startswith('+') for x in body)
                or name in entries or lines[0]!=f'a/{name} b/{name}' or '..' in Path(name).parts):
            raise ValueError(name)
        entries[name]='\n'.join(x[1:] for x in body)+('' if no_lf else '\n')
    yield d.name[4:],p[0],entries
import sys
sys.path.insert(0,str(root/'tools/job_audit'))
from local_excel import read_sheet
exd=Path(os.environ.get('E27_EXD') or root.parent/'FINAL FANTASY XIV TC/\u7d20\u6750\u63d0\u53d6/named_tables/exd')
schema=root/'tools/job_audit/schemas'

import argparse


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    d = {}
    for k, v in pairs:
        require(k not in d, 'duplicate JSON key: ' + k)
        d[k] = v
    return d


def data(job, name, text):
    require(name.startswith('data/jobs/e28-kits/' + job + '/') and
            re.fullmatch(r'[a-zA-Z0-9/_.-]+\.json', name), name)
    require(not re.search(r'\b[A-Z]:[/\\]', text, re.I), name)
    if name.endswith('SCH/abilities.json'):
        text = text.replace('"note": "', '"note": "sch.biolysis potency 1 is an engine workaround only, not TC damage. ', 1)
    if name.endswith('RPR/curated/rpr.json'):
        text = text.replace('"notes": "', '"notes": "The 24 draftPool entries are loader placeholders only. Never offer them. ', 1)
    return text


def portable(name, text):
    if not name.endswith('.py') or not re.search(r'\b[A-Z]:[/\\]', text):
        return None
    base = 'REPO' if name.endswith('NIN/build_kit.py') else 'ROOT'
    text = re.sub(r"""r?['"][A-Z]:[^'"]*?exd['"]""",
                  lambda m: base + '.resolve().parent / "FINAL FANTASY XIV TC/\u7d20\u6750\u63d0\u53d6/named_tables/exd"', text)
    require(not re.search(r'\b[A-Z]:[/\\]', text), name)
    compile(text, name, 'exec')
    return text


def patch(entries):
    lines = []
    for name, text in entries.items():
        body = text.splitlines()
        lines.extend([f'diff --git a/{name} b/{name}', 'new file mode 100644', '--- /dev/null', '+++ b/' + name,
                      f'@@ -0,0 +1,{len(body)} @@', *('+' + l for l in body)])
        if not text.endswith('\n'):
            lines.append(r'\ No newline at end of file')
    return ('\n'.join(lines) + '\n').encode()


def brackets(d, path):
    rows = d.get('brackets')
    if not rows or '/strategies/' in path or '/strategies.' in path:
        return []
    series = collections.defaultdict(list)
    for b in rows:
        series[b.get('job', '')].append(b)
    for k, group in series.items():
        prev = group[0]['fromLevel'] - 1
        for b in group:
            require(prev + 1 == b['fromLevel'] and prev < b['toLevel'] <= 100, f'{path} bracket {k} after {prev}')
            prev = b['toLevel']
    return [dict(path=path, count=len(rows), spans={k or 'default': [g[0]['fromLevel'], g[-1]['toLevel']] for k,g in series.items()})]


def negative_controls():
    for sample in ([(1, 2), (4, 10)], [(1, 5), (5, 10)], [(3, 2)], [(1, 101)]):
        try:
            brackets({'brackets': [dict(fromLevel=a, toLevel=b) for a,b in sample]}, 'negative')
        except ValueError:
            continue
        raise ValueError('invalid range accepted')


def potency(job, docs):
    targets = {'GNB': {16162:(94,380,460)}, 'WAR':{36925:(100,None,780)},
               'VPR': {a: (74,180,200) if a<34608 else (74,280,300) if a<34610 else (84,320,340)
                       for a in range(34606,34614)}}.get(job)
    if not targets:
        return {}
    src = json.loads((root/'data/jobs/generated'/job.lower()/'actions.json').read_text('utf8'))
    values = {a['id']:a['parsed']['levelBrackets'] for a in src['actions'] if a['id'] in targets}
    bindings = {b['actionId']:b for d in docs.values() for b in d.get('levelBindings', [])}
    for aid, (level, before, after) in targets.items():
        b = bindings[aid]
        require(b['keys'].get('potency') == 'potency', f'{aid}: potency binding')
        ability = [x for d in docs.values() for x in d.get('abilities', []) if isinstance(x, dict) and x.get('id') == b['abilityId']]
        require(ability and all(aid in x['sourceActionIds'] for x in ability), f'{aid}: missing source')
        for n in range(level - int(before is not None), 101):
            got = [r['values']['potency']['value'] for r in values[aid] if r['fromLevel'] <= n <= r['toLevel']]
            require(got == [after if n >= level else before], f'{aid}: bad value at {n}')
    return {str(aid): list(values) for aid, values in targets.items()}


def audit(job, files):
    docs = {f:json.loads(s, object_pairs_hook=unique) for f,s in files.items()}
    rotations = [v for f,d in docs.items() for v in brackets(d,f)]
    require(rotations, job + ': rotations missing')
    abilities = [x for d in docs.values() for k in ('abilities','replaceAbilities') for x in d.get(k,[])
                 if isinstance(x,dict) and x.get('sourceActionIds')]
    inv = [(x.get('actionId',x.get('id',x.get('action'))),x) for d in docs.values()
           for x in d.get('actions',[]) if isinstance(x,dict)]
    ids = {i for x in abilities for i in x['sourceActionIds']} | {i for i,x in inv}
    require(ids, job + ': no source actions')
    a = read_sheet(exd, 'Action', schema, row_ids=ids).rows
    require(ids <= a.keys(), job + ': missing action')
    for x in abilities:
        require(x['name'] in [a[i]['Name'] for i in x['sourceActionIds']], job + ': ' + x['id'])
    for i,x in inv:
        require((x['name'], x.get('level',x.get('unlockLevel'))) == (a[i]['Name'], a[i]['ClassJobLevel']), f'{job}: {i}')
    if job == 'SCH':
        for i,x in inv:
            require((round(x['castSeconds']*10),round(x['recastSeconds']*10)) == (a[i]['Cast100ms'],a[i]['Recast100ms']), str(i))
        traits = docs['data/jobs/e28-kits/SCH/kit-table.json']['traits']
        t = read_sheet(exd, 'Trait', schema, row_ids={r['traitId'] for r in traits}).rows
        require(len(traits)==17 and len(inv)==48 and all((x['name'],x['level']) == (t[x['traitId']]['Name'], t[x['traitId']]['Level']) for x in traits), 'SCH trait')
    if job == 'WAR':
        status = read_sheet(exd, 'Status', None, row_ids={3901}, source_columns={0}).rows[3901]['Column0']
        require(status == '\u539f\u521d\u7684\u6012\u9707\u9810\u5099' and status in files['data/jobs/e28-kits/WAR/curated/war.kit.json'], 'WAR status')
    if job == 'NIN':
        manifest = docs['data/jobs/e28-kits/NIN/build-manifest.json']['files']
        require(len(manifest)==9 and all(hashlib.sha256(files[k].encode()).hexdigest()==v for k,v in manifest.items()), 'NIN source hash')
    if job == 'PLD':
        require(rotations[0]['count']==22, 'PLD brackets')
    if job == 'RPR':
        r = docs['data/jobs/e28-kits/RPR/curated/rpr.json']
        require(len(r['draftPool']['entries'])==24 and 'Never offer' in r['notes'], 'RPR placeholders')
    return dict(abilities=len(abilities),inventory=len(inv),sheetIds=len(ids),rotations=rotations,potency=potency(job,docs))


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--tree', type=Path, help='verify a tree against the generated data, do not emit files')
    args=ap.parse_args()
    negative_controls()
    report={}
    output={}
    for job,source,entries in jobs():
        files = {f:data(job,f,s) for f,s in entries.items() if f.endswith('.json')}
        scripts = {f:v for f,s in entries.items() if (v:=portable(f,s)) is not None}
        if args.tree:
            for f,t in files.items():
                actual=(args.tree/f).read_bytes()
                require(actual==t.encode(), 'byte mismatch: '+f)
        facts=audit(job,files)
        report[job]=dict(source=source.relative_to(root).as_posix(),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                         data=list(files),separateTools=list(scripts),excluded=[f for f in entries if f not in files and f not in scripts],**facts)
        output[f'kit-{job}.patch']=patch(files)
        if scripts:
            output[f'tools/kit-{job}.patch']=patch(scripts)
    require(len(report)==21, 'expected 21 lanes')
    if args.tree:
        paths = [p for lane in report.values() for p in lane['data']]
        require(len(paths) == len(set(paths)) == 129, 'duplicate or missing kit file')
        actual = {p.relative_to(args.tree).as_posix()
                  for p in (args.tree/'data/jobs/e28-kits').rglob('*.json')}
        require(actual == set(paths), 'unexpected kit files: ' + str(sorted(actual ^ set(paths))[:5]))
        expected = json.loads((work/'inventory.json').read_text('utf8'), object_pairs_hook=unique)
        require(report == expected, 'inventory drift')
    else:
        for f,b in output.items():
            p=out/'patches'/f
            p.parent.mkdir(exist_ok=True,parents=True)
            p.write_bytes(b)
        (work/'inventory.json').write_bytes((json.dumps(report,indent=2,ensure_ascii=False)+'\n').encode())
    print(len(report), 'kits', sum(len(d['data']) for d in report.values()), 'files',
          sum(d['abilities'] for d in report.values()), 'ability references', sum(d['inventory'] for d in report.values()), 'inventory rows')


if __name__=='__main__':
    main()
