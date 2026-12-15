"""70127 read-only TC checks. Run with python -I -B -X utf8. No Lua execution."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / 'work/quest-data'), str(ROOT / 'tools/story')]
import common as C
from luab_decode import decode_ins, iter_protos, parse


def read(name):
    return json.loads((ROOT / name).read_bytes())


def sheet(name, ids=None):
    return C.S.read(C.EXD, name, C.SCHEMAS[name], rows=ids)


def registered(raw):
    """Resolve closure registrations, decoding constants and absolute jump targets."""
    funcs = {f.path: f for f in iter_protos(parse(raw))}
    wanted = {'OnScene00002', 'IsAcceptDirectorResult', 'IsAcceptEvent'}
    result = {}
    for parent in funcs.values():
        ops = list(map(decode_ins, parent.code))
        for a, b in zip(ops, ops[1:]):
            if a[0] != 'CLOSURE' or b[0] != 'SETTABLE' or b[1] != 0 or b[2] < 256 or b[3] != a[1]:
                continue
            name = parent.consts[b[2] - 256]
            if name not in wanted:
                continue
            assert name not in result
            fn = funcs[f'{parent.path}.{a[2]}']
            result[name] = [
                (op, x, fn.consts[y] if op == 'LOADK' else y + i + 1 if op == 'JMP' else y,
                 fn.consts[z-256] if z >= 256 else z)
                for i, (op, x, y, z) in enumerate(map(decode_ins, fn.code))]
    assert set(result) == wanted
    return result


def check_events():
    lua = read('data/story/scenes/70127.json')
    prior = read('work/codex/takeover2/70127-return/verified.json')['checks']
    raw_path = 'raw/luac/ffxiv/0b0000/d851d7a7_0_0000017c8180.luac'
    assert lua['questId'] == prior['quest'] == 70127 and lua['source']['raw'] == raw_path
    raw = (ROOT.parent / 'nj4h96' / raw_path).read_bytes()
    assert sha256(raw).hexdigest() == prior['rawSha256']
    ops = registered(raw)
    p = ops['OnScene00002']
    assert p[29:] == [('SELF',5,0,'YesNoQuestBattle'),('GETTABLE',7,0,'QUESTBATTLE0'),
                      ('LOADBOOL',8,1,0),('CALL',5,4,2),('EQ',0,5,False),('JMP',0,37,0),
                      ('SELF',6,0,'CancelEventScene'),('CALL',6,2,1),('RETURN',0,1,0)]
    d = ops['IsAcceptDirectorResult']
    assert [d[i][3] for i in (2,6,11,14)] == [
        'GetQuestSequence','SEQ_1','DIRECTOR_RESULT_ID_INSTANCE_CONTENT','QUESTBATTLE0']
    assert [d[i] for i in (7,12,15)] == [('EQ',0,6,8),('EQ',0,3,10),('EQ',0,8,10)]
    assert all(d[i] == ('JMP',0,19,0) for i in (8,13,16))
    assert d[17:21] == [('LOADBOOL',10,1,0),('RETURN',10,2,0),('LOADBOOL',8,0,0),('RETURN',8,2,0)]
    a = ops['IsAcceptEvent']
    assert [a[i][3] for i in (59,62,65,68,70,73)] == [
        'SEQ_2','BASE_ID_TERRITORY_TYPE','OBJ_KIND_PC','GetCurrentTerritoryType','TERRITORYTYPE1','GetQuestBitFlag8']
    assert [a[i] for i in (60,63,66,71)] == [('EQ',0,6,7),('EQ',0,3,7),('EQ',0,2,7),('EQ',0,7,8)]
    assert [a[i] for i in (61,64,67,72)] == [('JMP',0,j,0) for j in (86,238,83,238)]
    assert a[75:82] == [('LOADK',11,1,0),('CALL',8,4,2),('EQ',1,8,False),('JMP',0,80,0),
                        ('LOADBOOL',8,0,1),('LOADBOOL',8,1,0),('RETURN',8,2,0)]
    assert a[83:85] == [('LOADBOOL',7,1,0),('RETURN',7,2,0)] and a[238] == ('LOADBOOL',7,0,0)
    q = sheet('Quest', {70127})[70127]
    assert q['PreviousQuest[0]'] == 65954
    params = {q[f'QuestParams[{i}].ScriptInstruction']: q[f'QuestParams[{i}].ScriptArg'] for i in range(50)}
    for key, value in dict(ACTOR0=1006454, QUESTBATTLE0=5063, TERRITORYTYPE0=1068, TERRITORYTYPE1=155).items():
        assert params[key] == lua['defines'][key]['value'] == value, key
    for slot, seq, target in [(0,1,1006454),(6,2,5020000)]:
        assert q[f'QuestListenerParams[{slot}].Listener'] == target
        assert q[f'QuestListenerParams[{slot}].ActorSpawnSeq'] == seq


def check_instance():
    ic = sheet('InstanceContent', {5063})[5063]
    cfc = sheet('ContentFinderCondition', {885})[885]
    area = sheet('TerritoryType', {1068})[1068]
    assert ic['ContentFinderCondition'] == area['ContentFinderCondition'] == 885
    assert area['Bg'] == 'ffxiv/roc_r1/fld/r1fd/level/r1fd'
    assert (ic['TimeLimitmin'], ic['ContentDirectorManagedSG']) == (60, 105)
    assert [cfc[k] for k in ('Content','TerritoryType','ContentMemberType','ClassJobLevelRequired',
                             'ClassJobLevelSync','ItemLevelSync')] == [5063,1068,1,50,50,110]
    assert (ic['InstanceContentTextDataObjectiveStart'], ic['InstanceContentTextDataObjectiveEnd']) == (34800,34842)
    texts = C.S.read(C.EXD, 'InstanceContentTextData', rows=set(range(34800,34843)))
    local = read('data/original-client/duties/e27-2x-b/885.json')
    assert local['entryRequirements']['quest']['id'] == 70127 and local['cfc'] == 885
    assert local['duty']['instanceContentRow'] == 5063 and local['duty']['territoryType'] == 1068
    for i in (34800,34801,34802,34803,34804,34805,34806,34810,34835):
        assert dict(id=i, text=texts[i]['Column0']) in local['instanceContent']['nativeTexts'], i
    names = C.S.read(C.EXD, 'BNpcName', ROOT / 'state/test-work/story-schemas/BNpcName.yml')
    assert [k for k,v in names.items() if v['Singular'] == '維剎普巨龍'] == [3330]
    assert texts[34810]['Column0'] == '在露琪亞等人的體力耗盡之前打倒維剎普巨龍'
    levels = sheet('Level')
    assert (levels[4262396]['Object'],levels[4262396]['Territory']) == (1006454,155)
    assert not any(v['Territory'] == 1068 for v in levels.values()), 'Review newly available 1068 Level rows'
    assert not local['bosses'] and local['completion']['finalDeathBinding'] is None, 'Review new actor evidence'


def check_observations():
    """Compare third-party field samples with TC identities. Never turn a sample into a spawn."""
    from collections import defaultdict
    import gzip
    import re
    sys.path.insert(0, str(ROOT / 'work/codex/sb-base/tools'))
    from routes import scan
    bases = dict(scan('BNpcBase', [3, 5]))
    names = dict(scan('BNpcName', [0]))
    zone = re.compile(rb'"zone_id"\s*:\s*1068\b')
    samples = defaultdict(list)
    source = ROOT / 'work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz'
    with gzip.open(source, 'rb') as stream:
        for line in stream:
            if b'1068' not in line or not zone.search(line):
                continue
            row = json.loads(line)
            nid = int(row['nid'] or 0)
            if nid not in (3330, 11423):
                continue
            assert int(row['zone_id']) == 1068 and row['objecttype'] == 'BattleNpc'
            samples[nid, int(row['base_id'])].append(row)
    expected = {(3330, 9020): (0, 480, .5, 67), (3330, 14943): (2, 3311, 30, 16),
                (11423, 14944): (0, 0, .5, 76)}
    assert samples.keys() == expected.keys()
    for key, (rank, model, radius, count) in expected.items():
        nid, base = key
        assert bases[base] == [rank, model]
        assert len(samples[key]) == count and {(r['moid'], r['hit_radius']) for r in samples[key]} == {(model, radius)}
        print(names[nid][0], base, 'model', model, 'radius', radius, 'samples', count)
    large = samples[3330, 14943]
    assert max(abs(r['x']) for r in large) < .031
    assert min(r['z'] for r in large) < -139 and max(r['z'] for r in large) == 340
    print('Candidate 14943 on the bridge axis. No inferred spawn, speed, timeline or death trigger.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O to enable checks')
    check_events()
    check_instance()
    if '--observations' in sys.argv:
        check_observations()
    print('PASS 70127 seq1 scene 2, IC5063 / CFC885 / 1068, objective 34810, BNpcName 3330.')
    print('PASS seq2 listener 5020000: player area 155 and bit 1 false. Non-player acceptance alone gives no proof of arrival.')
    print('OPEN 1068 Level rows = 0. Actor bindings, combat rules, scene dispatch and live results unverified.')
