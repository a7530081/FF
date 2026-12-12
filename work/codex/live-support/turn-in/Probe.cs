using Reimagined.Runs;
using T=Reimagined.Runs.StationTurnIn;
using System.Text.Json;
var cat=QuestCatalog.Load("sample.json");
int checks=0,denied=0;
void Check(bool v,string name){if(!v)throw new InvalidDataException(name);checks++;}
void No(bool v){Check(!v,"false positive");denied++;}
No(T.Report65948(1002274,255,100,true,true));
No(T.Report65948(1002274,255,1,true,true,true));
No(T.Report65948(1002274,255,100,true,false,true));
No(T.Report65948(1002274,255,100,null,true,true));
No(T.Report65948(1002274,1,100,true,true,true));
Check(T.Report65948(1002274,255,100,true,true,true),"report");
var trade=new T.Trade(66004,2,1,1002631,21,[2000348],[3],1,true,true,true,true,false);
var set=new T.Trade(65951,3,21,1002456,21,[2000222,2000223,2000224],[1,1,1],1,true,true,true,true,false);
foreach(var t in new[]{trade,set,
    trade with {Quest=66079,Stage=255,Scene=5,Actor=1002626,Items=[2000522],Amounts=[1]},
    trade with {Quest=65915,Stage=255,Scene=5,Actor=1000748,Items=[2000191],Amounts=[1]},
    trade with {Quest=66003,Stage=255,Scene=5,Actor=1002631,Items=[2000347],Amounts=[3]}}){
    No(T.AllowsTrade(t.Quest,t.Stage,21,t));
    Check(T.AllowsTrade(t.Quest,t.Stage,21,t,true),"trade");
    foreach(var wrong in new[]{t with {Result=null},t with {Result=0},t with {Stage=0},t with {Scene=100},
          t with {Actor=1002274},t with {Items=t.Items[1..]},t with {Amounts=[2]},t with {Received=null},
          t with {Debited=false},t with {Cancelled=true},t with {InventoryEvent=false},t with {Dispatched=null},t with {Attempt=99}})
        No(T.AllowsTrade(t.Quest,t.Stage,21,wrong,true));
}
No(T.AllowsTrade(65913,255,21,trade with {Quest=65913,Stage=255,Scene=5,Actor=1000436},true));
No(T.AllowsTrade(65938,255,21,trade with {Quest=65938,Stage=255,Scene=6,Actor=1003244,Items=[2000342],Amounts=[1]},true));
var original=cat.Find(66004)!;
Check(T.Project66004(original)==original,"off");
int paths=0;
foreach(bool enabled in new[]{false,true})
foreach(var sequence in new[]{new[]{421,421,418},new[]{418,421,418},new[]{421,418,421},new[]{418,418,418}}){
    var q=T.Project66004(original,enabled);
    var rules=new QuestRules(new QuestCatalog([q],new Dictionary<int,HashSet<int>>()));
    var log=new ClientQuestLog();
    var p=rules.Accept(log,q,1).Progress;
    No(rules.HandOver(log,q,1002631).Ok);
    No(rules.Kill(log,999).Any());
    int count=enabled?3:2;
    for(int i=0;i<count;i++){
        var step=rules.Kill(log,sequence[i]).Single();
        Check(step.Advanced==(i+1==count),"threshold");
        if(!step.Advanced)Check(p.Seq==1 && p.Counters["UI8AL"]==i+1,"shared");
    }
    Check(p.Seq==2 && p.Counters.GetValueOrDefault("UI8AL")==0,"clear");
    No(rules.Kill(log,418).Any());
    Check(rules.CompleteBlock(log,q,1002626)=="not-ready","no early report");
    No(rules.HandOver(log,q,1002626).Ok);
    if(enabled)Check(T.AllowsTrade(q.Id,p.Seq,21,trade,true),"guard");
    Check(rules.HandOver(log,q,1002631).Ok && p.Seq==255,"delivery");
    No(rules.HandOver(log,q,1002631).Ok);
    Check(rules.CompleteBlock(log,q,1002626)==null,"report");
    paths++;
}
Check(original.Step(1)!.Kills.All(k=>k.Qty==2),"no mutation");
Console.WriteLine(JsonSerializer.Serialize(new {checks,denied,paths,baselineThreshold=2,proposedThreshold=3,carry=0}));
