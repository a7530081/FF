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
Operation Op()=>new($"ishgardvisits-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.IshgardVisitsPath[]>(File.ReadAllText("ishgardvisits.json"))!;
int serial=0,partial=0;
void Replay(R.IshgardVisitsPath path,int pick,int order){
    var middle=path.Steps.Where(s=>s.Stage==1).ToList();
    for(int j=middle.Count;j>1;j--){
        int a=order%j;order/=j;
        (middle[a],middle[j-1])=(middle[j-1],middle[a]);
    }
    path=path with {Steps=[path.Steps[0],..middle,path.Steps[^1]]};
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.IshgardTrade? trade=null;
    R.IshgardVisitsObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"ishgardvisits-{serial}.json"));
        svc.AttachIshgardTrade(_=>trade);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachIshgardVisits((x,s)=>trace);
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
        bool end=stage==255,guard=!end && s.Has;
        bool dual=stage==1 && path.Id==67189,group=stage==1 && path.Id==67770;
        int Seen(int npc)=>path.Steps.Take(i).Count(x=>x.Stage==1 && x.Actor.Npc==npc);
        host=new(k,stage,null,null,null);
        int? menu=null,choice=end?pick:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.IshgardVisitsObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?(dual?Seen(1000692):0):null,dual?Seen(1000691):null,group?i-1:null,guard?false:null,menu,choice,end?true:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            if(end && k.Quest==67189){
                var confirmed=new R.IshgardTrade(k,s.Actor.Npc,[2001798,2001799],[1,1],true,false);
                foreach(var x in new R.IshgardTrade?[]{null,confirmed with {Items=[2001798]},confirmed with {Counts=[1,0]},
                    confirmed with {Key=k with {Attempt=99}},confirmed with {Receiver=0},confirmed with {Cancelled=true},confirmed with {Committed=null}}){
                    trade=x;
                    var deniedTrade=svc.IshgardVisitsVisit(Op(),k,stage,v,menu,choice,true);
                    No(deniedTrade);Check(deniedTrade.Reason=="missing-trade","trade gate");
                }
                trade=confirmed;
            }
            No(svc.IshgardVisitsVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=3},good with {AH=3},good with {BH=3},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                No(svc.IshgardVisitsVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=2};No(svc.IshgardVisitsVisit(Op(),k,stage,v,2,choice,true));
            trace=good with {Answer=0};No(svc.IshgardVisitsVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.IshgardVisitsVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.IshgardVisitsVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.IshgardVisitsVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage} {ok.Reason}");
            if(end)paid++;
            if(stage==1 && path.Steps[i+1].Stage==1)partial++;

        }
        using(var svc=Open()){
            Check(svc.IshgardVisitsVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.IshgardVisitsVisit(Op(),k,stage,v,menu,choice,true));
            if(stage==1 && path.Steps[i+1].Stage==1){
                trace=dual?good with {AL=s.Actor.Npc==1000692?1:0,BH=s.Actor.Npc==1000691?1:0}:good with {AH=i};
                No(svc.IshgardVisitsVisit(Op(),k,stage,v,menu,choice,true));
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
    for(int order=0;order<(p.Id==67189?2:p.Id==67770?6:1);order++)
        if(p.Options.Length==0)Replay(p,-1,order);
        else for(int i=0;i<p.Options.Length;i++)Replay(p,i,order);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,partial}));
