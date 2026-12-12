#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"borealtalk-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.BorealTalkPath[]>(File.ReadAllText("borealtalk.json"))!;
int serial=0,battles=0,returns=0,receiptRejects=0;
void Replay(R.BorealTalkPath path,int pick,int answer,int? only=null){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.BorealTicket? ledger=null;
    R.BorealEvidence? battle=null;
    R.BorealWin? victory=null;
    R.BorealTalkObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"borealtalk-{serial}.json"));
        svc.AttachBorealLedger(_=>ledger);
        svc.AttachBorealResult((x,s)=>battle);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachBorealTalk((x,s)=>trace);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),only.HasValue?[only.Value]:path.Prior,path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=!end && s.Has;

        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:answer,choice=end?pick:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.BorealTalkObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            if(only.HasValue){
                No(svc.BorealTalkVisit(Op(),k,stage,v,menu,choice,true));
                return;
            }
            if(s.Menu>0){
                trace=good with {Answer=s.Menu};
                No(svc.BorealTalkVisit(Op(),k,stage,v,s.Menu,choice,true));
                trace=good;
            }
            battle=null;ledger=null;
            bool win=(path.Id,stage) is (67133,3) or (67142,1);
            bool back=(path.Id,stage) is (67133,255) or (67142,2);
            if(win || back){
                if(win){
                    victory=new(k,stage,path.Id==67133?105:108,path.Id==67133?456:457,10000L+serial,op.Id);
                    battles++;
                }else returns++;
                var active=new R.BorealTicket(victory!,win?null:op.Id);
                var prior=active with {Win=active.Win with {Instance=active.Win.Instance-1}};
                var result=win?new R.BorealEvidence(active,true,true,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",null,null,false):
                    new R.BorealEvidence(active,null,null,null,true,s.Actor.Area,false);
                ledger=active;
                void Reject(R.BorealEvidence? wrong,string reason="unconfirmed-battle"){
                    battle=wrong;
                    var refused=svc.BorealTalkVisit(op,k,stage,v,menu,choice,true);
                    No(refused);Check(refused.Reason==reason,"wrong gate "+refused.Reason);
                    receiptRejects++;
                }
                Reject(null);Reject(result with {Cancelled=true});Reject(result with {Ticket=prior});
                ledger=null;Reject(result);
                foreach(var bad in new[]{active.Win with {Key=k with {Attempt=99}},active.Win with {Stage=0},
                    active.Win with {Battle=193},active.Win with {Area=1},active.Win with {Instance=0}}){
                    ledger=active with {Win=bad};Reject(result with {Ticket=ledger});
                }
                ledger=active;
                if(win){
                    Reject(result with {Entered=false});Reject(result with {Won=false});Reject(result with {Won=null});
                    Reject(result with {Director="DIRECTOR_RESULT_ID_QUEST_BATTLE_2"});Reject(result with {Returned=true});
                }else{
                    Reject(result with {Returned=false});Reject(result with {TargetArea=active.Win.Area});
                    Reject(result with {Ticket=active with {ReturnId="stale"}});Reject(result with {Won=true});
                    ledger=prior;Reject(result with {Ticket=prior},"missing-victory");
                    ledger=active with {Win=active.Win with {VictoryId="missing"}};
                    Reject(result with {Ticket=ledger},"missing-victory");
                }
                battle=result;ledger=active;
            }
            No(svc.BorealTalkVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=4},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                No(svc.BorealTalkVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=4};No(svc.BorealTalkVisit(Op(),k,stage,v,4,choice,true));
            trace=good with {Answer=0};No(svc.BorealTalkVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.BorealTalkVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.BorealTalkVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.BorealTalkVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage} {ok.Reason}");
            if(end)paid++;


        }
        using(var svc=Open()){
            if(ledger is {} current){
                ledger=current with {Win=current.Win with {Instance=current.Win.Instance+1}};
                No(svc.BorealTalkVisit(op,k,stage,v,menu,choice,true));
                receiptRejects++;
                ledger=current;
            }
            Check(svc.BorealTalkVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.BorealTalkVisit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            foreach(int item in path.Fixed){
                var slots=inv.Slots.Where(a=>a.ItemId==item);
                Check(slots.All(a=>!a.Hq) && slots.Sum(a=>a.Quantity)==(end?1:0),"fixed");
            }
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
}
foreach(var p in paths){
    if(p.Id==67133)foreach(int id in p.Prior)Replay(p,-1,1,id);
    Replay(p,-1,1);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,battles,returns,receiptRejects}));
