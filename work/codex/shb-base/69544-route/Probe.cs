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
Operation Op()=>new($"storm69544-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.Storm69544Path[]>(File.ReadAllText("storm69544.json"))!;
int serial=0;
void Replay(R.Storm69544Path path,int pick,int answer,int[] order){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.Storm69544Observation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"storm69544-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachStorm69544((x,s)=>trace);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior,path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=!end && s.Has;

        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        R.Storm69544Combat? combat=stage==3?new(true,true,order.Select((x,j)=>
            new R.Storm69544Kill(8537813+x,12661,7+x,j,j+1,true,true,true)).ToArray()):null;
        R.Storm69544Pickup? pickup=stage==4?new(2003056,"BH",1,true):null;
        R.Storm69544Receipt? trade=end?new(k,serial,s.Actor,2003056,1,
            new(serial,R.Storm69544Phase.BeforeOffer,2003056,"BH",1),
            new(serial,R.Storm69544Phase.AfterCommit,2003056,"BH",0),1,true,false):null;
        var good=new R.Storm69544Observation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,combat,pickup,trade,stage is 1 or 2 or 4?true:null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.Storm69544Observation x){
                trace=x;
                No(svc.Storm69544Visit(Op(),k,stage,v,menu,choice,true));
            }
            if(combat!=null){
                Reject(good with {Combat=null});
                Reject(good with {Combat=combat with {Triggered=false}});
                Reject(good with {Combat=combat with {TriggerOwner=null}});
                var results=combat.Results;
                Reject(good with {Combat=combat with {Results=results[..2]}});
                Reject(good with {Combat=combat with {Results=[..results,results[0]]}});
                var h=results[1];
                foreach(var wrong in new[]{h with {Level=results[0].Level,Slot=results[0].Slot},h with {Base=12662},
                    h with {Slot=10},h with {BeforeAL=0},h with {AfterAL=3},h with {Owned=null},
                    h with {Defeated=false},h with {Synced=null}})
                    Reject(good with {Combat=combat with {Results=[results[0],wrong,results[2]]}});
            }
            if(pickup!=null){
                Reject(good with {Pickup=null});
                foreach(var bad in new[]{pickup with {Item=1},pickup with {Field="AL"},pickup with {Count=0},pickup with {Obtained=null}})
                    Reject(good with {Pickup=bad});
            }
            if(trade!=null){
                Reject(good with {Trade=null});
                var pre=trade.Before!;var post=trade.After!;
                foreach(var bad in new[]{trade with {Before=null},trade with {After=null},trade with {Cancelled=true},
                    trade with {Recipient=s.Actor with {Slot=3}},trade with {Key=k with {Attempt=serial+1}},
                    trade with {TradeResult=0},trade with {Committed=null},trade with {OfferedItem=2003057},
                    trade with {Before=post,After=pre},trade with {After=post with {Count=1}},
                    trade with {After=post with {Transaction=serial+1}},trade with {Before=pre with {Field="AL"}}})
                    Reject(good with {Trade=bad});
            }
            Reject(good with {ResultAL1=false});
            trace=good;
            No(svc.Storm69544Visit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {Counter=5},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.Storm69544Visit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};No(svc.Storm69544Visit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};No(svc.Storm69544Visit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.Storm69544Visit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.Storm69544Visit(Op(),k,stage,bad,menu,choice,true));
            var before=svc.GetInventorySnapshot(Op());
            Check(before.Gil==balance && !before.Slots.Any(a=>path.Options.Any(o=>o.Id==a.ItemId)),"early");
            var ok=svc.Storm69544Visit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.Storm69544Visit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.Storm69544Visit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
}
foreach(var order in new int[][]{[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]})
    for(int answer=0;answer<3;answer++)
        for(int pick=0;pick<4;pick++)Replay(paths.Single(),pick,answer,order);
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,routes=paths.Length}));
