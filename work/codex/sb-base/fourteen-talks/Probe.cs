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
Operation Op()=>new($"easternvisits-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.EasternVisitsPath[]>(File.ReadAllText("easternvisits.json"))!;
int serial=0,partial=0;
void Replay(R.EasternVisitsPath path,int pick,int order,int answer){
    var middle=path.Steps.Where(s=>s.Stage==1).ToList();
    for(int j=middle.Count;j>1;j--){
        int a=order%j;order/=j;
        (middle[a],middle[j-1])=(middle[j-1],middle[a]);
    }
    path=path with {Steps=[path.Steps[0],..middle,path.Steps[^1]]};
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.EasternTrade? trade=null;
    R.EasternVisitsObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"easternvisits-{serial}.json"));
        svc.AttachEasternTrade(_=>trade);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachEasternVisits((x,s)=>trace);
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
        bool group=stage==1 && k.Quest==68171;
        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:answer,choice=end?pick:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.EasternVisitsObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?(group?i-1:0):null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            if(end && k.Quest==68020){
                var alt=new R.SceneActor(1021614,6873400,613,6);
                trace=good with {Actor=alt};
                No(svc.EasternVisitsVisit(Op(),k,stage,v with {Target=alt},menu,choice,true));
                trace=good;
            }
            if(end && k.Quest==68171){
                var confirmed=new R.EasternTrade(k,s.Actor.Npc,[2002076],[1],true,false);
                foreach(var x in new R.EasternTrade?[]{null,confirmed with {Items=[]},confirmed with {Counts=[0]},
                    confirmed with {Key=k with {Attempt=99}},confirmed with {Receiver=0},confirmed with {Cancelled=true},confirmed with {Committed=null}}){
                    trade=x;
                    var deniedTrade=svc.EasternVisitsVisit(Op(),k,stage,v,menu,choice,true);
                    No(deniedTrade);Check(deniedTrade.Reason=="missing-trade","trade gate");
                }
                trade=confirmed;
            }
            No(svc.EasternVisitsVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=4},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                No(svc.EasternVisitsVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=4};No(svc.EasternVisitsVisit(Op(),k,stage,v,4,choice,true));
            trace=good with {Answer=0};No(svc.EasternVisitsVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.EasternVisitsVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.EasternVisitsVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.EasternVisitsVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage} {ok.Reason}");
            if(end)paid++;
            if(stage==1 && path.Steps[i+1].Stage==1)partial++;

        }
        using(var svc=Open()){
            Check(svc.EasternVisitsVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.EasternVisitsVisit(Op(),k,stage,v,menu,choice,true));
            if(stage==1 && path.Steps[i+1].Stage==1){
                trace=good with {AL=i};
                No(svc.EasternVisitsVisit(Op(),k,stage,v,menu,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            foreach(int item in path.Fixed){
                var slots=inv.Slots.Where(a=>a.ItemId==item);
                Check(slots.All(a=>!a.Hq) && slots.Sum(a=>a.Quantity)==(end?3:0),"fixed");
            }
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
}
foreach(var p in paths){
    for(int order=0;order<(p.Id==68171?24:1);order++)
      for(int a=1;a<=Math.Max(1,p.Steps.Max(x=>x.Menu));a++)
        if(p.Options.Length==0)Replay(p,-1,order,a);
        else for(int i=0;i<p.Options.Length;i++)Replay(p,i,order,a);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,partial}));
