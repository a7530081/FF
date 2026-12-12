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
Operation Op()=>new($"duskobject-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.DuskObjectPath[]>(File.ReadAllText("duskobject.json"))!;
int serial=0;
void Replay(R.DuskObjectPath path,int pick,int answer,int order,int missing=0){
    var steps=path.Steps.ToArray();
    foreach(int seq in new[]{1,2}){
        int first=Array.FindIndex(steps,s=>s.Stage==seq);
        int len=steps.Count(s=>s.Stage==seq);
        int permutation=order;
        for(int j=len;j>1;j--){
            int index=first+permutation%j;permutation/=j;
            (steps[first+j-1],steps[index])=(steps[index],steps[first+j-1]);
        }
    }
    for(int j=0;j<steps.Length;j++){
        var x=steps[j];
        if(x.Kind=="interact-eobj" && (path.Id==68843 && order>=6 || path.Id==68846 && (order & (1<<(x.Stage-1)))!=0 || path.Id==68864 && x.Stage==3 && order==1))
            steps[j]=x with {Actor=x.Actor with {Slot=x.Actor.Slot+1}};
    }
    path=path with {Steps=steps};
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.DuskObjectObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"duskobject-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachDuskObject((x,s)=>trace);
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
        var (id,qty)=path.Id switch {68829=>(2002618,3),68842=>(2002533,1),68852=>(2002538,6),68855=>(2002578,1),_=>(0,0)};
        bool trade=end && id!=0;

        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.DuskObjectObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            trade?id:null,trade?qty:null,trade?true:null,trade?qty:null,(path.Id==68843 && stage==1 || path.Id==68846 && stage is 1 or 2 or 3 || path.Id==68864 && stage==3)?true:null,
            k.Quest==68843 && stage==1?2002534:k.Quest==68864 && stage==3?2002546:null,path.Id==68842 && stage==2 && menu==2?order+1:null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.DuskObjectObservation bad){
                trace=bad;
                No(svc.DuskObjectVisit(Op(),k,stage,v,menu,choice,true));
            }
            if(obj){
                Reject(good with {Used=false});Reject(good with {Instance=null});Reject(good with {Instance=s.Actor.Level+1});
                Reject(good with {Counter=count+1});
            }
            if(path.Id==68864 && stage==4){
                var badSlot=s.Actor with {Slot=s.Actor.Slot+1};
                trace=good with {Actor=badSlot};
                No(svc.DuskObjectVisit(Op(),k,stage,v with {Target=badSlot},menu,choice,true));
            }
            if(good.Active==true)Reject(good with {Active=null});
            if(trade){
                Reject(good with {TradeItem=1});Reject(good with {Given=0});Reject(good with {Transferred=null});
            }
            if(trade){
                Reject(good with {Held=null});Reject(good with {Held=qty-1});Reject(good with {Given=qty+1});
            }
            if(good.ListenerConfirmed==true)Reject(good with {ListenerConfirmed=null});
            if(good.UsedItem!=null)Reject(good with {UsedItem=null});
            Reject(good with {UsedItem=1});
            if(good.FollowUp!=null)Reject(good with {FollowUp=null});
            Reject(good with {FollowUp=4});
            if(path.Id==68846 && obj)Reject(good with {Stage=stage-1});
            if(missing!=0){Reject(good);return;}
            trace=good;
            No(svc.DuskObjectVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[888]},good with {Counter=count+11},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.DuskObjectVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};No(svc.DuskObjectVisit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};No(svc.DuskObjectVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.DuskObjectVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.DuskObjectVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.DuskObjectVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.DuskObjectVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.DuskObjectVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                No(svc.DuskObjectVisit(Op(),k,stage,v,menu,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            foreach(int item in path.Fixed){
                var slots=inv.Slots.Where(a=>a.ItemId==item);
                Check(slots.All(a=>!a.Hq) && slots.Sum(a=>a.Quantity)==(end?(path.Id==68852?3:1):0),"fixed");
            }
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
}
foreach(var p in paths){
    if(p.Id==68846)foreach(int missing in p.Prior)Replay(p,-1,0,0,missing);
    for(int a=0;a<p.Steps.Aggregate(1,(n,s)=>n*Math.Max(1,s.Menu));a++){
        int count=p.Id switch {68829 or 68852=>6,68843=>12,68846=>8,68864=>2,68842 when a==1=>3,_=>1};
        for(int order=0;order<count;order++)Replay(p,-1,a,order);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,routes=paths.Length}));
