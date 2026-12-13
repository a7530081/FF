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
Operation Op()=>new($"growerroute-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.GrowerRoutePath[]>(File.ReadAllText("growerroute.json"))!;
bool hq=false;
int serial=0;
int retries=0;
void Replay(R.GrowerRoutePath path,int pick,int answer,int order,int missing=0){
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
void SingleRun(R.GrowerRoutePath path,int pick,int answer,int order,int missing){
    int[][] orders=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
    if(path.Id==70465){
        var a=path.Steps;
        path=path with {Steps=[..a.Take(2),..orders[order%6].Select(j=>a[2+j]),a[5],a[order<6?6:7],a[order<6?7:6],a[8]]};
    }
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    FixedQualityReview.Observation? quality=null;
    R.GrowerRouteObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"growerroute-{serial}.json"));
        svc.AttachGrowerQuality(_=>quality);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachGrowerRoute((x,s)=>trace);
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
        bool obj=(s.Group!=null || s.Kind=="interact-eobj"),end=stage==255,guard=!end && (s.Has || obj);
        int count=path.Steps.Take(i).Count(x=>x.Stage==stage);
        bool extra=path.Id==70467 && stage is 1 or 255;
        var g=s.Group;
        var kills=g?.Enemies;
        if(kills?.Length==3)kills=orders[order].Select(j=>g!.Enemies[j]).ToArray();
        if(kills?.Length==2 && order%2!=0)kills=kills.Reverse().ToArray();
        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.GrowerRouteObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            g!=null?true:null,g?.Bit,g?.Field,g?.Limit,kills,kills?.Length>0?true:null,extra?true:null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.GrowerRouteObservation bad){
                trace=bad;
                No(svc.GrowerRouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            if(extra){
                Reject(good with {BindingsConfirmed=null});Reject(good with {BindingsConfirmed=false});
                trace=good;
                No(svc.GrowerRouteVisit(Op(),k,stage,v with {Cast=v.Cast with {Bound=s.Bound.Reverse().ToArray()}},menu,choice,true));
            }else Reject(good with {BindingsConfirmed=true});
            if(g!=null){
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
            No(svc.GrowerRouteVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[..s.Movies,-1]},good with {Counter=count+11},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.GrowerRouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=6};No(svc.GrowerRouteVisit(Op(),k,stage,v,6,choice,true));
            trace=good with {Answer=0};No(svc.GrowerRouteVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.GrowerRouteVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.GrowerRouteVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            if(end && path.Id==70465){
                var key=new FixedQualityReview.Context(path.Id,k.Attempt,k.Actor,op.Id,-1);
                var sample=new FixedQualityReview.Observation(key,true,false,true,[new(44101,2,hq?2:4,1,hq?3:1)]);
                foreach(var bad in new FixedQualityReview.Observation?[]{null,sample with {Changes=[]},sample with {Key=key with {Choice=0}},
                        sample with {Changes=[new(44101,2,3,1,2)]},sample with {Settled=false},sample with {Key=key with {Actor="other"}}}){
                    quality=bad;
                    var refused=svc.GrowerRouteVisit(op,k,stage,v,menu,choice,true);
                    No(refused);Check(refused.Reason=="missing-fixed-quality","quality gate");
                }
                int reads=0;var staleOp=Op();
                svc.AttachGrowerQuality(_=>++reads==1?sample with {Key=key with {Operation=staleOp.Id}}:null);
                var expired=svc.GrowerRouteVisit(staleOp,k,stage,v,menu,choice,true);
                No(expired);Check(expired.Reason=="expired-quality","stale proof");
                quality=sample;svc.AttachGrowerQuality(_=>quality);
            }
            var ok=svc.GrowerRouteVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.GrowerRouteVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.GrowerRouteVisit(Op(),k,stage,v,menu,choice,true));
            if((obj || path.Id==70465 && stage==2) && !end && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                No(svc.GrowerRouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            foreach(int item in path.Fixed){
                var slots=inv.Slots.Where(a=>a.ItemId==item);
                Check(slots.All(a=>a.Hq==hq) && slots.Sum(a=>a.Quantity)==(end?2:0),"fixed");
            }
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
}
foreach(var p in paths)foreach(var quality in p.Id==70465?new[]{false,true}:new[]{false}){
    hq=quality;
    Replay(p,-1,0,0,p.Prior.Single());
    for(int order=0;order<(p.Id==70465?12:2);order++)
      for(int a=0;a<p.Steps.Aggregate(1,(n,s)=>n*Math.Max(1,s.Menu));a++)
        if(p.Options.Length==0)Replay(p,-1,a,order);
        else for(int i=0;i<p.Options.Length;i++)Replay(p,i,a,order);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,retries,routes=paths.Length}));
