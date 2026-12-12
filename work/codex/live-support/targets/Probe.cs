using Reimagined.Runs;
using System.Text.Json;
int checks=0;
void Check(bool ok,string key){if(!ok)throw new InvalidDataException(key);checks++;}
var before=QuestCatalog.Load("original.json");
var all=QuestCatalog.Load("selected.json");
var trials=QuestCatalog.Load("trials.json");
var listed=QuestCatalog.Load("playable.json");
var patch=JsonDocument.Parse(File.ReadAllBytes("data/original-client/proposals/stations/targets.json")).RootElement;
Check(!patch.GetProperty("enabled").GetBoolean(),"off");
int refs=0,trialRefs=0;
foreach(var v in patch.GetProperty("placements").EnumerateArray()){
    int id=v.GetProperty("id").GetInt32(),o=v.GetProperty("object").GetInt32(),lv=v.GetProperty("level").GetInt32();
    foreach(var s in v.GetProperty("steps").EnumerateArray()){
        int seq=s.GetInt32();
        Check(!before.Find(id)!.Step(seq)!.TargetEobjPlacements.Contains((o,lv)),"before");
        Check(all.Find(id)!.Step(seq)!.TargetEobjPlacements.Contains((o,lv)),"after");
        refs++;
        if(trials.Find(id) is { } q){Check(q.Step(seq)!.TargetEobjPlacements.Contains((o,lv)),"trial");trialRefs++;}
    }
}
int after=0;
foreach(var cat in new[]{before,all,listed}){
    var rules=new QuestRules(cat);
    var log=new ClientQuestLog();
    var q=cat.Find(66079)!;
    Check(cat==before?q.QuestBattleIds.Count==0:q.QuestBattleIds.SequenceEqual([35]),"list");
    var progress=rules.Accept(log,q,1).Progress;
    Check(!rules.BattleResult(log,q,35,true).Ok && progress.Seq==1,"early");
    Check(rules.Interact(log,q,2001582,4081044).Ok && progress.Seq==2,"first");
    Check(!rules.BattleResult(log,q,11,true).Ok && !rules.BattleResult(log,q,35,false).Ok && progress.Seq==2,"wrong or lost");
    Check(rules.BattleResult(log,q,35,true).Ok && !rules.BattleResult(log,q,35,true).Ok,"once");
    after=progress.Seq;
}
var trialRules=new QuestRules(trials);
var t=trials.Find(66003)!;
var events=new ClientQuestLog();
var step=trialRules.Accept(events,t,1).Progress;
Check(trialRules.Talk(events,t,t.Step(1)!.TargetNpcs.Single()).Ok && step.Seq==2,"talk");
Check(!trialRules.Interact(events,t,2001237,3929267).Ok && step.Seq==2,"wrong instance");
Check(trialRules.Interact(events,t,2001237,3929266).Ok,"first plant");
Console.WriteLine(JsonSerializer.Serialize(new {checks,refs,trials=trialRefs,after}));
