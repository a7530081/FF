#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using T=Reimagined.Runs.BattleTransition;
using R=Reimagined.Runs.RunService;
using S=Reimagined.Runs.RedReturn;
var rules=new QuestRules(QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json")));
var plans=JsonSerializer.Deserialize<S.Plan[]>(File.ReadAllText("returns.json"))!;
var cases=JsonSerializer.Deserialize<Case[]>(File.ReadAllText("cases.json"))!;
int expired=0,high=0,total=0,paid=0,op=0;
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
    if(b.Family=="DIRECTOR_RESULT_ID_INSTANCE_CONTENT"){var missing=w with {DirectorArgument=null};Check(T.Apply(rules,log,k,missing,_=>missing,true)==null && log.Active[p.Quest].Seq==b.Stage);denied++;}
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
    int id=p.Quest;
    var aCase=cases.Single(x=>x.Id==id);
    for(int attempt=-1;attempt<Math.Max(1,aCase.Options.Length);attempt++){
        int pick=aCase.Options.Length==0?-1:Math.Max(attempt,0);
        var win=new Operation(w.Result,k.Owner,k.Actor);
        var back=new Operation(e.EventId,k.Owner,k.Actor);
        var claim=new R.RedClaim(l,aCase.Receiver,pick,"claim",true,false);
        var ticket=new Operation("claim",k.Owner,k.Actor);
        var file=Path.GetFullPath($"probe-{id}-{attempt}.json");
        R Open(){
            var r=new R(JobData.LoadManifest("data/jobs"),file);
            r.AttachItems(ItemCatalog.Load("data/original-client/items/items.json"),StarterData.Load(Environment.CurrentDirectory));
            r.AttachQuests(rules.Catalog);return r;
        }
        long baseline;
        var expected=aCase.Fixed.Concat(pick<0?Array.Empty<Award>():new[]{aCase.Options[pick]}).ToArray();
        using(var r=Open()){
            r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),aCase.Prior,aCase.Level);
            baseline=r.GetInventorySnapshot(Op()).Gil;
            Check(r.QuestAccept(Op(),id,aCase.Issuer).Entry?.Seq==1);
            Check(r.RedWin(win,w,_=>throw new Exception())==-1);
            int[] targets=id switch {68010=>[1020473,1020465,1020468],68086=>[1021712,1021714,1021716],_=>[]};
            int seq=1;
            foreach(var npc in targets)Check(r.QuestTalk(Op(),id,npc).Entry?.Seq==++seq);
            if(id==68034)Check(r.QuestInteract(Op(),id,2007842).Entry?.Seq==2);
            Check(!r.TestOrdinary(Op(),id,b.Target));
            Check(!r.RedClaimReward(Op(),claim,_=>claim,true).Accepted);
            Check(r.RedWin(Op(),w,_=>w,true)==-1);
            Check(r.RedWin(win,w,_=>w,true)==b.Next);
            Check(r.RedWin(win,w,_=>w,true)==b.Next);
        }
        using(var r=Open()){
            Check(!r.RedClaimReward(Op(),claim,_=>claim,true).Accepted);
            Check(r.RedBack(back,l,_=>throw new Exception())==-1);
            var fake=l with {Victory=w with {Instance=300},Current=e with {Instance=300,EventId="foreign"}};
            Check(r.RedBack(new Operation("foreign",k.Owner,k.Actor),fake,_=>fake,true)==-1);
            Check(r.RedBack(back,l,_=>l,true)==255);
            Check(r.RedBack(back,l,_=>l,true)==255);
            Check(!r.RedClaimReward(ticket,claim,_=>throw new Exception()).Accepted);
            var stale=claim with {ClaimId="stale",Return=fake with {Current=e with {Instance=300}}};
            Check(!r.RedClaimReward(new Operation("stale",k.Owner,k.Actor),stale,_=>stale,true).Accepted);
            var decline=claim with {ClaimId="decline",Cancelled=true};
            Check(!r.RedClaimReward(new Operation("decline",k.Owner,k.Actor),decline,_=>decline,true).Accepted);
            var wrong=claim with {ClaimId="wrong"};
            Check(!r.RedClaimReward(new Operation("wrong",k.Owner,k.Actor),wrong,_=>null,true).Accepted);
            Check(r.GetInventorySnapshot(Op()).Gil==baseline);
            if(attempt<0){
                for(int z=0;z<10;z++)r.GetInventorySnapshot(Op());
                Check(!r.RedClaimReward(ticket,claim,_=>claim,true).Accepted);
                Check(r.GetInventorySnapshot(Op()).Gil==baseline);
                expired++;continue;
            }
            var done=r.RedClaimReward(ticket,claim,_=>claim,true);
            Check(r.RedClaimReward(ticket,claim,_=>claim,true).Cleared);
            Check(done.Cleared && done.Reward?.Gil==aCase.Gil);
            Check(done.Reward!.Items.SequenceEqual(expected.Select(x=>new QuestRewardItemDef(x.Item,x.Qty))));
            foreach(var x in expected)Check(done.Reward.Changed.Any(s=>s.ItemId==x.Item && s.Hq==x.Hq));
            total+=aCase.Gil;paid++;high+=expected.Count(x=>x.Hq);
        }
        using(var r=Open()){
            var repeat=claim with {ClaimId="again"};
            Check(!r.RedClaimReward(new Operation("again",k.Owner,k.Actor),repeat,_=>repeat,true).Accepted);
            var inv=r.GetInventorySnapshot(Op());
            Check(inv.Gil==baseline+aCase.Gil);
            foreach(var x in expected)Check(inv.Slots.Where(s=>s.ItemId==x.Item && s.Hq==x.Hq).Sum(s=>s.Quantity)==x.Qty);
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,advanced,paid,high,total,expired}));
record Award(int Item,int Qty,bool Hq);
record Case(int Id,int Prior,int Level,int Issuer,int Receiver,int Gil,Award[] Fixed,Award[] Options);
