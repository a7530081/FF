from pathlib import Path
import os,sys,subprocess,json,difflib,re,shutil,hashlib
O=Path(__file__).resolve().parent;R=O.parents[2];W=O/'wt';P=O/'patches';P.mkdir(exist_ok=True)
G=['git','-c','safe.directory='+W.as_posix(),'-C',str(W)]
def git(*a):return subprocess.check_output(G+list(a))
def change(rel,old,new):
 p=W/rel;s=p.read_text(encoding='utf-8');assert old in s,(rel,old[:80]);p.write_text(s.replace(old,new),encoding='utf-8')
def snap(label):
 files=git('ls-files','src','tests','tools','data/original-client/quests','work/original-client-run','docs/claude/offline-01.md').decode().splitlines()
 files+=['docs/claude/offline-01.md','tools/claude/check_capabilities.py','tools/claude/tests/test_capabilities.py','work/original-client-run/test_quest_battle_result.py','work/original-client-run/test_codex_cutscene.py']
 d={f:(W/f).read_text(encoding='utf-8') for f in set(files) if (W/f).is_file() and (W/f).suffix in ['.cs','.csproj','.py','.json','.md','.yml','.yaml']}
 (O/'out'/('snapshot-'+label+'.local.json')).write_text(json.dumps(d),encoding='utf-8')
 return d
def patch(a,b,name):
 d1=json.loads((O/'out'/('snapshot-'+a+'.local.json')).read_text(encoding='utf-8'));d2=snap(b);parts=[]
 for f in sorted(d1.keys()|d2.keys()):
  x=d1.get(f,'');y=d2.get(f,'')
  if x==y:continue
  parts.append('diff --git a/'+f+' b/'+f+'\n')
  if f not in d1:parts.append('new file mode 100644\n')
  for line in difflib.unified_diff(x.splitlines(True),y.splitlines(True),fromfile='a/'+f if f in d1 else '/dev/null',tofile='b/'+f,n=3):
   parts.append(line if line.endswith('\n') else line+'\n\\ No newline at end of file\n')
 (P/name).write_text(''.join(parts),encoding='utf-8',newline='\n');print(name,len(''.join(parts)),flush=True)
