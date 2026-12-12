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
var items=ItemCatalog.Load("reward-catalog.json");
var baseline=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"northerntalk-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.NorthernTalkPath[]>(File.ReadAllText("northerntalk.json"))!;
int serial=0,battles=0;
void Replay(R.NorthernTalkPath path,int pick,int order,int answer,int? only=null,bool incomplete=false){
    if(path.Id==67198){
    var middle=path.Steps.Where(s=>s.Stage==2).ToList();
    for(int j=middle.Count;j>1;j--){
        int a=order%j;order/=j;
        (middle[a],middle[j-1])=(middle[j-1],middle[a]);
    }
    path=path with {Steps=[path.Steps[0],path.Steps[1],..middle,path.Steps[^2],path.Steps[^1]]};
    }
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.NorthernTrade? trade=null;
    R.NorthernBattle? battle=null;
    R.NorthernTalkObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"northerntalk-{serial}.json"));
        svc.AttachNorthernTrade(_=>trade);
        svc.AttachNorthernResult(_=>battle);
        svc.AttachItems(incomplete?baseline:items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachNorthernTalk((x,s)=>trace);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),only.HasValue?[only.Value]:path.Prior,path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=!end && s.Has;

        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:answer,choice=end?pick:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.NorthernTalkObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            if(only.HasValue || incomplete){
                No(svc.NorthernTalkVisit(Op(),k,stage,v,menu,choice,true));
                return;
            }
            if(s.Menu>0){
                trace=good with {Answer=s.Menu};
                No(svc.NorthernTalkVisit(Op(),k,stage,v,s.Menu,choice,true));
                trace=good;
            }
            if(stage==255 && path.Id==67529){
                var correct=new R.NorthernTrade(k,s.Actor.Npc,2001591,1,true,false);
                foreach(var bad in new R.NorthernTrade?[]{null,correct with {Count=0},correct with {Item=1},correct with {Receiver=99},correct with {Cancelled=true},correct with {Done=null},correct with {Key=k with {Attempt=999}}}){
                    trade=bad;
                    var refused=svc.NorthernTalkVisit(Op(),k,stage,v,menu,choice,true);
                    No(refused);Check(refused.Reason=="missing-trade","trade");
                }
                trade=correct;
            }
            if((path.Id,stage) is (67133,3) or (67142,1)){
                var result=new R.NorthernBattle(k,stage,path.Id==67133?105:108,true,true,true,false);
                foreach(var wrong in new R.NorthernBattle?[]{null,result with {Key=k with {Attempt=99}},
                    result with {Stage=0},result with {Battle=193},result with {Entered=false},
                    result with {Won=false},result with {Won=null},result with {Returned=false},result with {Cancelled=true}}){
                    battle=wrong;
                    var deniedResult=svc.NorthernTalkVisit(Op(),k,stage,v,menu,choice,true);
                    No(deniedResult);Check(deniedResult.Reason=="unconfirmed-battle","battle gate");
                }
                battle=result;battles++;
            }
            No(svc.NorthernTalkVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=4},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                No(svc.NorthernTalkVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=4};No(svc.NorthernTalkVisit(Op(),k,stage,v,4,choice,true));
            trace=good with {Answer=0};No(svc.NorthernTalkVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.NorthernTalkVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.NorthernTalkVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.NorthernTalkVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage} {ok.Reason}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.NorthernTalkVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.NorthernTalkVisit(Op(),k,stage,v,menu,choice,true));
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
    if(p.Id==67776)Replay(p,0,0,1,null,true);
    if(p.Id==67133)foreach(int id in p.Prior)Replay(p,-1,0,1,id);
    for(int order=0;order<(p.Id==67198?6:1);order++)
      for(int a=1;a<=Math.Max(1,p.Steps.Max(x=>x.Menu)-1);a++)
        if(p.Options.Length==0)Replay(p,-1,order,a);
        else for(int i=0;i<p.Options.Length;i++)Replay(p,i,order,a);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,battles}));
