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
Operation Op()=>new($"supplyroute-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.SupplyRoutePath[]>(File.ReadAllText("supplyroute.json"))!;
int serial=0;
void Replay(R.SupplyRoutePath path,int pick,int answer,int order,int missing=0){
    int[][] orders=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
    var sites=path.Steps.Where(x=>x.Stage==3).ToArray();
    var patrols=path.Steps.Where(x=>x.Stage==4).ToArray();
    path=path with {Steps=[..path.Steps.Take(3),..orders[order].Select(j=>sites[j]),
        ..Enumerable.Range(0,7).Select(j=>patrols[(order+(order%2==0?j:6-j))%7]),path.Steps.Last()]};
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.SupplyRouteObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"supplyroute-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachSupplyRoute((x,s)=>trace);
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
        bool obj=stage is 2 or 3 or 4,end=stage==255,guard=!end && (s.Has || obj);
        int count=path.Steps.Take(i).Count(x=>x.Stage==stage);
        var g=s.Group;
        var kills=g?.Enemies;
        if(kills?.Length==3)kills=orders[order].Select(j=>g!.Enemies[j]).ToArray();
        if(kills?.Length==2 && order%2!=0)kills=kills.Reverse().ToArray();
        if(kills?.Length==4 && order%2!=0)kills=kills.Reverse().ToArray();
        bool hasSupply=obj || end;
        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.SupplyRouteObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            g!=null?true:null,g?.Bit,g?.Field,g?.Limit,kills,kills?.Length>0?true:null,
            obj?s.Slots[order%s.Slots.Length]:null,hasSupply?stage<4?2002562:2002563:null,
            hasSupply?stage==4?"EH":"BH":null,hasSupply?end?7:stage==4?count+1:3-count:null,
            hasSupply?true:null,stage==3?s.Actor.Npc-2009915:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.SupplyRouteObservation bad){
                trace=bad;
                No(svc.SupplyRouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            if(hasSupply){
                Reject(good with {Amount=good.Amount-1});Reject(good with {Receipt=false});Reject(good with {InventoryField="AL"});
                Reject(good with {Item=0});Reject(good with {UseBit=9});
                if(obj)Reject(good with {Listener=88});
                if(end)Reject(good with {Traded=false});
            }else Reject(good with {Item=2002562});
            if(g!=null){
                Reject(good with {Defeated=patrols.First(a=>a.Actor!=s.Actor && a.Group!.Limit==g.Limit).Group!.Enemies});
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
            No(svc.SupplyRouteVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[..s.Movies,-1]},good with {Counter=count+11},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.SupplyRouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=6};No(svc.SupplyRouteVisit(Op(),k,stage,v,6,choice,true));
            trace=good with {Answer=0};No(svc.SupplyRouteVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.SupplyRouteVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.SupplyRouteVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.SupplyRouteVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.SupplyRouteVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.SupplyRouteVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && !end && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                No(svc.SupplyRouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            foreach(int fixedItem in path.Fixed){
                var slots=inv.Slots.Where(a=>a.ItemId==fixedItem);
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
    Replay(p,-1,0,0,p.Prior.Single());
    for(int order=0;order<6;order++)
      for(int a=0;a<p.Steps.Aggregate(1,(n,s)=>n*Math.Max(1,s.Menu));a++)
        if(p.Options.Length==0)Replay(p,-1,a,order);
        else for(int i=0;i<p.Options.Length;i++)Replay(p,i,a,order);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,routes=paths.Length}));
