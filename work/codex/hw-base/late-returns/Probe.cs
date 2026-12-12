#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using T=Reimagined.Runs.BattleTransition;
using R=Reimagined.Runs.RunService;
using S=Reimagined.Runs.LateReturn;
var rules=new QuestRules(QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json")));
var plans=JsonSerializer.Deserialize<S.Plan[]>(File.ReadAllText("returns.json"))!;
int checks=0,denied=0,advanced=0;
void Check(bool ok){if(!ok)throw new InvalidDataException("check "+checks);checks++;}
foreach(var p in plans){
    var k=new R.RouteKey("test","10",p.Quest,11);
    var b=T.Find(p.Quest)!;
    var log=new ClientQuestLog();
    log.Active.Add(p.Quest,new QuestProgress{Seq=b.Stage,Slot=0,AcceptJob=1});
    var w=new T.Event(k,b.Stage,b.Target,b.Scene,b.Family,b.Content,b.Cfc,b.Area,123,
        "confirm","win",true,true,true,false,true,true,b.Family=="DIRECTOR_RESULT_ID_INSTANCE_CONTENT"?b.Content:null,null);
    if(p.Quest==67775){var missing=w with {DirectorArgument=null};Check(T.Apply(rules,log,k,missing,_=>missing,true)==null && log.Active[p.Quest].Seq==b.Stage);denied++;}
    Check(T.Apply(rules,log,k,w,_=>w,true)?.Seq==b.Next);
    Check(p.Stage==b.Next);
    var e=new S.Visit(k,p.Stage,5020000,p.Slot,p.Area,p.Marker,p.Zero?0:null,123,"win","arrive",true,true,true,true,false);
    var l=new S.Ledger(w,e,false,true,true);
    var snapshot=JsonSerializer.Serialize(log);
    void Reject(S.Visit? v,S.Ledger? a){
        Check(S.Apply(rules,log,k,v,_=>a,true)==null && JsonSerializer.Serialize(log)==snapshot);denied++;
    }
    Check(S.Apply(rules,log,k,e,_=>l)==null && JsonSerializer.Serialize(log)==snapshot);
    Reject(null,l);Reject(e,null);
    foreach(var v in new[]{e with {Key=k with {Attempt=3}},e with {Stage=255},e with {Slot=-1},
        e with {Listener=0},e with {Area=b.Area},e with {Marker=0},e with {SeqZero=1},
        e with {Instance=124},e with {ResultId="old"},e with {EventId="win"},e with {EventId="confirm"},
        e with {Active=null},e with {Accepted=false},e with {Arrived=false},e with {Finished=null},e with {Cancelled=true}})
        Reject(v,l with {Current=v});
    foreach(var a in new[]{l with {Consumed=true},l with {RecordedWin=false},l with {AfterVictory=null},
        l with {Current=e with {EventId="new"}},l with {Victory=w with {Won=false}},
        l with {Victory=w with {Key=k with {Actor="other"}}},l with {Victory=w with {Content=-1}}})Reject(e,a);
    Check(S.Apply(rules,log,k,e,_=>l,true)?.Seq==p.Next);advanced++;
    snapshot=JsonSerializer.Serialize(log);Reject(e,l);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,advanced}));
