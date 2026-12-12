#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using T=Reimagined.Runs.BattleTransition;
using R=Reimagined.Runs.RunService;
using S=Reimagined.Runs.GroupBattleReturn;
var rules=new QuestRules(QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json")));
var plans=JsonSerializer.Deserialize<S.Plan[]>(File.ReadAllText("returns.json"))!;
var cases=JsonSerializer.Deserialize<Case[]>(File.ReadAllText("cases.json"))!;
int orders=0,expired=0,high=0,total=0,paid=0,op=0;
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
    int stage=id==68051?1:2;
    (int npc,int level,int scene,string field,int bit)[] people=id==68051?
        [(1019386,6826253,9,"UI8BL",1),(1021634,6871035,18,"UI8CH",2),(1019388,6826255,21,"UI8AL",3),(1019396,6826427,23,"UI8BH",4)]:
        [(1023298,6958436,14,"UI8BL",1),(1023762,7021073,15,"UI8AL",2),(1023763,7021072,16,"UI8BH",3)];
    var q=rules.Catalog.Find(id)!;
    R.GroupVisit Visit(int which,int count,string token){
        var x=people[which];
        bool? menu=x.scene is 18 or 21?true:null;
        return new(k,stage,x.npc,x.level,id==68051?622:635,x.scene,x.field,x.bit,count+1,token,count,count+1,false,true,false,menu,menu,count+1==people.Length);
    }
    IEnumerable<int[]> Permute(int[] left){
        if(left.Length==0){yield return [];yield break;}
        foreach(int i in left)foreach(var tail in Permute(left.Where(x=>x!=i).ToArray()))yield return [i,..tail];
    }
    foreach(var order in Permute(Enumerable.Range(0,people.Length).ToArray())){
        var progress=new QuestProgress{Seq=stage,AcceptJob=1};
        var groupLog=new ClientQuestLog();groupLog.Active[id]=progress;
        Check(ReferenceEquals(q,R.GuardGroup(q)));
        Check(!rules.Talk(groupLog,R.GuardGroup(q,true),people[order[0]].npc).Ok);
        for(int j=0;j<order.Length;j++){
            var v=Visit(order[j],j,$"test{j}");
            string snap=JsonSerializer.Serialize(progress);
            Check(!R.GroupCredit(q,progress,v));
            foreach(var wrong in new[]{v with {Placement=6940179},v with {Area=0},v with {Scene=-1},v with {Field="UI8AH"},
                v with {PriorFlag=true},v with {Complete=null},v with {Cancelled=true},v with {Bit=0},v with {After=0},
                v with {StageDone=null},v with {MenuAccepted=false},v with {BranchMatched=false}})
                Check(!R.GroupCredit(q,progress,wrong,true)&&snap==JsonSerializer.Serialize(progress));
            Check(R.GroupCredit(q,progress,v,true));
            Check(progress.Seq==(j+1==order.Length?stage+1:stage));
            Check(!R.GroupCredit(q,progress,v,true));
        }
        Check(progress.Credited==null && progress.Counters.Count==0);orders++;
    }
    var aCase=cases.Single(x=>x.Id==id);
    for(int attempt=-1;attempt<Math.Max(1,aCase.Options.Length);attempt++){
        int pick=aCase.Options.Length==0?-1:Math.Max(attempt,0);
        var win=new Operation(w.Result,k.Owner,k.Actor);
        var back=new Operation(e.EventId,k.Owner,k.Actor);
        var claim=new R.GroupBattleClaim(l,aCase.Receiver,pick,"claim",true,false);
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
            Check(r.GroupBattleWin(win,w,_=>throw new Exception())==-1);
            if(id==68064)Check(r.QuestTalk(Op(),id,1019466).Entry?.Seq==2);
            var first=Op();var visit=Visit(0,0,first.Id);
            Check(r.RecordGroup(first,visit,_=>throw new Exception())==-1);
            var stale=Op();
            Check(r.RecordGroup(stale,visit with {EventId=stale.Id},_=>visit,true)==-1);
            Check(r.RecordGroup(first,visit,_=>visit,true)==stage);
            Check(r.RecordGroup(first,visit,_=>visit,true)==stage);
        }
        using(var r=Open()){
            var dup=Op();var seen=Visit(0,1,dup.Id);
            Check(r.RecordGroup(dup,seen,_=>seen,true)==-1);
            for(int j=1;j<people.Length;j++){
                var token=Op();var visit=Visit(j,j,token.Id);
                Check(r.RecordGroup(token,visit,_=>visit,true)==(j+1==people.Length?stage+1:stage));
            }
            Check(r.QuestTalk(Op(),id,id==68051?1019382:1019466).Entry?.Seq==b.Stage);
            Check(!r.TestOrdinary(Op(),id,b.Target));
            Check(!r.GroupBattleClaimReward(Op(),claim,_=>claim,true).Accepted);
            Check(r.GroupBattleWin(Op(),w,_=>w,true)==-1);
            Check(r.GroupBattleWin(win,w,_=>w,true)==b.Next);
            Check(r.GroupBattleWin(win,w,_=>w,true)==b.Next);
        }
        using(var r=Open()){
            Check(!r.GroupBattleClaimReward(Op(),claim,_=>claim,true).Accepted);
            Check(r.GroupBattleBack(back,l,_=>throw new Exception())==-1);
            var fake=l with {Victory=w with {Instance=300},Current=e with {Instance=300,EventId="foreign"}};
            Check(r.GroupBattleBack(new Operation("foreign",k.Owner,k.Actor),fake,_=>fake,true)==-1);
            Check(r.GroupBattleBack(back,l,_=>l,true)==255);
            Check(r.GroupBattleBack(back,l,_=>l,true)==255);
            Check(!r.GroupBattleClaimReward(ticket,claim,_=>throw new Exception()).Accepted);
            var stale=claim with {ClaimId="stale",Return=fake with {Current=e with {Instance=300}}};
            Check(!r.GroupBattleClaimReward(new Operation("stale",k.Owner,k.Actor),stale,_=>stale,true).Accepted);
            var decline=claim with {ClaimId="decline",Cancelled=true};
            Check(!r.GroupBattleClaimReward(new Operation("decline",k.Owner,k.Actor),decline,_=>decline,true).Accepted);
            var wrong=claim with {ClaimId="wrong"};
            Check(!r.GroupBattleClaimReward(new Operation("wrong",k.Owner,k.Actor),wrong,_=>null,true).Accepted);
            Check(r.GetInventorySnapshot(Op()).Gil==baseline);
            if(attempt<0){
                for(int z=0;z<10;z++)r.GetInventorySnapshot(Op());
                Check(!r.GroupBattleClaimReward(ticket,claim,_=>claim,true).Accepted);
                Check(r.GetInventorySnapshot(Op()).Gil==baseline);
                expired++;continue;
            }
            var done=r.GroupBattleClaimReward(ticket,claim,_=>claim,true);
            Check(r.GroupBattleClaimReward(ticket,claim,_=>claim,true).Cleared);
            Check(done.Cleared && done.Reward?.Gil==aCase.Gil);
            Check(done.Reward!.Items.SequenceEqual(expected.Select(x=>new QuestRewardItemDef(x.Item,x.Qty))));
            foreach(var x in expected)Check(done.Reward.Changed.Any(s=>s.ItemId==x.Item && s.Hq==x.Hq));
            total+=aCase.Gil;paid++;high+=expected.Count(x=>x.Hq);
        }
        using(var r=Open()){
            var repeat=claim with {ClaimId="again"};
            Check(!r.GroupBattleClaimReward(new Operation("again",k.Owner,k.Actor),repeat,_=>repeat,true).Accepted);
            var inv=r.GetInventorySnapshot(Op());
            Check(inv.Gil==baseline+aCase.Gil);
            foreach(var x in expected)Check(inv.Slots.Where(s=>s.ItemId==x.Item && s.Hq==x.Hq).Sum(s=>s.Quantity)==x.Qty);
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,advanced,paid,high,total,expired,orders}));
record Award(int Item,int Qty,bool Hq);
record Case(int Id,int Prior,int Level,int Issuer,int Receiver,int Gil,Award[] Fixed,Award[] Options);
