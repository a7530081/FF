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
Operation Op()=>new($"threeinquiries-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.ThreeInquiriesPath[]>(File.ReadAllText("threeinquiries.json"))!;
int serial=0,credited=0,orders=0,retries=0;
void Replay(R.ThreeInquiriesPath path,int pick,int[] order){
    for(int attempt=0;;attempt++){
        var prior=(checks,denied,paid,credited);
        try{SingleRun(path,pick,order);return;}
        catch(IOException ex) when(attempt<2 && OperatingSystem.IsWindows() &&
            (ex.HResult & 65535)==1175 && ex.StackTrace?.Contains("WriteEnvelope")==true){
            (checks,denied,paid,credited)=prior;
            retries++;
            System.Threading.Thread.Sleep(150);
        }
    }
}
void SingleRun(R.ThreeInquiriesPath path,int pick,int[] order){
    var team=path.Steps.Where(s=>s.Stage==path.Group).ToArray();
    Check(team.Length==3 && team.Select(x=>x.Actor.Npc).Distinct().Count()==3,"three different contacts");
    var steps=path.Steps.Take(path.Group).Concat(order.Select(j=>team[j])).Append(path.Steps.Last()).ToArray();
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.ThreeInquiriesObservation? trace=null;
    R.ThreeInquiriesCredit? proof=null,last=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"threeinquiries-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachThreeInquiries((x,s)=>trace);
        svc.AttachThreeInquiriesLedger((x,s)=>proof);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior,path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<steps.Length;i++){
        var s=steps[i];
        int stage=s.Stage;
        bool end=stage==255,group=stage==path.Group,guard=!end && !group && s.Has;
        int before=i-path.Group;
        int? choice=end?pick:null;
        host=new(k,stage,null,null,null);
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),0,true,true,true,false);
        var good=new R.ThreeInquiriesObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,guard?false:null,choice,end?true:null,end?true:null,serial*100+i);
        int hint=path.Id==67772?0:before;
        var valid=group?new R.ThreeInquiriesCredit(k,stage,s.Actor,good.EventId,s.Scenes.Last(),
            path.Field,before,before+1,true,true,true,false,s.Bit,s.Hint,hint,false):null;
        var op=Op();
        trace=good;proof=valid;
        using(var svc=Open()){
            No(svc.ThreeInquiriesVisit(Op(),k,stage,v,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=999}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {EntryAL=3},good with {Flag1=true},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                No(svc.ThreeInquiriesVisit(Op(),k,stage,v,choice,true));
            }
            trace=good with {Choice=path.Options.Length};
            No(svc.ThreeInquiriesVisit(Op(),k,stage,v,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.ThreeInquiriesVisit(Op(),k,stage,bad,choice,true));
            if(valid!=null){
                var wrong=path.Field=="UI8AH"?"UI8AL":"UI8AH";
                foreach(var bad in new R.ThreeInquiriesCredit?[]{null,last,valid with {Key=k with {Attempt=999}},
                    valid with {Stage=255},valid with {Scene=999},valid with {EventId=9999},
                    valid with {Actor=s.Actor with {Slot=77}},valid with {Actor=team[(s.Bit)%3].Actor},
                    valid with {Field=wrong},valid with {After=before+2},valid with {Active=null},
                    valid with {Fresh=false},valid with {Cancelled=true},valid with {Synced=false},
                    valid with {Bit=0},valid with {Hint=null},valid with {HintBefore=3},valid with {AlreadyFlagged=true}}){
                    proof=bad;
                    var no=svc.ThreeInquiriesVisit(Op(),k,stage,v,choice,true);
                    No(no);Check(no.Reason=="unconfirmed-credit","receipt");
                }
                int other=(before+1)%3;
                proof=valid with {Before=other,After=other+1,HintBefore=path.Id==67772?0:other};
                var stale=svc.ThreeInquiriesVisit(Op(),k,stage,v,choice,true);
                No(stale);Check(stale.Reason=="stale-inquiry","stale");
                proof=valid;last=valid;
            }
            var snap=svc.GetInventorySnapshot(Op());
            Check(snap.Gil==balance && !snap.Slots.Any(a=>path.Options.Any(x=>x.Id==a.ItemId)),"early");
            var ok=svc.ThreeInquiriesVisit(op,k,stage,v,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason}");
            if(group){
                if(before<2)Check(ok.Entry!.Counters[path.Field]==before+1,"partial count");
                else Check(ok.Entry!.Seq==255,"third distinct contact");
                credited++;
            }
            if(end)paid++;
        }
        using(var svc=Open()){
            Check(svc.ThreeInquiriesVisit(op,k,stage,v,choice,true).Accepted,"retry");
            No(svc.ThreeInquiriesVisit(Op(),k,stage,v,choice,true));
            if(valid!=null && before<2){
                trace=good with {EventId=good.EventId+90};
                proof=valid with {Before=before+1,After=before+2,EventId=trace.EventId,HintBefore=path.Id==67772?0:before+1};
                No(svc.ThreeInquiriesVisit(Op(),k,stage,v,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
}
foreach(var path in paths){
    int variant=0;
    foreach(var order in new int[][]{[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]}){
        Replay(path,path.Options.Length==0?-1:variant%path.Options.Length,order);
        variant++;orders++;
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,orders,credited,retries,routes=paths.Length}));
