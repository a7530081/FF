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
Operation Op()=>new($"mountainpass-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.MountainPassPath[]>(File.ReadAllText("mountainpass.json"))!;
int serial=0,moves=0,menus=0,gates=0;
void Replay(R.MountainPassPath path,int? answer){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.Crossing? crossing=null;
    R.MountainPassObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"mountainpass-{serial}.json"));
        svc.AttachCrossing(_=>crossing);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachMountainPass((x,s)=>trace);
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
        bool end=stage==255,guard=s.HasBranch && !s.Arrival && !end;
        host=new(k,stage,null,null,null);
        int? menu=s.Menu?answer:null,choice=end?-1:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].HasBranch?0:null,true,true,true,false);
        var good=new R.MountainPassObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,guard?false:null,s.Gate?true:null,menu,choice,end?true:null,end?true:null,stage==4?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            No(svc.MountainPassVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=3},good with {Flag=true},good with {Yes=false},
                good with {Found=false},good with {Answer=4},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                No(svc.MountainPassVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=0};No(svc.MountainPassVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Fixed.Length};No(svc.MountainPassVisit(Op(),k,stage,v,menu,path.Fixed.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.MountainPassVisit(Op(),k,stage,bad,menu,choice,true));
            if(stage==4){
                No(svc.MountainPassVisit(Op(),k,stage,v,menu,choice,true));
                var pass=new R.Crossing(k,4,816,true,true,1151,true,1,1);
                foreach(var x in new[]{pass with {Key=k with {Attempt=99}},pass with {Stage=3},pass with {Area=817},
                  pass with {Returned=false},pass with {Passed=null},pass with {Status=0},pass with {ActiveThroughout=false},
                  pass with {BH=0},pass with {AL=0}}){
                    crossing=x;
                    No(svc.MountainPassVisit(Op(),k,stage,v,menu,choice,true));
                }
                crossing=pass;
            }
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.MountainPassVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage} {ok.Reason}");
            if(end)paid++;
            if(s.Arrival)moves++;
            if(s.Menu)menus++;
            if(s.Gate)gates++;
        }
        using(var svc=Open()){
            Check(svc.MountainPassVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.MountainPassVisit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            for(int j=0;j<path.Fixed.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Fixed[j]);
                Check(slots.All(a=>!a.Hq) && slots.Sum(a=>a.Quantity)==(end?1:0),"choice");
            }
        }
    }
}
foreach(var flag in new[]{true,false}){
    Check(R.PassRange(816,4,7955774,flag,null,null,null,true)==(flag?false:(bool?)null),"mount");
    foreach(var zone in new[]{7955818,7955819,7955821}){
        Check(R.PassRange(816,4,zone,null,null,null,flag,true)==!flag,"status");
        Check(R.PassRange(816,4,zone,null,null,null,flag)==null,"disabled");
        Check(R.PassRange(816,3,zone,null,null,null,flag,true)==null,"sequence");
    }
    foreach(var other in new[]{true,false})foreach(var zone in new[]{7955793,7955811,7955815})
        Check(R.PassRange(816,4,zone,null,flag,other,null,true)==(flag&&!other),"flags");
}
foreach(var zone in new[]{7955843,7955844,7955778,7959768})
    Check(R.PassRange(816,4,zone,false,true,false,true,true)==null,"delegate");
foreach(var p in paths){
    if(p.Steps.Any(x=>x.Menu)){for(int a=1;a<=p.Steps.Single(x=>x.Menu).Choices;a++)Replay(p,a);}
    else Replay(p,null);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,moves,menus,gates}));
