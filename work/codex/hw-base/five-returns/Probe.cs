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
Operation Op()=>new($"summit-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.SummitPath[]>(File.ReadAllText("summit.json"))!;
int serial=0,moves=0,menus=0,gates=0;
void Replay(R.SummitPath path,int pick,int? answer,int mask){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.SummitObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"summit-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachSummit((x,s)=>trace);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior,60);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=s.HasBranch && !s.Arrival && !end;
        host=new(k,stage,null,null,null);
        int? menu=s.Menu?answer:null,choice=end?pick:null;
        int[] past=[],args=[];
        if(s.Menu){
            past=new[]{65580,66849,66695}.Where((_,bit)=>(mask&(1<<bit))!=0).ToArray();
            args=[new[]{0,3,2,3,1,3,2,3}[mask]];
        }else if(k.Quest==67882 && stage==1){
            past=new[]{65580,66850}.Where((_,bit)=>(mask&(1<<bit))!=0).ToArray();
            args=[mask%2,mask/2];
        }
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].HasBranch?0:null,true,true,true,false);
        var good=new R.SummitObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,guard?false:null,s.Gate?true:null,menu,choice,end?true:null,end?true:null,past,args);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            No(svc.SummitVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=3},good with {Flag=true},good with {Yes=false},
                good with {History=[99999]},good with {Parameters=[33]},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                No(svc.SummitVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=0};No(svc.SummitVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.SummitVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.SummitVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.SummitVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage} {ok.Reason}");
            if(end)paid++;
            if(s.Arrival)moves++;
            if(s.Menu)menus++;
            if(s.Gate)gates++;
        }
        using(var svc=Open()){
            Check(svc.SummitVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.SummitVisit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j]);
                Check(slots.All(a=>!a.Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?1:0),"choice");
            }
        }
    }
}
foreach(var p in paths){
    if(p.Id==67692){for(int i=0;i<4;i++)Replay(p,i,null,0);}
    else if(p.Id==67879){for(int i=0;i<8;i++)for(int j=1;j<=3;j++)Replay(p,-1,j,i);}
    else if(p.Id==67882){for(int i=0;i<4;i++)Replay(p,-1,null,i);}
    else Replay(p,-1,null,0);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,moves,menus,gates}));
