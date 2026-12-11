"""Codex cutscene checks: pure state, no sockets or game."""
import copy,itertools,os,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import event_flow as F
import scene_flow as sf
import event_packets as ep
root=Path(__file__).resolve().parents[2]
docs=sf.SceneDocs(str(root/'data/original-client/quests/scenes'))
it=copy.deepcopy(docs.interaction(66130,255))
assert it is not None
cut=next(s for s in it['scenes'] if s['isCutscene'])
it['playPlan']=[dict(scene=cut['scene'],playAfter=None,when='always')]
for value,want in [('0',0),('0xC01',0xC01)]:
    os.environ['OF_QUEST_CUTSCENE_FLAGS']=value
    f=F.EventFlow.__new__(F.EventFlow); f.open={}; f._ctx=itertools.count(1)
    s=F.Session('Quest',66130,0x41000001,quest=66130,base=1001821); f.open[s.handler]=s
    step=F.Step(); f._scene_begin(s,step,it,'report')
    payload=next(p for n,_,p in step.packets if n=='EventPlay')
    assert ep.decode_event_play(payload)['flags']==want
    assert f.using_cutscene_hold() and f.waiting_scene_return()
    assert not f.expire(s.return_since+149).packets
    kept=f.expire(s.return_since+151)      # E26: watchdog note only, event stays open
    assert not kept.packets and any('watchdog' in n for n in kept.notes) and f.open and f.using_cutscene_hold()
    assert not f.expire(s.return_since+152).notes
    ended=f.expire(s.return_since+F.CUTSCENE_HARD_LIMIT_S+1)
    assert [n for n,_,_ in ended.packets]==['EventFinish'] and not ended.rules
    assert not f.using_cutscene_hold() and not f.open and not f.expire(time.monotonic()+999).packets
os.environ.pop('OF_QUEST_CUTSCENE_FLAGS',None)
assert F.cutscene_flags()==0
os.environ['OF_QUEST_CUTSCENE_FLAGS']='1'
try:F.cutscene_flags();raise AssertionError('bad flag accepted')
except ValueError:pass
os.environ.pop('OF_QUEST_CUTSCENE_FLAGS',None)
print('CUTSCENE CHECKS 12/12: flags, hold, deadline, no duplicate finish, no timeout credit')
