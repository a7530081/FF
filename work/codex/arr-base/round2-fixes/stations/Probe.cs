using Reimagined.Runs;
using System.Text.Json;
int checks=0;
void Verify(bool ok,string label) {if(!ok)throw new Exception(label);checks++;}
try {QuestCatalog.Load("original.json");throw new Exception("expected failure");}
catch(InvalidOperationException ex){Verify(ex.Message.Contains("Null",StringComparison.OrdinalIgnoreCase),"original missing number");}
var book=QuestCatalog.Load("data/original-client/quests/proposals/station-66039.json");
var quest=book.Find(66039)!;
var s=quest.Step(1)!;
Verify(s.Kills.Count==3 && s.Kills.All(k=>k.Placement!=null && k.IsEventEnemy && k.BNpcNameId==901 && k.Qty==1),"unique");
Verify(s.Qty==2 && s.TodoCounter=="UI8AH","unresolved quantity");
var rules=new QuestRules(book);
int[] ids=[3952090,3952281,3952286];
foreach(int a in ids)foreach(int b in ids.Where(x=>x!=a)){
    int c=ids.Single(x=>x!=a && x!=b);
    var log=new ClientQuestLog();
    var p=new QuestProgress {Seq=1};
    log.Active.Add(quest.Id,p);
    Verify(!rules.EventEnemyKilled(log,quest,0,901).Ok,"wrong level");
    Verify(!rules.EventEnemyKilled(log,quest,a,1).Ok,"wrong name");
    Verify(rules.EventEnemyKilled(log,quest,a,901).Ok && p.Seq==1,"first");
    Verify(!rules.EventEnemyKilled(log,quest,a,901).Ok,"repeat");
    Verify(rules.EventEnemyKilled(log,quest,b,901).Ok && p.Seq==1 && p.Counters["UI8AH"]==2,"second");
    Verify(rules.EventEnemyKilled(log,quest,c,901).Ok && p.Seq==255,"third");
}
var talk=QuestCatalog.Load("data/original-client/quests/proposals/station-65856.json").Find(65856)!;
Verify(talk.Step(3)!.TargetNpcs.SequenceEqual([1002947]),"third target");
Verify(talk.Step(4)!.TargetNpcs.SequenceEqual([1002955]),"fourth target");
Console.WriteLine(JsonSerializer.Serialize(new{checks,orders=6,originalRejected=true,sceneDispatch=false}));
