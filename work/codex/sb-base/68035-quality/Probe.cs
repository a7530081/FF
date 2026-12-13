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
Operation Op()=>new($"easterntalk-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.EasternTalkPath[]>(File.ReadAllText("easterntalk.json"))!;
bool hq=false;
int serial=0,orders=0;
void Replay(R.EasternTalkPath path,int pick,int order,int answer,int? only=null){
    if(path.Id==68035){
    orders++;
    var middle=path.Steps.Where(s=>s.Stage==2).ToList();
    for(int j=middle.Count;j>1;j--){
        int a=order%j;order/=j;
        (middle[a],middle[j-1])=(middle[j-1],middle[a]);
    }
    path=path with {Steps=[path.Steps[0],path.Steps[1],..middle,path.Steps[^1]]};
    }
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    FixedQualityReview.Observation? quality=null;
    R.EasternTalkObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"easterntalk-{serial}.json"));
        svc.AttachEasternQuality(_=>quality);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachEasternTalk((x,s)=>trace);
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
        var good=new R.EasternTalkObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?(path.Id==68035 && stage==2?i-2:0):null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            if(only.HasValue){
                No(svc.EasternTalkVisit(Op(),k,stage,v,menu,choice,true));
                return;
            }
            if(path.Id==68035 && stage==2){
                trace=good with {AL=(i-1)%4};
                No(svc.EasternTalkVisit(Op(),k,stage,v,menu,choice,true));
                trace=good;
            }
            No(svc.EasternTalkVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=k.Attempt+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=4},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                No(svc.EasternTalkVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};No(svc.EasternTalkVisit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};No(svc.EasternTalkVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.EasternTalkVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.EasternTalkVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            if(end && path.Id==68035){
                var key=new FixedQualityReview.Context(path.Id,k.Attempt,k.Actor,op.Id,-1);
                var sample=new FixedQualityReview.Observation(key,true,false,true,[new(19815,2,hq?2:3,1,hq?2:1)]);
                foreach(var bad in new FixedQualityReview.Observation?[]{null,sample with {Changes=[]},sample with {Key=key with {Choice=0}},
                        sample with {Changes=[new(19815,2,3,1,2)]},sample with {Settled=false},sample with {Key=key with {Actor="other"}}}){
                    quality=bad;
                    var refused=svc.EasternTalkVisit(op,k,stage,v,menu,choice,true);
                    No(refused);Check(refused.Reason=="missing-fixed-quality","quality gate");
                }
                int reads=0;var extra=Op();
                svc.AttachEasternQuality(_=>++reads==1?sample with {Key=key with {Operation=extra.Id}}:null);
                var expired=svc.EasternTalkVisit(extra,k,stage,v,menu,choice,true);
                No(expired);Check(expired.Reason=="expired-quality","stale proof");
                quality=sample;svc.AttachEasternQuality(_=>quality);
            }
            var ok=svc.EasternTalkVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.EasternTalkVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.EasternTalkVisit(Op(),k,stage,v,menu,choice,true));
            if(path.Id==68035 && stage==2 && i<5){
                trace=good with {AL=i-1};
                No(svc.EasternTalkVisit(Op(),k,stage,v,menu,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            foreach(int item in path.Fixed){
                var slots=inv.Slots.Where(a=>a.ItemId==item);
                Check(slots.All(a=>a.Hq==hq) && slots.Sum(a=>a.Quantity)==(end?(path.Id==68002?3:1):0),"fixed");
            }
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
}
foreach(var p in paths)foreach(var quality in p.Id==68035?new[]{false,true}:new[]{false}){
    hq=quality;
    if(p.Id==67993)foreach(int id in p.Prior)Replay(p,-1,0,1,id);
    for(int order=0;order<(p.Id==68035?24:1);order++)
      for(int a=1;a<=Math.Max(1,p.Steps.Max(x=>x.Menu));a++)
        if(p.Options.Length==0)Replay(p,-1,order,a);
        else for(int i=0;i<p.Options.Length;i++)Replay(p,i,order,a);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,orders}));
