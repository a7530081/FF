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
Operation Op()=>new($"supply68017route-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.Supply68017RoutePath[]>(File.ReadAllText("supply68017route.json"))!;
bool hq=false;
int serial=0;
int retries=0;
void Replay(R.Supply68017RoutePath path,int pick,int answer,int order,int missing=0){
    for(int attempt=0;;attempt++){
        var before=(checks,denied,paid);
        try{SingleRun(path,pick,answer,order,missing);return;}
        catch(IOException ex) when(attempt<2 && OperatingSystem.IsWindows() &&
                (ex.HResult & 65535)==1175 && ex.StackTrace?.Contains("WriteEnvelope")==true){
            (checks,denied,paid)=before;
            retries++;
            System.Threading.Thread.Sleep(150);
        }
    }
}
void SingleRun(R.Supply68017RoutePath path,int pick,int answer,int order,int missing){
    // Pickup, first pre-use, second pre-use. These are independent synthetic snapshots.
    int[][] observed=[[1,1,1],[2,2,1],[5,5,3],[15,15,15]];
    var quantities=observed[order%4];
    var a=path.Steps;
    if(order>=4)path=path with {Steps=[a[0],a[1],a[3],a[2],..a.Skip(4)]};
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    FixedQualityReview.Observation? observedQuality=null;
    R.Supply68017RouteObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"supply68017route-{serial}.json"));
        svc.AttachSupplyQuality(_=>observedQuality);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachSupply68017Route((x,s)=>trace);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior.Where(x=>x!=missing).ToArray(),path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool obj=stage is 1 or 2,end=stage==255,guard=!end && (s.Has || obj);
        int count=path.Steps.Take(i).Count(x=>x.Stage==stage);
        bool extra=stage is 0 or 4 or 5 or 255;
        var g=s.Group;
        var kills=g?.Enemies;
        if(kills?.Length==2 && order%2!=0)kills=kills.Reverse().ToArray();
        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.Supply68017RouteObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            g!=null?true:null,g?.Bit,g?.Field,g?.Limit,kills,kills?.Length>0?true:null,extra?true:null,stage==3?true:null,
            obj?2002093:null,obj?new R.Supply68017Stock(
                stage==1?R.Supply68017Phase.HeldAfterPickup:R.Supply68017Phase.BeforeUse,
                quantities[stage==1?0:count+1]):null,obj?stage==1?"BH":"BL":null,
            obj?stage==1?0:(s.Actor.Npc==2007912?2:5)+order%2:null,
            stage==2?order%4<2?s.Actor.Npc:g!.Enemies.Single().Level:null,stage==2?true:null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.Supply68017RouteObservation bad){
                trace=bad;
                No(svc.Supply68017RouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            if(stage==3){
                Reject(good with {InRange=null});Reject(good with {InRange=false});
                Reject(good with {Used=true,Instance=s.Actor.Level,Active=true});
            }else Reject(good with {InRange=true});
            if(obj){
                var stock=good.Stock!;
                Reject(good with {Stock=null});
                Reject(good with {Stock=stock with {Count=0}});
                Reject(good with {Stock=stock with {Count=16}});
                Reject(good with {Stock=stock with {Phase=R.Supply68017Phase.AfterUse}});
                Reject(good with {Stock=stock with {Phase=stage==1?R.Supply68017Phase.BeforeUse:R.Supply68017Phase.HeldAfterPickup}});
                if(stage==2)Reject(good with {Applied=null});
                Reject(good with {Item=0});Reject(good with {ItemCounter="AL"});
                Reject(good with {Listener=99});Reject(good with {Applied=false});Reject(good with {UseTarget=6829464});
            }else Reject(good with {Item=2002093});
            if(extra){
                Reject(good with {ActiveNpc=null});Reject(good with {ActiveNpc=false});
                var marker=s.Actor with {Level=6829465};
                trace=good with {Actor=marker};
                No(svc.Supply68017RouteVisit(Op(),k,stage,v with {Target=marker},menu,choice,true));
            }else Reject(good with {ActiveNpc=true});
            if(g!=null){
                var other=a.First(x=>x.Group!=null && x.Actor!=s.Actor);
                Reject(good with {Defeated=[other.Group!.Enemies[0],..kills!.Skip(1)]});
                Reject(good with {ConfirmedGroup=null});Reject(good with {Bit=g.Bit+1});
                Reject(good with {Field="ZZ"});Reject(good with {FinalCount=g.Limit-1});
                Reject(good with {Defeated=null});
                if(kills!.Length>0){
                    Reject(good with {AllDead=false});
                    Reject(good with {Defeated=kills.Skip(1).ToArray()});
                    Reject(good with {Defeated=[kills[0],..kills.Skip(2),kills[0]]});
                    Reject(good with {Defeated=[kills[0] with {Slot=0},..kills.Skip(1)]});
                    Reject(good with {Defeated=[kills[0] with {Level=0},..kills.Skip(1)]});
                }else Reject(good with {Defeated=[new(1,2,3)]});
            }else Reject(good with {ConfirmedGroup=true});
            if(obj){
                Reject(good with {Used=false});Reject(good with {Instance=null});Reject(good with {Instance=s.Actor.Level+1});
                Reject(good with {Counter=count+1});
            }
            if(good.Active==true)Reject(good with {Active=null});
            if(missing!=0){Reject(good);return;}
            trace=good;
            No(svc.Supply68017RouteVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[..s.Movies,-1]},good with {Counter=count+11},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.Supply68017RouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=6};No(svc.Supply68017RouteVisit(Op(),k,stage,v,6,choice,true));
            trace=good with {Answer=0};No(svc.Supply68017RouteVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.Supply68017RouteVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.Supply68017RouteVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            if(end){
                var context=new FixedQualityReview.Context(path.Id,k.Attempt,k.Actor,op.Id,pick);
                FixedQualityReview.Delta meal=new(19822,5,hq?5:6,7,hq?8:7);
                var options=path.Options.Select((o,j)=>new FixedQualityReview.Delta(o.Id,1,1+(j==pick&&!o.Hq?o.Count:0),
                    2,2+(j==pick&&o.Hq?o.Count:0))).ToArray();
                var sample=new FixedQualityReview.Observation(context,true,false,true,[meal,..options]);
                foreach(var bad in new FixedQualityReview.Observation?[]{null,sample with {Key=context with {Choice=(pick+1)%4}},
                    sample with {Changes=options},sample with {Changes=[meal]},sample with {Changes=[meal with {After=6,HighAfter=8},..options]},
                    sample with {Changes=[meal,..options.Select((d,j)=>j==pick?d with {After=1,HighAfter=2}:d)]}}){
                    observedQuality=bad;
                    var refusedQuality=svc.Supply68017RouteVisit(op,k,stage,v,menu,choice,true);
                    No(refusedQuality);Check(refusedQuality.Reason=="missing-supply-quality","wrong gate "+refusedQuality.Reason);
                }
                int reads=0;var staleOp=Op();
                svc.AttachSupplyQuality(_=>++reads==1?sample with {Key=context with {Operation=staleOp.Id}}:null);
                var changed=svc.Supply68017RouteVisit(staleOp,k,stage,v,menu,choice,true);
                No(changed);Check(changed.Reason=="expired-supply-quality","expired");
                observedQuality=sample;svc.AttachSupplyQuality(_=>observedQuality);
            }
            var ok=svc.Supply68017RouteVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.Supply68017RouteVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.Supply68017RouteVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && !end && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                No(svc.Supply68017RouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            foreach(int item in path.Fixed){
                var slots=inv.Slots.Where(a=>a.ItemId==item);
                Check(slots.All(a=>a.Hq==hq) && slots.Sum(a=>a.Quantity)==(end?1:0),"fixed");
            }
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
}
foreach(var quality in new[]{false,true})foreach(var p in paths){
    hq=quality;
    foreach(int miss in p.Prior)Replay(p,-1,0,0,miss);
    for(int order=0;order<8;order++)
      for(int a=0;a<p.Steps.Aggregate(1,(n,s)=>n*Math.Max(1,s.Menu));a++)
        if(p.Options.Length==0)Replay(p,-1,a,order);
        else for(int i=0;i<p.Options.Length;i++)Replay(p,i,a,order);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,retries,routes=paths.Length}));
