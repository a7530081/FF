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
Operation Op()=>new($"fang69308route-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.Fang69308RoutePath[]>(File.ReadAllText("fang69308route.json"))!;
int serial=0;
int retries=0;
void Replay(R.Fang69308RoutePath path,int pick,int answer,int[] order,int missing=0){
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
void SingleRun(R.Fang69308RoutePath path,int pick,int answer,int[] order,int missing){
    var sites=path.Steps.Where(x=>x.Stage==2).ToArray();
    var a=path.Steps.Take(2).Concat(order.Select(i=>sites[i])).Concat(path.Steps.Skip(8)).ToArray();
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.Fang69308RouteObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"fang69308route-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachFang69308Route((x,s)=>trace);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior.Where(x=>x!=missing).ToArray(),path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<a.Length;i++){
        var s=a[i];
        int stage=s.Stage;
        bool obj=stage is 2 or 4,end=stage==255,guard=!end && (s.Has || stage==2);
        int count=a.Take(i).Count(x=>x.Stage==stage);
        bool extra=s.Group==null;
        var g=s.Group;
        var kills=g?.Enemies;
        if(kills!=null && order[0]%2!=0)kills=kills.Reverse().ToArray();
        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.Fang69308RouteObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            g!=null?true:null,g?.Bit,g?.Field,g?.Limit,kills,kills?.Length>0?true:null,extra?true:null,
            stage==2?s.Actor.Slot+(order[1]%2):null,stage==2?2003001:stage==3?2003002:null,stage==2?2003002:null,
            stage==2?"DL/EH":stage==3?"BH":null,stage==3?true:null,stage==2?true:null,stage==2?true:null,
            stage==2?count+1:null,stage==4?true:null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.Fang69308RouteObservation bad){
                trace=bad;
                No(svc.Fang69308RouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            if(stage==2){
                Reject(good with {AppliedSlot=null});Reject(good with {AppliedSlot=s.Actor.Slot+2});
                Reject(good with {Item=0});Reject(good with {ItemCounter="AL"});Reject(good with {Loot=0});
                Reject(good with {ItemReceived=false});Reject(good with {Attributed=false});Reject(good with {AfterAH=count});
                Reject(good with {Counter=count+1,AfterAH=count+2});
            }else if(stage==3){
                Reject(good with {Item=0});Reject(good with {ItemCounter="EH"});Reject(good with {Traded=false});
            }else Reject(good with {Item=2003001});
            if(stage==4)Reject(good with {Waited=null});
            if(extra){
                Reject(good with {ActiveNpc=null});Reject(good with {ActiveNpc=false});
                var marker=s.Actor with {Level=8370885};
                trace=good with {Actor=marker};
                No(svc.Fang69308RouteVisit(Op(),k,stage,v with {Target=marker},menu,choice,true));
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
            No(svc.Fang69308RouteVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[..s.Movies,-1]},good with {Counter=count+11},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.Fang69308RouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=6};No(svc.Fang69308RouteVisit(Op(),k,stage,v,6,choice,true));
            trace=good with {Answer=0};No(svc.Fang69308RouteVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.Fang69308RouteVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.Fang69308RouteVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.Fang69308RouteVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==a[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.Fang69308RouteVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.Fang69308RouteVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && !end && a[i+1].Stage==stage){
                trace=good with {Counter=count+1,AfterAH=count+2};
                No(svc.Fang69308RouteVisit(Op(),k,stage,v,menu,choice,true));
            }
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
int orders=0;
foreach(var p in paths){
    Replay(p,0,0,[0,1,2],p.Prior.Single());
    for(int i=0;i<6;i++)
        for(int j=0;j<6;j++)if(i!=j)
            for(int k=0;k<6;k++)if(i!=k && j!=k){
                Replay(p,orders%4,0,[i,j,k]);
                orders++;
            }
}
Check(orders==120 && paid==120,"six choose three ordered");
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,retries,orders,routes=paths.Length}));
