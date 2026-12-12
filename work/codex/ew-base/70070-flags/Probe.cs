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
int retries=0;
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"moon70070-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.Moon70070Path[]>(File.ReadAllText("moon70070.json"))!;
var combinations=new HashSet<(int,int)>();
int serial=0,failedRewards=0,flagConflicts=0;
void Replay(R.Moon70070Path path,int pick,int first,int second){
    for(int attempt=0;;attempt++){
        var prior=(checks,denied,paid,failedRewards,flagConflicts);
        try{SingleRun(path,pick,first,second);return;}
        catch(IOException ex) when(attempt<2 && OperatingSystem.IsWindows() &&
            (ex.HResult & 65535)==1175 && ex.StackTrace?.Contains("WriteEnvelope")==true){
            (checks,denied,paid,failedRewards,flagConflicts)=prior;
            retries++;
            System.Threading.Thread.Sleep(150);
        }
    }
}
void SingleRun(R.Moon70070Path path,int pick,int first,int second){
    int answer=0;
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.Moon70070Observation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"moon70070-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachMoon70070((x,s)=>trace);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior.Single(),path.Level,first,second);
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
        var good=new R.Moon70070Observation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            end?new(16,2823,true,first,second,true,true,12,true):null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.Moon70070Observation bad){
                trace=bad;
                No(svc.Moon70070Visit(Op(),k,stage,v,menu,choice,true));
            }
            if(end){
                var proof=good.Evidence!;
                foreach(var invalid in new[]{proof with {Scene=15},proof with {Film=2822},proof with {LeadingNil=null},
                    proof with {Flag67930=null},proof with {Flag69165=null},proof with {Flag67930=2},proof with {Flag69165=-1},
                    proof with {ObjectActive=null},proof with {ObjectUsed=false},proof with {EventAction=0},proof with {WaitSucceeded=null}})
                    Reject(good with {Evidence=invalid});
                Reject(good with {Evidence=null});
                foreach(var mismatch in new[]{proof with {Flag67930=1-first},proof with {Flag69165=1-second}}){
                    trace=good with {Evidence=mismatch};
                    var refused=svc.Moon70070Visit(Op(),k,stage,v,menu,choice,true);
                    No(refused);Check(refused.Reason=="wrong-film-flags","wrong rejection");flagConflicts++;
                }
                Reject(good with {Reward=false,Completed=null});failedRewards++;
                Reject(good with {Reward=null});Reject(good with {Completed=null});
                var wrong=s.Actor with {Npc=1039632};
                trace=good with {Actor=wrong};
                No(svc.Moon70070Visit(Op(),k,stage,v with {Target=wrong},menu,choice,true));
                var inv0=svc.GetInventorySnapshot(Op());
                Check(inv0.Gil==balance && !inv0.Slots.Any(a=>path.Options.Any(o=>o.Id==a.ItemId)),"early reward");
            }else Reject(good with {Evidence=new(16,2823,true,first,second,true,true,12,true)});
            trace=good;
            No(svc.Moon70070Visit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {Counter=5},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.Moon70070Visit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};No(svc.Moon70070Visit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};No(svc.Moon70070Visit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.Moon70070Visit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.Moon70070Visit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.Moon70070Visit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.Moon70070Visit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.Moon70070Visit(Op(),k,stage,v,menu,choice,true));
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
var plan=paths.Single();
for(int first=0;first<=1;first++)
    for(int second=0;second<=1;second++){
        for(int pick=0;pick<plan.Options.Length;pick++)Replay(plan,pick,first,second);
        combinations.Add((first,second));
    }
Console.WriteLine(JsonSerializer.Serialize(new{checks,retries,denied,paid,combinations=combinations.Count,failedRewards,flagConflicts,routes=paths.Length}));
