#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using T=Reimagined.Runs.BattleTransition;
using R=Reimagined.Runs.RunService;
using S=Reimagined.Runs.SunReturn;
var rules=new QuestRules(QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json")));
var plans=JsonSerializer.Deserialize<S.Plan[]>(File.ReadAllText("returns.json"))!;
var cases=JsonSerializer.Deserialize<Case[]>(File.ReadAllText("cases.json"))!;
int contacts=0,expired=0,high=0,total=0,paid=0,op=0;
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
    var e=new S.Visit(k,p.Stage,5020000,p.Slot,p.Area,p.Marker,p.Zero?0:null,123,"win","arrive",true,true,true,true,false,true,1,false,true);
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
        e with {PriorValue=true},e with {PriorValue=null},e with {IsPlayer=false},e with {IsPlayer=null},
        e with {Flag=0},e with {StageConfirmed=null},e with {StageConfirmed=false},e with {Active=null},e with {Accepted=false},e with {Arrived=false},e with {Finished=null},e with {Cancelled=true}})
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
        var claim=new R.SunClaim(l,aCase.Receiver,pick,"claim",true,false);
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
            Check(r.SunWin(win,w,_=>throw new Exception())==-1);
            R.SunStart? pair=null;
            if(id==70419)Check(r.QuestTalk(Op(),id,1048375).Entry?.Seq==2);
            if(id==70444){
                Check(r.QuestInteract(Op(),id,2013656).Entry?.Seq==2);
                Check(r.QuestTalk(Op(),id,1047678).Entry?.Seq==3);
            }
            if(id==70478){
                var token=Op();
                var first=new R.SunMeet(k,token.Id,1,1048122,10415384,1191,0,false,true,false);
                Check(r.SunFirst(token,first,_=>throw new Exception())==-1);
                Check(r.SunFirst(token,first with {Stage=2},_=>first,true)==-1);
                Check(r.SunFirst(token,first,_=>first,true)==2);
                pair=new(first,first with {Stage=2,Id=w.Confirmation});
                var bad=w with {Result="wrong"};
                Check(r.SunWin(new Operation("wrong",k.Owner,k.Actor),bad,_=>bad,true,_=>new R.SunStart(first,first))==-1);
                var old=w with {Result="old"};
                Check(r.SunWin(new Operation("old",k.Owner,k.Actor),old,_=>old,true,_=>pair with {Prior=first with {Id="expired"}})==-1);
            }
            Check(!r.TestOrdinary(Op(),id,b.Target));
            Check(!r.SunClaimReward(Op(),claim,_=>claim,true).Accepted);
            Check(r.SunWin(Op(),w,_=>w,true)==-1);
            var cancelled=w with {Cancelled=true,Result="cancel"};
            Check(r.SunWin(new Operation("cancel",k.Owner,k.Actor),cancelled,_=>cancelled,true)==-1);
            Check(r.SunWin(win,w,_=>w,true,_=>pair)==b.Next);
            Check(r.SunWin(win,w,_=>w,true,_=>pair)==b.Next);
        }
        using(var r=Open()){
            Check(!r.SunClaimReward(Op(),claim,_=>claim,true).Accepted);
            Check(r.SunBack(back,l,_=>throw new Exception())==-1);
            var fake=l with {Victory=w with {Instance=300},Current=e with {Instance=300,EventId="foreign"}};
            Check(r.SunBack(new Operation("foreign",k.Owner,k.Actor),fake,_=>fake,true)==-1);
            Check(r.SunBack(back,l,_=>l,true)==p.Next);
            Check(r.SunBack(back,l,_=>l,true)==p.Next);
            if(id==70785){
                (int npc,int level)[] visits=[(1052252,11041740),(1052255,11041748)];
                R.SunContact? prev=null;
                for(int j=0;j<visits.Length;j++){
                    var token=Op();
                    var x=new R.SunContact(l,3+j,p.Area,visits[j].npc,visits[j].level,token.Id,prev?.Id??e.EventId,true,true,false,true,0,false);
                    Check(r.SunVisit(token,x,prev,_=>throw new Exception())==-1);
                    var pilot=x with {BitBefore=true};
                    Check(r.SunVisit(token,pilot,prev,_=>pilot,true)==-1);
                    var wrongPrior=Op();
                    var bad=x with {Id=wrongPrior.Id,Prior="stale"};
                    Check(r.SunVisit(wrongPrior,bad,prev,_=>bad,true)==-1);
                    Check(r.SunVisit(token,x,prev,_=>x,true)==(j+1==visits.Length?255:4+j));
                    prev=x;contacts++;
                }
                claim=claim with {Last=prev};
                var miss=claim with {Last=null,ClaimId="nolast"};
                Check(!r.SunClaimReward(new Operation("nolast",k.Owner,k.Actor),miss,_=>miss,true).Accepted);
            }
            Check(!r.SunClaimReward(ticket,claim,_=>throw new Exception()).Accepted);
            var stale=claim with {ClaimId="stale",Return=fake with {Current=e with {Instance=300}}};
            Check(!r.SunClaimReward(new Operation("stale",k.Owner,k.Actor),stale,_=>stale,true).Accepted);
            var decline=claim with {ClaimId="decline",Cancelled=true};
            Check(!r.SunClaimReward(new Operation("decline",k.Owner,k.Actor),decline,_=>decline,true).Accepted);
            var wrong=claim with {ClaimId="wrongClaim"};
            Check(!r.SunClaimReward(new Operation("wrongClaim",k.Owner,k.Actor),wrong,_=>null,true).Accepted);
            Check(r.GetInventorySnapshot(Op()).Gil==baseline);
            if(attempt<0){
                for(int z=0;z<10;z++)r.GetInventorySnapshot(Op());
                Check(!r.SunClaimReward(ticket,claim,_=>claim,true).Accepted);
                Check(r.GetInventorySnapshot(Op()).Gil==baseline);
                expired++;continue;
            }
            var done=r.SunClaimReward(ticket,claim,_=>claim,true);
            Check(r.SunClaimReward(ticket,claim,_=>claim,true).Cleared);
            Check(done.Cleared && done.Reward?.Gil==aCase.Gil);
            Check(done.Reward!.Items.SequenceEqual(expected.Select(x=>new QuestRewardItemDef(x.Item,x.Qty))));
            foreach(var x in expected)Check(done.Reward.Changed.Any(s=>s.ItemId==x.Item && s.Hq==x.Hq));
            total+=aCase.Gil;paid++;high+=expected.Count(x=>x.Hq);
        }
        using(var r=Open()){
            var repeat=claim with {ClaimId="again"};
            Check(!r.SunClaimReward(new Operation("again",k.Owner,k.Actor),repeat,_=>repeat,true).Accepted);
            var inv=r.GetInventorySnapshot(Op());
            Check(inv.Gil==baseline+aCase.Gil);
            foreach(var x in expected)Check(inv.Slots.Where(s=>s.ItemId==x.Item && s.Hq==x.Hq).Sum(s=>s.Quantity)==x.Qty);
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,advanced,paid,high,total,expired,contacts}));
record Award(int Item,int Qty,bool Hq);
record Case(int Id,int Prior,int Level,int Issuer,int Receiver,int Gil,Award[] Fixed,Award[] Options);
