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
Operation Op()=>new($"effects69987-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.Effects69987Path[]>(File.ReadAllText("effects69987.json"))!;
var permutations=new HashSet<string>();
int crossed=0,expiredCount=0,reused=0;
int serial=0,orders=0,confirmed=0;
void Replay(R.Effects69987Path path,int pick,int order,int answer){
    if(path.Id==69987){
    int group=4;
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
    R.Effects69987Observation? trace=null;
    R.Effects69987Receipt? proof=null,prior=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"effects69987-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachEffects69987((x,s)=>trace);
        svc.AttachEffects69987Receipt((x,s)=>proof);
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
        var good=new R.Effects69987Observation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            path.Id==69987 && stage==4?(s.Actor.Npc==1039823?"EFFECT0":"EFFECT1"):null,
            path.Id==69987 && stage==4?true:null,stage==4?serial*100+i:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;

            if(good.Effect!=null){
                foreach(var bad in new[]{good with {EffectActive=false},good with {EffectActive=null},
                    good with {Effect=good.Effect=="EFFECT0"?"EFFECT1":"EFFECT0"}}){
                    trace=bad;No(svc.Effects69987Visit(Op(),k,stage,v,menu,choice,true));
                }
                trace=good;
            }
            if(stage==4){
                bool alis=s.Actor.Npc==1039823;
                int bh=i==5 && !alis?1:0,al=i==5 && alis?1:0;
                var scene=alis?17:18;
                var actual=new R.Effects69987Receipt(k,4,s.Actor,serial*100+i,alis?"EFFECT0":"EFFECT1",false,true,true,
                    alis?1:2,false,scene,alis?2706:2707,true,true,alis?"PLANDEF_FWINDEX_U8_1_ALIS_CHECKED":"PLANDEF_FWINDEX_U8_1_ALPH_CHECKED",
                    1,true,true,bh,al,alis?1:bh,alis?al:1,false);
                var other=alis?s.Actor with {Npc=1041252,Level=9061723,Slot=16}:s.Actor with {Npc=1041255,Level=9061726,Slot=20};
                foreach(var bad in new R.Effects69987Receipt?[]{null,prior,actual with {Key=k with {Attempt=99}},
                    actual with {Stage=3},actual with {Actor=other},actual with {EventId=999},actual with {Symbol="60"},
                    actual with {Mode=true},actual with {Mode=null},actual with {Active=false},actual with {Visible=null},
                    actual with {Bit=alis?2:1},actual with {BeforeFlag=true},actual with {Scene=alis?20:24},
                    actual with {Scene=alis?18:17},actual with {Film=alis?2707:2706},actual with {Dispatched=false},
                    actual with {Ended=null},actual with {Write="UI8AL"},actual with {Value=0},
                    actual with {SyncedAfterWrite=null},actual with {AfterFlag=false},actual with {Cancelled=true},
                    actual with {AfterAL=0,AfterBH=0}}){
                    proof=bad;
                    var failure=svc.Effects69987Visit(Op(),k,stage,v,menu,choice,true);
                    No(failure);Check(failure.Reason=="unconfirmed-effects","effect gate");
                }
                proof=alis?actual with {BeforeAL=1-al,AfterAL=1-al}:actual with {BeforeBH=1-bh,AfterBH=1-bh};
                var stale=svc.Effects69987Visit(Op(),k,stage,v,menu,choice,true);
                No(stale);Check(stale.Reason=="stale-effects","stale snapshot");
                proof=actual;
                int reads=0;
                svc.AttachEffects69987Receipt((x,y)=>++reads==1?actual:null);
                var expired=svc.Effects69987Visit(Op(),k,stage,v,menu,choice,true);
                No(expired);Check(expired.Reason=="expired-effect","changed before mutation");expiredCount++;
                svc.AttachEffects69987Receipt((x,y)=>proof);
                if(prior!=null){
                    trace=good with {EventId=prior.EventId};proof=actual with {EventId=prior.EventId};
                    var mixed=svc.Effects69987Visit(Op(),k,stage,v,menu,choice,true);
                    No(mixed);Check(mixed.Reason=="mixed-effect-pair","reused event");reused++;
                    var next=k with {Attempt=serial+100};
                    host=new(next,stage,null,null,null);
                    proof=actual with {Key=next};trace=good with {Key=next};
                    var cross=svc.Effects69987Visit(Op(),next,stage,new R.SceneVisit(next,s.Actor,
                        new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),path.Steps[0].Has?0:null,true,true,true,false),menu,choice,true);
                    No(cross);Check(cross.Reason=="mixed-effect-pair","changed attempt "+cross.Reason);crossed++;
                    host=new(k,stage,null,null,null);
                }
                proof=actual;prior=actual;
                trace=good with {Actor=other};
                No(svc.Effects69987Visit(Op(),k,stage,v with {Target=other},menu,choice,true));
                trace=good;
            }
            No(svc.Effects69987Visit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {Counter=5},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.Effects69987Visit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};No(svc.Effects69987Visit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};No(svc.Effects69987Visit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.Effects69987Visit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.Effects69987Visit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.Effects69987Visit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;if(stage==4)confirmed++;


        }
        using(var svc=Open()){
            Check(svc.Effects69987Visit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.Effects69987Visit(Op(),k,stage,v,menu,choice,true));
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
for(int j=0;j<2;j++)Replay(paths.Single(),-1,j,0);
Console.WriteLine(JsonSerializer.Serialize(new{crossed,expiredCount,reused,checks,denied,paid,orders,confirmed}));
