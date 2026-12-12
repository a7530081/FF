using System.Text.Json;
using Reimagined.Runs;

var catalog = QuestCatalog.Load(args[0]);
var engine = new QuestRules(catalog);
using var evidence = JsonDocument.Parse(File.ReadAllBytes(args[1]));
int blocked = 0, attempted = 0, loadFailures = 0;
foreach (var g in evidence.RootElement.GetProperty("targets").EnumerateArray().GroupBy(r=>(Id:r.GetProperty("quest").GetInt32(),Seq:r.GetProperty("seq").GetInt32())))
{
    var q = catalog.Find(g.Key.Id)!;
    var log = new ClientQuestLog();
    var progress = new QuestProgress { Seq=g.Key.Seq, Slot=0 };
    log.Active[q.Id]=progress;
    var step=q.Step(g.Key.Seq)!;
    void Check(bool ok) { if (!ok) throw new InvalidDataException($"Failed {q.Id}/{g.Key.Seq}"); }
    Check(step.Type=="unresolved" && step.Kills.Count==0 && !QuestRules.IsK1Step(step));
    Check(engine.EventEnemyGroup(log,q).Count==0);
    foreach (var r in g)
    {
        var names = r.GetProperty("candidateNames").EnumerateArray().Select(n=>n.GetInt32()).Append(0).Append(-1).Distinct();
        var levels = r.GetProperty("nativeListenerSlots").EnumerateObject().Select(v=>v.Value.GetInt32()).Append(r.GetProperty("level").GetInt32()).Append(-1).Distinct();
        foreach (var name in names)
        {
            Check(engine.Kill(log,name).Count==0);
            foreach (var level in levels)
            {
                Check(!engine.EventEnemyKilled(log,q,level,name).Ok && progress.Seq==g.Key.Seq);
                attempted++;
            }
        }
    }
    foreach (var npc in step.TargetNpcs.Append(-1))
        Check(!engine.Talk(log,q,npc).Ok && !engine.HandOver(log,q,npc).Ok);
    Check(engine.CompleteBlock(log,q,-1)=="not-ready" && (progress.Credited?.Count??0)==0 && progress.Counters.Count==0 && progress.Seq==g.Key.Seq);
    blocked++;
}
foreach(var file in Directory.EnumerateFiles(args[2],"*.json"))
{
    try { QuestCatalog.Load(file); }
    catch (InvalidOperationException) { loadFailures++; continue; }
    throw new InvalidDataException("Expected original loader failure");
}
if(catalog.Quests.Count!=6 || loadFailures!=6 || blocked!=7) throw new InvalidDataException("Scope mismatch");
Console.WriteLine($"PASS {loadFailures} original definitions individually failed; 6 projected definitions loaded; {blocked} unresolved stages retained; {attempted} name/placement result rejections; no counters or sequence changed");