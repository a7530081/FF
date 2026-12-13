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
Operation Op()=>new($"crystalarrival-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.CrystalArrivalPath[]>(File.ReadAllText("crystalarrival.json"))!;
bool hq=false;
int serial=0;
void Replay(R.CrystalArrivalPath path,int pick,int answer,int order,int missing=0){
    var steps=path.Steps.ToArray();
    if(path.Id==69183 && order==1){
        (steps[2],steps[3])=(steps[3],steps[2]);
        path=path with {Steps=steps};
    }
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    FixedQualityReview.Observation? quality=null;
    R.CrystalArrivalObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"crystalarrival-{serial}.json"));
        svc.AttachArrivalQuality(_=>quality);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachCrystalArrival((x,s)=>trace);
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
        bool obj=s.Kind=="interact-eobj",end=stage==255,guard=!end && (s.Has || obj);
        int count=path.Steps.Take(i).Count(x=>x.Stage==stage);
        var (dest,slot)=(path.Id,stage) switch {
            (69145,6)=>(815,25),(69183,4)=>(818,20),_=>(0,0)};
        bool move=dest!=0;

        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.CrystalArrivalObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            move?dest:null,move?slot:null,move?true:null,move?true:null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.CrystalArrivalObservation bad){
                trace=bad;
                No(svc.CrystalArrivalVisit(Op(),k,stage,v,menu,choice,true));
            }
            if(move){
                Reject(good with {Destination=null});Reject(good with {Destination=s.Actor.Area});
                Reject(good with {TransferSlot=null});Reject(good with {TransferSlot=slot+1});
                Reject(good with {Dispatched=false});Reject(good with {ActiveSource=null});
                Reject(good with {Stage=stage-1});
            }else Reject(good with {Destination=418});
            if(obj){
                Reject(good with {Used=false});Reject(good with {Instance=null});Reject(good with {Instance=s.Actor.Level+1});
                Reject(good with {Counter=count+1});
            }
            if(good.Active==true)Reject(good with {Active=null});
            if(missing!=0){Reject(good);return;}
            trace=good;
            No(svc.CrystalArrivalVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[..s.Movies,-1]},good with {Counter=count+11},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.CrystalArrivalVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};No(svc.CrystalArrivalVisit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};No(svc.CrystalArrivalVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.CrystalArrivalVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.CrystalArrivalVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            if(end && path.Id==69183){
                var key=new FixedQualityReview.Context(path.Id,k.Attempt,k.Actor,op.Id,-1);
                var sample=new FixedQualityReview.Observation(key,true,false,true,[new(27882,2,hq?2:4,1,hq?3:1)]);
                foreach(var bad in new FixedQualityReview.Observation?[]{null,sample with {Changes=[]},sample with {Key=key with {Choice=0}},
                        sample with {Changes=[new(27882,2,3,1,2)]},sample with {Settled=false},sample with {Key=key with {Actor="other"}}}){
                    quality=bad;
                    var refused=svc.CrystalArrivalVisit(op,k,stage,v,menu,choice,true);
                    No(refused);Check(refused.Reason=="missing-fixed-quality","quality gate");
                }
                int reads=0;var extra=Op();
                svc.AttachArrivalQuality(_=>++reads==1?sample with {Key=key with {Operation=extra.Id}}:null);
                var expired=svc.CrystalArrivalVisit(extra,k,stage,v,menu,choice,true);
                No(expired);Check(expired.Reason=="expired-quality","stale proof");
                quality=sample;svc.AttachArrivalQuality(_=>quality);
            }
            var ok=svc.CrystalArrivalVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.CrystalArrivalVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.CrystalArrivalVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                No(svc.CrystalArrivalVisit(Op(),k,stage,v,menu,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            foreach(int item in path.Fixed){
                var slots=inv.Slots.Where(a=>a.ItemId==item);
                Check(slots.All(a=>a.Hq==hq) && slots.Sum(a=>a.Quantity)==(end?(path.Id==69183?2:1):0),"fixed");
            }
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
}
foreach(var p in paths)foreach(var quality in p.Id==69183?new[]{false,true}:new[]{false}){
    hq=quality;
    for(int order=0;order<(p.Id==69183?2:1);order++)
      for(int a=0;a<p.Steps.Aggregate(1,(n,s)=>n*Math.Max(1,s.Menu));a++)
        if(p.Options.Length==0)Replay(p,-1,a,order);
        else for(int i=0;i<p.Options.Length;i++)Replay(p,i,a,order);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,routes=paths.Length}));
