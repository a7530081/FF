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
Operation Op()=>new($"otisdelivery-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.OtisDeliveryPath[]>(File.ReadAllText("otisdelivery.json"))!;
int serial=0;
void Replay(R.OtisDeliveryPath path,int pick,int answer,int order,int missing=0){
    var steps=path.Steps.ToArray();
    if(order!=0){
        int perm=order,first=Array.FindIndex(steps,x=>x.Kind=="interact-eobj");
        for(int j=steps.Count(x=>x.Kind=="interact-eobj");j>1;j--){
            int idx=first+perm%j;perm/=j;
            (steps[idx],steps[first+j-1])=(steps[first+j-1],steps[idx]);
        }
        path=path with {Steps=steps};
    }
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.OtisDeliveryObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"otisdelivery-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachOtisDelivery((x,s)=>trace);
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
        var (id,qty)=(path.Id,stage) switch {(70476,2)=>(2003578,5),_=>(0,0)};
        bool trade=id!=0;
        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.OtisDeliveryObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            trade?id:null,trade?qty:null,trade?true:null,trade?qty:null,null,null,null,null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.OtisDeliveryObservation bad){
                trace=bad;
                No(svc.OtisDeliveryVisit(Op(),k,stage,v,menu,choice,true));
            }
            Reject(good with {Destination=418});
            if(obj){
                foreach(int marker in new[]{10414164,10414165,10414166}){
                    var fake=s.Actor with {Level=marker};
                    trace=good with {Actor=fake,Instance=marker};
                    No(svc.OtisDeliveryVisit(Op(),k,stage,v with {Target=fake},menu,choice,true));
                }
                Reject(good with {Used=false});Reject(good with {Instance=null});Reject(good with {Instance=s.Actor.Level+1});
                Reject(good with {Counter=count+1});
            }
            if(good.Active==true)Reject(good with {Active=null});
            if(trade){
                Reject(good with {TradeItem=id+1});Reject(good with {Given=0});Reject(good with {Transferred=null});
            }
            if(trade){
                Reject(good with {Held=null});Reject(good with {Held=qty-1});Reject(good with {Given=qty+1});
            }
            if(missing!=0){Reject(good);return;}
            trace=good;
            No(svc.OtisDeliveryVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[..s.Movies,-1]},good with {Counter=count+11},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.OtisDeliveryVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=7};No(svc.OtisDeliveryVisit(Op(),k,stage,v,7,choice,true));
            trace=good with {Answer=0};No(svc.OtisDeliveryVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.OtisDeliveryVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.OtisDeliveryVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.OtisDeliveryVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.OtisDeliveryVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.OtisDeliveryVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                No(svc.OtisDeliveryVisit(Op(),k,stage,v,menu,choice,true));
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
foreach(var p in paths){
    for(int order=0;order<(2);order++)
      for(int a=0;a<p.Steps.Aggregate(1,(n,s)=>n*Math.Max(1,s.Menu));a++)
        if(p.Options.Length==0)Replay(p,-1,a,order);
        else for(int i=0;i<p.Options.Length;i++)Replay(p,i,a,order);
}

var q=book.Find(70476)!;
var rules=new QuestRules(book);
var trial=q with {Steps=q.Steps.Select(s=>s.Seq==1?s with {Qty=5,TodoCounter="UI8AL"}:s).ToArray()};
var permutations=new HashSet<string>();
for(int perm=0;perm<120;perm++){
    var targets=paths.Single(x=>x.Id==70476).Steps.Where(x=>x.Stage==1).Select(x=>x.Actor).ToArray();
    int m=perm;
    for(int j=5;j>1;j--){int i=m%j;m/=j;(targets[i],targets[j-1])=(targets[j-1],targets[i]);}
    Check(permutations.Add(string.Join(",",targets.Select(x=>x.Npc))),"unique");
    var log=new ClientQuestLog();
    var progress=new QuestProgress{Seq=1};
    log.Active.Add(q.Id,progress);
    for(int i=0;i<5;i++){
        var a=targets[i];
        Check(rules.Interact(log,trial,a.Npc,a.Level).Ok && progress.Seq==(i==4?2:1),"advance");
        Check(!rules.Interact(log,trial,a.Npc,a.Level).Ok,"repeat");
    }
}

Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,routes=paths.Length,orders=permutations.Count}));
