"""Run both historic probes on separate temporary copies of the same combined stack."""
import argparse
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
HAND = WORK / 'expansion-handoff'
CASES = {'object-routes': 'LunarObject', 'two-objects': 'LunarPair'}
EXPECTED = {'object-routes': dict(checks=27052, denied=16473, paid=109, routes=5),
            'two-objects': dict(checks=5908, denied=4580, paid=28, menus=0, gates=0)}


def one(case, base):
    # Import the original duty driver in a fresh process for each trial.
    # Its catalog composer redirects module paths to its own temporary copy.
    helper = runpy.run_path(str(HERE / 'verify.py'))
    for name, data in helper['collect']().items():
        assert (HERE / name).read_text(encoding='utf8') == data, name
    sys.path.insert(0, str(HAND / 'duty-batch'))
    import verify as batch
    from verify import scope, driver, read
    scope.BASE = scope.full.BASE = base
    stack = [WORK / filename for filename in read(HERE / 'contracts.json')['patches']]
    stack.append(WORK / helper['OTHER'])
    old = HERE.parent / case
    plans = read(old / 'verified.json')['plans']
    tag = CASES[case]
    program = (HERE / (tag + 'Probe.cs.in')).read_text(encoding='utf8')
    source = (old / 'Probe.cs').read_text(encoding='utf8')
    if case == 'two-objects':
        source = helper['rename'](source).replace('lunarobject-', 'lunarpair-').replace(
            'lunarobject.json', 'lunarpair.json')
    assert source == program, 'probe drift'
    assert read(old / 'verified.json')['result'] == EXPECTED[case]

    def setup(tree):
        assert scope.extract(tree) == read(HAND / 'duty-service/scope.json')
        book = {q['questId']:q for q in read(tree / driver.BOOK / 'complete.json')['quests']}
        for plan in plans:
            q = book[plan['Id']]
            stages = [s['Stage'] for s in plan['Steps']]
            assert not q['enabled']
            assert [s['seq'] for s in q['steps']] == (sorted(set(stages)) if case == 'object-routes' else stages)
        (tree / (tag.lower() + '.json')).write_text(json.dumps(plans), encoding='utf8')
        fixture = (HERE.parent / '70284-service/BeforeChain.cs.in').read_text(encoding='utf8')
        if case == 'object-routes':
            fixture = fixture.replace('int prior,int level', 'int[] prior,int level').replace(
                'QRules().Catalog.Find(prior)==null', 'prior.Any(x=>QRules().Catalog.Find(x)==null)').replace(
                'log.Completed.Add(prior);', 'foreach(var id in prior)log.Completed.Add(id);').replace(
                'single immediate prerequisite', 'immediate prerequisites')
        (tree / 'src/Reimagined.Runs/BeforeChain.cs').write_text(fixture, encoding='utf8')

    # The original probes and expected counts stay unchanged. Wrap one whole
    # synthetic route, not an individual operation, on Windows ReplaceFile 1175.
    signature, = re.findall(r"^void Replay\(.*?\)\{",program,re.M)
    args = "path,pick,answer,order,missing" if case=="object-routes" else "path,answer,pick,order"
    totals = "(checks,denied,paid)" if case=="object-routes" else "(checks,denied,paid,menus,gates)"
    wrapper = signature + """
    for(int attempt=0;;attempt++){
        var prior=TOTALS;
        try{SingleRun(ARGS);return;}
        catch(IOException ex) when(attempt<2 && OperatingSystem.IsWindows() &&
            (ex.HResult & 65535)==1175 && ex.StackTrace?.Contains("WriteEnvelope")==true){
            TOTALS=prior;
            retries++;
            System.Threading.Thread.Sleep(150);
        }
    }
}
""".replace("TOTALS",totals).replace("ARGS",args)
    program=program.replace("int n=0","int retries=0;\nint n=0").replace(signature,wrapper+signature.replace("Replay","SingleRun"))
    program=program.replace("new{checks,denied,", "new{checks,retries,denied,")
    with TemporaryDirectory(dir=HERE) as temp:
        directory = Path(temp)
        (directory / 'Probe.cs').write_text(program, encoding='utf8')
        result = driver.replay(directory, base, stack, setup, batch.module(HAND / 'contact-settlement').extra())
        assert {k:v for k,v in result.items() if k!="retries"} == EXPECTED[case], result
    print(json.dumps(result))


def run(base):
    results = {}
    retries = {}
    for case in CASES:
        for attempt in range(3):
            proc = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(HERE / 'replay.py'),
                                   '--base', base, '--one', case], cwd=HERE, capture_output=True)
            if not proc.returncode:
                results[case] = json.loads(proc.stdout.splitlines()[-1])
                retries[case] = results[case].pop("retries")
                assert results[case] == EXPECTED[case]
                break
            err = proc.stderr.decode('utf8', 'replace').rstrip()
            if (attempt >= 2 or not re.match(r'^OSError: \[WinError 1175\]', err.splitlines()[-1] if err else '')
                    or 'During handling of the above exception' in err or 'direct cause' in err):
                raise RuntimeError(err)
            time.sleep(1 + attempt)
    report=dict(base=base,live=False,registered=False,synthetic=True,results=results,retries=retries)
    (HERE/"replay.json").write_text(json.dumps(report,indent=1)+"\n",encoding="utf8",newline="\n")
    print(json.dumps(report))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', default='63e94e3509060dc06a560b624079c3ef10094ade')
    parser.add_argument('--one', choices=CASES)
    args = parser.parse_args()
    if not re.fullmatch('[0-9a-f]{7,40}', args.base):
        parser.error('expected local commit hash')
    if args.one:
        one(args.one, args.base)
    else:
        run(args.base)
