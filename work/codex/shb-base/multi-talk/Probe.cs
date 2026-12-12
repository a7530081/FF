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
Operation Op()=>new($"firstlighttalk-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.FirstLightTalkPath[]>(File.ReadAllText("firstlighttalk.json"))!;
var permutations=new HashSet<string>();
int serial=0,orders=0;
void Replay(R.FirstLightTalkPath path,int pick,int order,int answer){
    if(path.Id==69300){
    int group=2;
    orders++;
    var middle=path.Steps.Where(s=>s.Stage==group).ToList();
    for(int j=middle.Count;j>1;j--){
        int a=order%j;order/=j;
        (middle[a],middle[j-1])=(middle[j-1],middle[a]);
    }
    Check(permutations.Add(string.Join(",",middle.Select(x=>x.Actor.Npc))),"duplicate order");
    path=path with {Steps=[..path.Steps.Take(group),..middle,path.Steps[^1]]};
    }
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.FirstLightTalkObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"firstlighttalk-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachFirstLightTalk((x,s)=>trace);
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

        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.FirstLightTalkObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?(path.Id==69300 && stage==2?i-2:0):null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            path.Id==68828 && stage==2?1+answer%2:null,path.Id==68828 && stage!=0?2002543:null,
            path.Id==68828 && stage!=0?1:null,path.Id==69151 && end?true:null,path.Id==69172 && stage==2?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;

            if(path.Id==68828 && stage!=0){
                foreach(var bad in new[]{good with {BH=null},good with {BH=256},good with {Item=1},good with {FollowUp=3}}){
                    trace=bad;No(svc.FirstLightTalkVisit(Op(),k,stage,v,menu,choice,true));
                }
                trace=good;
            }
            if(good.LocationActive==true || good.PuzzleSolved==true || good.FollowUp!=null){
                trace=good with {LocationActive=null,PuzzleSolved=null,FollowUp=null};
                No(svc.FirstLightTalkVisit(Op(),k,stage,v,menu,choice,true));trace=good;
            }
            if(path.Id==69300 && stage==2){
                trace=good with {Counter=(i-1)%4};
                No(svc.FirstLightTalkVisit(Op(),k,stage,v,menu,choice,true));
                trace=good;
            }
            No(svc.FirstLightTalkVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {Counter=5},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.FirstLightTalkVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};No(svc.FirstLightTalkVisit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};No(svc.FirstLightTalkVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.FirstLightTalkVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.FirstLightTalkVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.FirstLightTalkVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.FirstLightTalkVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.FirstLightTalkVisit(Op(),k,stage,v,menu,choice,true));
            if(path.Id==69300 && stage==2 && i<6){
                trace=good with {Counter=i-1};
                No(svc.FirstLightTalkVisit(Op(),k,stage,v,menu,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            foreach(int item in path.Fixed){
                var slots=inv.Slots.Where(a=>a.ItemId==item);
                Check(slots.All(a=>!a.Hq) && slots.Sum(a=>a.Quantity)==(end?(1):0),"fixed");
            }
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
}
foreach(var p in paths.OrderBy(x=>x.Id==69300)){
    if(p.Id==69300){for(int j=0;j<120;j++)Replay(p,j%4,j,(j/4)%2);continue;}
      for(int a=0;a<(p.Id==68828?2:1)*p.Steps.Aggregate(1,(n,s)=>n*Math.Max(1,s.Menu));a++)
        if(p.Options.Length==0)Replay(p,-1,0,a);
        else for(int i=0;i<p.Options.Length;i++)Replay(p,i,0,a);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,orders}));
