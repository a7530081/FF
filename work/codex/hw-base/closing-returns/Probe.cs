#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using T=Reimagined.Runs.BattleTransition;
using R=Reimagined.Runs.RunService;
using S=Reimagined.Runs.ClosingReturn;
var rules=new QuestRules(QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json")));
var plans=JsonSerializer.Deserialize<S.Plan[]>(File.ReadAllText("returns.json"))!;
int held=0,total=0,paid=0,op=0;
Operation Op()=>new($"op{++op}","test","10");
Environment.SetEnvironmentVariable("CODEX_REQUIRE_REWARD_ROWS","1");
int checks=0,denied=0,advanced=0;
void Check(bool ok){if(!ok)throw new InvalidDataException("check "+checks);checks++;}
foreach(var p in plans){
    var k=new R.RouteKey("test","10",p.Quest,11);
    var b=T.Find(p.Quest)!;
    var log=new ClientQuestLog();
    log.Active.Add(p.Quest,new QuestProgress{Seq=b.Stage,Slot=0,AcceptJob=1});
    var w=new T.Event(k,b.Stage,b.Target,b.Scene,b.Family,b.Content,b.Cfc,b.Area,123,
        "confirm","win",true,true,true,false,true,true,b.Family=="DIRECTOR_RESULT_ID_INSTANCE_CONTENT"?b.Content:null,null);
    if(p.Quest is 67885 or 67894){var missing=w with {DirectorArgument=null};Check(T.Apply(rules,log,k,missing,_=>missing,true)==null && log.Active[p.Quest].Seq==b.Stage);denied++;}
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
    if(p.Quest==67894){
        Check(S.Find(p.Quest,p.Stage)==null);
        Check(rules.Catalog.Find(p.Quest)!.Step(2)!.TargetNpcs.SequenceEqual(new[]{1018044}));
        Reject(e,l);
    }else{
        Check(S.Apply(rules,log,k,e,_=>l,true)?.Seq==p.Next);advanced++;
        snapshot=JsonSerializer.Serialize(log);Reject(e,l);
    }
    int id=p.Quest;
    var file=Path.GetFullPath($"synthetic-{id}.json");
    var q=rules.Catalog.Find(id)!;
    R Open(){
        var r=new R(JobData.LoadManifest("data/jobs"),file);
        r.AttachItems(ItemCatalog.Load("data/original-client/items/items.json"),StarterData.Load(Environment.CurrentDirectory));
        r.AttachQuests(rules.Catalog);return r;
    }
    long baseline;
    int amount=id==67885?2500:615;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),id-1,60);
        baseline=r.GetInventorySnapshot(Op()).Gil;
        Check(r.QuestAccept(Op(),id,q.IssuerNpc).Entry?.Seq==1);
        if(id==67885)Check(r.QuestTalk(Op(),id,1017751).Entry?.Seq==2);
        Check(!r.QuestTalk(Op(),id,b.Target).Accepted);
        Check(!r.QuestComplete(Op(),id,q.ReceiverNpc,-1).Accepted);
        Check(r.TestWin(Op(),w)==b.Next);
        Check(r.TestWin(Op(),w)==-1);
    }
    using(var r=Open()){
        Check(!r.QuestComplete(Op(),id,q.ReceiverNpc,-1).Accepted);
        Check(r.TestBack(Op(),l with {RecordedWin=false})==-1);
        if(id==67894){
            Check(r.TestBack(Op(),l)==-1);
            Check(!r.QuestComplete(Op(),id,q.ReceiverNpc,-1).Accepted);
            Check(r.GetInventorySnapshot(Op()).Gil==baseline);
            held++;continue;
        }
        Check(r.TestBack(Op(),l)==p.Next);
        Check(r.TestBack(Op(),l)==-1);
        Check(!r.QuestComplete(Op(),id,q.IssuerNpc,-1).Accepted);
        var done=r.QuestComplete(Op(),id,q.ReceiverNpc,-1);
        Check(done.Cleared && done.Reward?.Gil==amount);
        Check(done.Reward!.Items.Select(x=>x.ItemId).SequenceEqual(id==67885?Array.Empty<int>():new[]{17627,17628}));
        total+=amount;paid++;
    }
    using(var r=Open()){
        Check(!r.QuestComplete(Op(),id,q.ReceiverNpc,-1).Accepted);
        var inv=r.GetInventorySnapshot(Op());
        Check(inv.Gil==baseline+amount);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,advanced,paid,total,held}));
