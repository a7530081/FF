"""Check generator outputs and policy conflicts using in-memory input copies; use an isolated 10 clone."""
import argparse
import ast
import builtins
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
from unittest.mock import patch


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def select(rows, qid):
    row, = [r for r in rows if r['questId'] == qid]
    return row


def check_generated(root):
    before, after = root / '.catalog-before', root / '.catalog-after'
    names = {p.name for p in before.glob('*.json')}
    assert names == {p.name for p in after.glob('*.json')} and len(names) == 6
    for name in names:
        old, new = read(before / name), read(after / name)
        if name in ('definitions.json', 'playable-blocked.json'):
            label, reason = ('quests', 'gates') if name == 'definitions.json' else ('blocked', 'reasons')
            for qid in (65824, 65843):
                why = select(new[label], qid)[reason]
                assert why.pop(0).startswith(f'counter policy OPEN: quest {qid}, seq 1, ToDo 0:')
        assert old == new, name
    listed = read(after / 'playable.json')['quests']
    assert len(listed) == 187 and not {q['questId'] for q in listed}.intersection({65824, 65843})
    assert next(s for s in select(listed, 67636)['steps'] if s['seq'] == 1)['type'] == 'talk'
    assert next(s for s in select(listed, 66079)['steps'] if s['seq'] == 2)['questBattleId'] == 35
    field, = select(read(after / 'data-ready.json')['quests'], 65646)['eventEnemyGroups']
    assert not field['members'] and len(field['fieldObservations']) == 6


def producer_check(root, installed):
    # Isolate the unchanged upstream tool's declared OPEN rows and the new transformation;
    # its unrelated NPC/source-pack rebuilds are not needed for this test.
    path = root / 'work/e25d/tools/small_gaps_e25d.py'
    body = [node for node in ast.parse(path.read_bytes()).body if
            (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'OPEN_COUNTERS') or
            (isinstance(node, ast.FunctionDef) and node.name == 'record_open_counters')]
    ns = {}
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), 'exec'), ns)
    apply = ns['record_open_counters']
    result = {}
    for _ in range(2):
        apply(result, ns['OPEN_COUNTERS'])
        assert result['blockedCounters'] == installed
    external = dict(installed[0], reason='independent provenance', addedBy='fixture')
    result = {'blockedCounters': [external]}
    apply(result, ns['OPEN_COUNTERS'])
    assert result['blockedCounters'] == [external, installed[1]]


def exercise(root):
    work = Path(tempfile.mkdtemp(prefix='counter-policy-probes-', dir=root))
    builder = root / 'work/e25d/tools/build_playable_e25d.py'
    raw_path = root / 'work/quest-data/cache/records.json'
    prior_path = root / 'work/e25d/out/playable-before-e25d.json'
    kb_path = root / 'data/original-client/quests/kill-bindings.json'
    paths = (raw_path, prior_path, kb_path)
    original = {p: digest(p) for p in paths}
    raw, prior, kb = map(read, paths)
    producer_check(root, kb['blockedCounters'])
    definitions = read(root / '.catalog-after/definitions.json')['quests']
    real_open = builtins.open

    def run(case, overlays=None, kb_override=None, error=None):
        overlays = overlays or {}
        out = work / case
        def opened(path, *a, **kw):
            doc = overlays.get(Path(path)) if isinstance(path, (str, Path)) else None
            return io.StringIO(json.dumps(doc, ensure_ascii=False)) if doc is not None else real_open(path, *a, **kw)
        env = {}
        if kb_override is not None:
            injected = work / (case + '.json')
            injected.write_text(json.dumps(kb_override, ensure_ascii=False), encoding='utf-8')
            env['E25C_KILLS'] = str(injected)
        with patch.object(builtins, 'open', opened), patch.object(sys, 'argv', [str(builder), str(out)]), patch.dict(os.environ, env):
            try:
                runpy.run_path(str(builder), run_name='__main__')
            except ValueError as exc:
                if error is None or error not in str(exc):
                    raise
                assert not list(out.glob('*.json')), 'partial catalogs emitted'
            else:
                assert error is None, f'{case}: conflict went undetected'
        print('PASS', case)
        return out

    for qid in (65824, 65843):
        injected = dict(raw)
        record = injected[str(qid)] = copy.deepcopy(raw[str(qid)])
        step = next(s for s in record['steps'] if s.get('seq') == 1)
        todo = next(t for t in step['todos'] if t['todoIndex'] == 0)
        todo['luaCounter'] = {'var': 'UI8AL', 'max': 2, 'evidence': 'synthetic probe'}
        tag = f'quest {qid}, seq 1, ToDo 0: '
        run(f'lua-{qid}', {raw_path: injected}, error=tag + 'source Lua counter conflicts')
        injected_kb = dict(kb, counters=kb['counters'] + [
            dict(questId=qid, seq=1, todoIndex=0, var='UI8AL', max=2, evidence='synthetic probe')])
        injected_kb.pop('blockedCounters')  # a local overlay cannot disable the installed policy
        run(f'overlay-{qid}', kb_override=injected_kb, error=tag + 'binding overlay conflicts')
        injected_prior = dict(prior, quests=prior['quests'] + [select(definitions, qid)])
        run(f'R0-{qid}', {prior_path: injected_prior}, error=tag + 'R0 retention conflicts')
    injected = dict(raw)
    record = injected['65824'] = copy.deepcopy(raw['65824'])
    step = next(s for s in record['steps'] if s.get('seq') == 2)
    todo = next(t for t in step['todos'] if t['todoIndex'] == 1)
    todo['luaCounter'] = None
    neighbor = dict(kb, counters=kb['counters'] + [dict(questId=65824, seq=2, todoIndex=1, var='UI8FH', max=3, evidence='synthetic probe')])
    out = run('different-todo', {raw_path: injected}, kb_override=neighbor)
    q = select(read(out / 'definitions.json')['quests'], 65824)
    step = next(s for s in q['steps'] if s['seq'] == 2)
    assert step['todos'][0]['counter'] == 'UI8FH' and step['todos'][0]['counterMax'] == 3
    assert all(digest(path) == value for path, value in original.items()), 'source bytes changed'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    root = parser.parse_args().root.resolve()
    if not root.is_relative_to(Path(__file__).resolve().parent) or not (root / '.git').is_dir():
        parser.error('requires an independent Git clone inside layer 10')
    check_generated(root)
    exercise(root)
    print('Six output files compared, six conflicts rejected, adjacent tuple admitted; source fixtures unchanged.')