def generate(label):
 out=O/'out'/('gen-'+label);env=os.environ.copy();env['PYTHONIOENCODING']='utf-8'
 p=subprocess.run([str(R/'work/original-client-study/venv/Scripts/python.exe'),'-B',str(W/'work/e25d/tools/build_playable_e25d.py'),str(out)],cwd=W,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 (O/(label+'-generator.local.log')).write_bytes(p.stdout);assert not p.returncode,p.stdout[-1000:]
 before=json.loads((W/'data/original-client/quests/playable.json').read_text(encoding='utf-8'));after=json.loads((out/'playable.json').read_text(encoding='utf-8'));old={q['questId'] for q in before['quests']};added=[{'questId':q['questId'],'name':q['name'],'capabilities':q['capabilities']} for q in after['quests'] if q['questId'] not in old]
 for src,dst in [('playable.json','playable.json'),('data-ready.json','data-ready-e25d.json'),('playable-before-after.json','playable-before-after-e25d.json')]:shutil.copyfile(out/src,W/'data/original-client/quests'/dst)
 n=len(after['quests']);change('tests/Reimagined.Quests.Checks/Program.cs',f'Eq({len(old)}, quests.Quests.Count',f'Eq({n}, quests.Quests.Count');change('work/original-client-run/test_event_flow.py',f'len(plans.quests) == {len(old)}',f'len(plans.quests) == {n}')
 (O/(label+'-added-quests.json')).write_text(json.dumps({'before':len(old),'after':n,'added':added},ensure_ascii=False,indent=2),encoding='utf-8');print('generated',label,len(old),n,flush=True)
step=sys.argv[1]
if step=='01':
 snap('00');raw=subprocess.check_output(['git','-c','safe.directory='+R.as_posix(),'-C',str(R),'diff','--binary','16f0fd6','origin/claude/offline-01']);(P/'01-offline-01.patch').write_bytes(raw)
 subprocess.run(G+['apply','--check',str(P/'01-offline-01.patch')],check=True);subprocess.run(G+['apply',str(P/'01-offline-01.patch')],check=True);snap('01')
elif step=='02':
 change('work/original-client-run/event_flow.py',"SUPPORTED_CAPABILITIES = {'guild-join', 'scene-zone-move', 'hand-over'}", "SUPPORTED_CAPABILITIES = {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene'}")
 change('src/Reimagined.Runs/ClientQuests.cs','{ "guild-join", "scene-zone-move", "hand-over" };','{ "guild-join", "scene-zone-move", "hand-over", "cutscene" };')
 change('work/original-client-run/event_flow.py','RULES_WAIT_S = 5.0', '''# Codex task19: flags and duration are experimental, not client-verified.
SCENE_RETURN_WAIT_S = 150.0


def cutscene_flags():
    value = int(os.environ.get('OF_QUEST_CUTSCENE_FLAGS', '0'), 0)
    if value not in (0, 0xC01):
        raise ValueError('OF_QUEST_CUTSCENE_FLAGS must be 0 or 0xC01 (OPEN)')
    return value


RULES_WAIT_S = 5.0''')
 change('work/original-client-run/event_flow.py',"arg=s.arg, npc=s.ctx.get('base'))","arg=s.arg, npc=s.ctx.get('base'), cutscene_flags=cutscene_flags())")
 change('work/original-client-run/event_flow.py',"        s.waiting = 'return'\n        self._scene_apply(s, step, sst)","        s.waiting = 'return'\n        s.return_since = time.monotonic()\n        self._scene_apply(s, step, sst)")
 change('work/original-client-run/event_flow.py',"            s.waiting = 'return'\n\n    def _scene_rules_answer", "            s.waiting = 'return'\n            s.return_since = time.monotonic()\n\n    def _scene_rules_answer")
 change('work/original-client-run/event_flow.py','    def expire(self, now=None, limit=RULES_WAIT_S):', '''    def using_cutscene_hold(self):
        for s in self.open.values():
            run = s.ctx.get('run')
            if run is not None and not run.done and run.cur is not None:
                if run.by_scene[run.cur].get('isCutscene'):
                    return True
        return False

    def waiting_scene_return(self):
        return any(s.waiting == 'return' and s.ctx.get('run') is not None for s in self.open.values())

    def expire(self, now=None, limit=RULES_WAIT_S):''')
 change('work/original-client-run/event_flow.py',"        for s in list(self.open.values()):\n            if s.waiting == 'rules'", "        for s in list(self.open.values()):\n            if s.waiting == 'return' and s.ctx.get('run') is not None and now - getattr(s, 'return_since', now) > SCENE_RETURN_WAIT_S:\n                step.notes.append('scene-return-timeout handler %#x after %.1f s (OPEN timeout policy)' % (s.handler, SCENE_RETURN_WAIT_S))\n                self._finish(s, step, result=0)\n            elif s.waiting == 'rules'")
 change('work/original-client-run/bridge_front.py','    def _events_apply(self, step):\n        for name, op, payload', '''    def _events_apply(self, step):
        quest_hold = bool(getattr(self, 'evflow', None) is not None and getattr(self.evflow, 'using_cutscene_hold', lambda: False)())
        if quest_hold:
            self._scene_hold(True, 'quest cutscene')
        was_quest_hold = self.__dict__.get('quest_scene_hold', False)
        self.quest_scene_hold = quest_hold
        for name, op, payload''')
 change('work/original-client-run/bridge_front.py',"        for r in step.rules:\n            self.link.send(**r)","        if was_quest_hold and not quest_hold and not self.__dict__.get('duty_intro'):\n            self._scene_hold(False, 'quest cutscene finished/aborted')\n        for r in step.rules:\n            self.link.send(**r)")
 change('work/original-client-run/bridge_front.py',"        if step.rules and self.evflow is not None:\n", "        if getattr(self, 'evflow', None) is not None and getattr(self.evflow, 'waiting_scene_return', lambda: False)():\n            tm = threading.Timer(evf.SCENE_RETURN_WAIT_S + 0.5, self._events_expire); tm.daemon = True; tm.start()\n        if step.rules and self.evflow is not None:\n")
 test='''"""Codex cutscene checks: pure state, no sockets or game."""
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
    ended=f.expire(s.return_since+151)
    assert [n for n,_,_ in ended.packets]==['EventFinish'] and not ended.rules
    assert not f.using_cutscene_hold() and not f.open and not f.expire(time.monotonic()+999).packets
os.environ.pop('OF_QUEST_CUTSCENE_FLAGS',None)
assert F.cutscene_flags()==0
os.environ['OF_QUEST_CUTSCENE_FLAGS']='1'
try:F.cutscene_flags();raise AssertionError('bad flag accepted')
except ValueError:pass
os.environ.pop('OF_QUEST_CUTSCENE_FLAGS',None)
print('CUTSCENE CHECKS 12/12: flags, hold, deadline, no duplicate finish, no timeout credit')
'''
 (W/'work/original-client-run/test_codex_cutscene.py').write_text(test,encoding='utf-8')
 cs='''Check("codex_cutscene_quests_are_loaded_and_reachable_without_grants", () =>
{
    True(QuestCatalog.FrontServedCapabilities.Contains("cutscene"), "capability enabled");
    foreach (var id in new[] { 66130, 65575 })
    {
        True(quests.Find(id) is { } q && q.Capabilities.Contains("cutscene"), "real cutscene definition " + id);
        True(quests.Reachable(id), "opening quest is reachable " + id);
    }
});

'''
 change('tests/Reimagined.Quests.Checks/Program.cs','Console.WriteLine($"QUEST CHECKS',cs+'Console.WriteLine($"QUEST CHECKS')
 generate('02')
 subprocess.run([sys.executable,'-B',str(O/'correct-02-tests.py')],cwd=R,check=True)
 patch('01','02','02-cutscene.patch')
elif step=='03':
 src=R/'work/codex/event-enemy/event-enemy-wiring.patch'
 # Rebase the new tests around patch02's new tail check; six source files retain the same implementation.
 subprocess.run(G+['apply','--check','--exclude=tests/Reimagined.Quests.Checks/Program.cs',str(src)],check=True)
 subprocess.run(G+['apply','--exclude=tests/Reimagined.Quests.Checks/Program.cs',str(src)],check=True)
 tail=src.read_text(encoding='utf-8').split('diff --git a/tests/Reimagined.Quests.Checks/Program.cs')[1]
 additions='\n'.join(line[1:] for line in tail.splitlines() if line.startswith('+') and not line.startswith('+++'))+'\n'
 change('tests/Reimagined.Quests.Checks/Program.cs','Console.WriteLine($"QUEST CHECKS',additions+'Console.WriteLine($"QUEST CHECKS')
 change('tests/Reimagined.Quests.Checks/Program.cs','Array.IndexOf(QuestCatalog.CounterNames, k.Counter) >= 0','k.IsEventEnemy || Array.IndexOf(QuestCatalog.CounterNames, k.Counter) >= 0')
 # Tests must preserve whichever state an optional capability patch selects.
 change('tests/Reimagined.Quests.Checks/Program.cs','    var calls=0;var service=Fresh("codex-disabled");', '    var caps=(HashSet<string>)QuestCatalog.FrontServedCapabilities;var removed=caps.Remove(QuestHost.EventEnemyCapability);\n    try {\n    var calls=0;var service=Fresh("codex-disabled");')
 change('tests/Reimagined.Quests.Checks/Program.cs','    Eq(0,calls);True(!QuestHost.EventEnemiesEnabled);','    Eq(0,calls);True(!QuestHost.EventEnemiesEnabled);\n    } finally {if(removed)caps.Add(QuestHost.EventEnemyCapability);}')
 change('tests/Reimagined.Quests.Checks/Program.cs','    var ids = ready.Select(r => (int)r!["questId"]!).ToHashSet();','    var ids = ready.Select(r => (int)r!["questId"]!).Concat(quests.Quests.Values.Where(q => q.Capabilities.Contains(QuestHost.EventEnemyCapability)).Select(q => q.Id)).ToHashSet();')
 # Prior rule test checks an unserved K1 offer; this predicate is capability-dependent after optional04.
 change('tests/Reimagined.Quests.Checks/Program.cs','True(k1.All(q => quests.Find(q.Id) is null), "K1 quests are not in playable.json");','True(k1.All(q => quests.Find(q.Id) is null || q.Capabilities.All(QuestCatalog.FrontServedCapabilities.Contains)), "K1 quests are listed only when every capability is served");')
 subprocess.run([sys.executable,'-B',str(O/'correct-counter-test.py'),'stage03'],cwd=R,check=True)
 patch('02','03','03-event-enemy.patch')
elif step=='04':
 change('work/original-client-run/event_flow.py',"'hand-over', 'cutscene'}","'hand-over', 'cutscene', 'event-enemies'}")
 change('src/Reimagined.Runs/ClientQuests.cs','"hand-over", "cutscene" };','"hand-over", "cutscene", "event-enemies" };')
 generate('04');patch('03','04','04-event-enemy-capability.patch')
else:raise ValueError(step)
