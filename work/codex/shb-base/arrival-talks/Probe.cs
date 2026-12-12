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
Operation Op()=>new($"crystarrival-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.CrystRoute[]>(File.ReadAllText("crystarrival.json"))!;
int arrivals=0,declined=0,serial=0;
var seenFlags=new HashSet<int>();
foreach(var path in paths)
for(int flags=0;flags<(path.Id==69182?4:1);flags++)
for(int answer=1;answer<=(path.Id==69182?2:1);answer++)Replay(path,flags,answer);
void Replay(R.CrystRoute path,int flags,int answer){
    for(int attempt=0;;attempt++){
        var prior=(checks,denied,paid,arrivals,declined);
        try{SingleRun(path,flags,answer);return;}
        catch(IOException ex) when(attempt<2 && OperatingSystem.IsWindows() &&
            (ex.HResult & 65535)==1175 && ex.StackTrace?.Contains("WriteEnvelope")==true){
            (checks,denied,paid,arrivals,declined)=prior;retries++;System.Threading.Thread.Sleep(150);
        }
    }
}
void SingleRun(R.CrystRoute path,int flags,int answer){
    bool search=path.Id==69178;
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.CrystObservation? trace=null;
    R.CrystArrival? current=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"crystarrival-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachCrystArrival((x,s)=>trace,x=>current);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior,path.Level,flags);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guarded=search?!end:stage==3;
        bool arrival=stage==(search?2:1),following=stage==(search?255:2);
        host=new(k,stage,null,null,null);
        var op=Op();
        if(arrival)current=new(k,stage,s.Actor,search?814:813,search?814:819,700+serial,op.Id,true);
        if(!arrival && !following)current=null;
        int[] film=!arrival || search?[]:flags switch {0=>[0,0],2=>[0,1],_=>[1,0]};
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),[],[],s.Movies),search?0:null,true,true,true,false);
        var good=new R.CrystObservation(k,stage,s.Actor,true,true,false,s.Scenes,film,guarded?0:null,guarded?false:null,
            stage is 0 or 255?null:1,current,search && arrival?true:null,!search && arrival?true:null,
            !search && following?answer:null,end?true:null,end?true:null);
        using(var svc=Open()){
            void Reject(R.CrystObservation bad){
                trace=bad;No(svc.CrystArrivalVisit(op,k,stage,v,true));
            }
            trace=good;No(svc.CrystArrivalVisit(op,k,stage,v));
            foreach(var wrong in new[]{good with {Key=k with {Attempt=100}},good with {Stage=99},
                good with {Actor=s.Actor with {Slot=99}},good with {Active=null},good with {Success=false},
                good with {Cancelled=true},good with {Flag=true},good with {AL=1},good with {AfterAL=0},
                good with {Answer=0},good with {Answer=3},good with {Reward=false},good with {Completed=false},good with {Scenes=[99]}})
                Reject(wrong);
            if(current is {} live){
                Reject(good with {Arrival=null});
                Reject(good with {Arrival=live with {Instance=live.Instance+1}});
                current=null;Reject(good);
                foreach(var bad in new[]{live with {Key=k with {Attempt=99}},live with {To=813},live with {From=819},
                    live with {Instance=0},live with {Confirmed=null},live with {Target=live.Target with {Level=search?7949562:7936302}},
                    live with {Event="missing"}}){
                    current=bad;Reject(good with {Arrival=bad});
                }
                if(following){
                    current=live with {Instance=live.Instance+1};Reject(good with {Arrival=current});
                }
                current=live;
            }
            if(arrival && !search){
                Reject(good with {Yes=false});Reject(good with {Yes=null});
                Reject(good with {Yes=false,Cancelled=true,Success=false});
                declined++;
                foreach(int[] other in new int[][]{[],[1,1],[0,0],[1,0],[0,1]}){
                    if(!film.SequenceEqual(other))Reject(good with {Args=other});
                }
                seenFlags.Add(flags);
            }
            if(arrival && search){
                Reject(good with {Found=false});Reject(good with {Found=null});Reject(good with {Scenes=[11]});
                foreach(var marker in new[]{new R.SceneActor(2010714,8043471,814,7),s.Actor with {Level=7943586}}){
                    trace=good with {Actor=marker};
                    No(svc.CrystArrivalVisit(op,k,stage,v with {Target=marker},true));
                }
            }
            if(end && search)Reject(good with {Scenes=[13]});
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Level=0}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Movies=[2048]}}})
                No(svc.CrystArrivalVisit(op,k,stage,bad,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var result=svc.CrystArrivalVisit(op,k,stage,v,true);
            Check(result.Accepted && (end?result.Cleared && result.Reward?.Gil==path.Gil:result.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{flags}/{stage} {result.Reason} next {result.Entry?.Seq}");
            if(end)paid++;
            if(arrival)arrivals++;
        }
        using(var svc=Open()){
            if(current is {} live){
                current=live with {Instance=live.Instance+1};
                No(svc.CrystArrivalVisit(op,k,stage,v,true));
                current=live;
            }
            Check(svc.CrystArrivalVisit(op,k,stage,v,true).Accepted,"retry");
            No(svc.CrystArrivalVisit(Op(),k,stage,v,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance+(end?path.Gil:0),"gil");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,retries,denied,paid,arrivals,declined,filmBranches=seenFlags.Count,routes=paths.Length}));
