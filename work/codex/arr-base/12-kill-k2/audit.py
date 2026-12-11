"""Compare local listener windows and Lua acceptance branches with the staged quest catalog."""
import argparse
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def inspect(checkout, evidence):
    source = checkout / 'data/original-client/quests'
    definitions = {q['questId']: q for q in read(source / 'definitions-e25d.json')['quests']}
    playable = {q['questId'] for q in read(source / 'playable.json')['quests']}
    native = read(evidence / 'lookups/08-kill-talk.json')['quests']
    native_branches = read(Path(__file__).with_name("native-branches.json"))["rows"]
    gates = {(g["quest"], g["seq"], g["actor"]): g for g in native_branches}
    matched = set()
    result = []
    for quest in native:
        qid = quest['id']
        definition = definitions[qid]
        if qid in playable or not any('K2' in g for g in definition['gates']):
            raise ValueError(f'check K2 admission for quest {qid}')
        for seq in quest['same_derived_sequences']:
            step, = [s for s in definition['steps'] if s['seq'] == seq]
            members = {(k['bnpcBaseId'], k['eventEnemy']['levelRow']) for k in step['kills'] if k.get('eventEnemy')}
            group, = [g for g in quest['kill_listeners'] if g['derived_seq'] == seq]
            raw_members = {(m['bnpcBaseId'], m['layoutLevelRow']) for m in group['members']}
            talks = [t for g in quest['talk_listeners'] if g['derived_seq'] == seq for t in g['targets']]
            actors = {t['enpcBaseId'] for t in talks}
            if members != raw_members or actors != {t['enpcBaseId'] for t in step['targetEnpc']}:
                raise ValueError(f'listener and catalog mismatch {qid}/{seq}')
            for talk in talks:
                actor = talk['enpcBaseId']
                branches = [b for b in talk['lua_accept_cases'] if b['seq'] == seq and b['actorValue'] == actor]
                thresholds = [b for b in branches if b['thresholdAtLeast'] is not None]
                key = (qid, seq, actor)
                if thresholds:
                    gate = gates[key]
                    if [(b['counterVar'], b['thresholdAtLeast'], b['returns']) for b in thresholds] != [
                        (gate['counter'], gate['minimum'], gate['atOrAboveReturns'])]:
                        raise ValueError(f'counter branch differs from native bytecode: {key}')
                    matched.add(key)
                result.append(dict(quest=qid, seq=seq, actor=actor, placements=sorted(members),
                                   matchingBranches=len(branches), counterBranches=len(thresholds),
                                   **({"nativeBranch": gates[key]} if thresholds else {}),
                                   thresholds=[dict(counter=b['counterVar'], minimum=b['thresholdAtLeast'],
                                                    returns=b['returns']) for b in thresholds]))
    if matched != set(gates) or len(matched) != 6:
        raise ValueError('native branch coverage changed')
    return dict(nativeOpcodeBranches=len(matched), quests=len(native), steps=len({(x['quest'], x['seq']) for x in result}),
                targets=len(result), targetsWithCounter=sum(bool(x['counterBranches']) for x in result),
                targetsWithMatchingBranch=sum(bool(x['matchingBranches']) for x in result), rows=result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.checkout, Path(__file__).resolve().parents[2]), ensure_ascii=False, indent=2))
