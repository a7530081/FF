"""69415 conversation-only opt-in projection. No automatic 5/6 cutscene."""
import argparse
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]/'data/original-client/quests'


def read(path):
    return json.loads((ROOT/path).read_bytes())


def build():
    q=read('e27-msq2x-21-23/69415.json')
    doc=read('scenes/69415.json')
    src=read('../../story/scenes/69415.json')
    sheet=read('../../story/msq/quests/69415.json')
    assert q['questId']==doc['questId']==src['questId']==sheet['id']==69415
    assert src['defines']['QST_ACCEPT_CHECK']['value']==66881
    scenes={s['scene']:s['steps'] for s in src['scenes']}
    assert any(x['method']=='CancelEventScene' and 'IsQuestAccepted(QST_ACCEPT_CHECK)' in x['condition'] for x in scenes[0])
    assert [k for k,v in scenes.items() if any(x.get('speakerKey')=='FUFULUPA' for x in v)]==[4]
    assert q['requirements']['previous']==[69414] and q['level']==50
    assert [s['seq'] for s in q['steps']]==[0,1,2,255]
    for s,(npc,row,chain) in zip(q['steps'],[(1007724,4498513,[0,1]),(1008595,4620020,[2]),
                                            (1002058,3629823,[4]),(1008597,4620221,[7])]):
        assert [(n['enpcBaseId'],n['levelRow']) for n in s['targetEnpc']]==[(npc,row)]
        it,=[i for i in s['interactions'] if i['completesStep']]
        assert it['actorId']==npc and [v['scene'] for v in it['playPlan']]==chain
        assert any(i['actor']['id']==npc and [x['scene'] for x in i['scenes']]==chain for i in doc['interactions'])
    for r in [sheet['rewards'],q['rewards']]:
        assert r['gil']==1220 and [(x['itemId'],x['count']) for x in r['optionalItems']]==[(6237,1),(6238,1),(6239,1),(5825,2)]
    q.update(sceneMapFile='trial/scenes/69415.json',trial=dict(conflict=66881,
             unverified=['Seq 2 listener and report scenes 5/6 timing. No automatic cutscene 460.']))
    return {'69415.json':q,'scenes/69415.json':doc}


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--write',action='store_true')
    ap.add_argument('--check',action='store_true')
    args=ap.parse_args()
    for name,doc in build().items():
        path=ROOT/'trial'/name
        buf=(json.dumps(doc,ensure_ascii=False,indent=1)+'\n').encode()
        if args.write:
            path.write_bytes(buf)
        if args.check and path.read_bytes()!=buf:
            raise ValueError(name)
    print('PASS 69415 four conversations, legacy 66881 and four rewards. Live OPEN.')
