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
Operation Op()=>new($"orbitobject-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.OrbitObjectPath[]>(File.ReadAllText("orbitobject.json"))!;
int serial=0;
void Replay(R.OrbitObjectPath path,int pick,int answer,int order,int missing=0){
    var steps=path.Steps.ToArray();
    if(path.Id==69971){
        int selector=order;
        steps=steps.GroupBy(s=>s.Stage).Select(g=>{
            int i=selector%g.Count();selector/=g.Count();return g.ElementAt(i);
        }).ToArray();
    }
    if(path.Id==69926)steps=steps.Where(x=>x.Stage!=4 || x.Actor.Npc==new[]{2012100,2012097,2012098,2012099}[order%4]).ToArray();
    foreach(int seq in new[]{1,2}){
        int first=Array.FindIndex(steps,s=>s.Stage==seq);
        int len=steps.Count(s=>s.Stage==seq);
        int permutation=order;
        for(int j=len;j>1;j--){
            int index=first+permutation%j;permutation/=j;
            (steps[first+j-1],steps[index])=(steps[index],steps[first+j-1]);
        }
    }
    path=path with {Steps=steps};
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.OrbitObjectObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"orbitobject-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachOrbitObject((x,s)=>trace);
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
        var (id,qty)=path.Id switch {69926=>(2003228,1),_=>(0,0)};
        bool trade=end && id!=0;

        host=new(k,stage,null,null,null);
        var answers=s.Menu.Select(width=>{int a=answer%width+1;answer/=width;return a;}).ToArray();
        int? menu=answers.Length==0?null:answers[0],choice=end?pick:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        bool alt=path.Id==69971 && obj || path.Id==69926 && stage==4;
        var good=new R.OrbitObjectObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?(obj?count:0):null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            trade?id:null,trade?qty:null,trade?true:null,trade?qty:null,answers,alt?s.Actor.Level:null,alt?true:null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.OrbitObjectObservation bad){
                trace=bad;
                No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,choice,true));
            }
            Reject(good with {Answers=[..answers,1]});
            for(int a=0;a<answers.Length;a++){
                int[] wrong=answers.ToArray();wrong[a]=s.Menu[a]+1;
                Reject(good with {Answers=wrong});
            }
            if(alt){Reject(good with {Goal=null});Reject(good with {GoalConfirmed=false});Reject(good with {Goal=s.Actor.Level+1});}
            if(obj){
                Reject(good with {Used=false});Reject(good with {Instance=null});Reject(good with {Instance=s.Actor.Level+1});
                Reject(good with {Counter=count+1});
            }
            if(good.Active==true)Reject(good with {Active=null});
            if(trade){
                Reject(good with {TradeItem=1});Reject(good with {Given=0});Reject(good with {Transferred=null});
            }
            if(trade){
                Reject(good with {Held=null});Reject(good with {Held=qty-1});Reject(good with {Given=qty+1});
            }
            if(missing!=0){Reject(good);return;}
            trace=good;
            No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[888]},good with {Counter=count+11},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};No(svc.OrbitObjectVisit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};No(svc.OrbitObjectVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.OrbitObjectVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.OrbitObjectVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.OrbitObjectVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,choice,true));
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
    int combinations=p.Steps.SelectMany(s=>s.Menu).Aggregate(1,(n,width)=>n*width);
    int orders=p.Id switch {69971=>81,69926=>24,69928=>2,_=>1};
    for(int a=0;a<Math.Max(combinations,orders);a++)
        Replay(p,-1,a%combinations,a%orders);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,routes=paths.Length}));
