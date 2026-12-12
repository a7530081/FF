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
Operation Op()=>new($"repeat70207-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var path=JsonSerializer.Deserialize<R.Repeat70207Route[]>(File.ReadAllText("repeat70207.json"))!.Single();
int repeats=0,receiptRejects=0;
for(int flags=0;flags<4;flags++){
    var k=new R.RouteKey("offline","10",70207,flags+1);
    R.RouteLedger? host=null;
    R.Repeat70207Observation? trace=null;
    R.Repeat70207Ticket? ledger=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"repeat70207-{flags}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachRepeat70207((x,s)=>trace,x=>ledger);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),70206,90,flags);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255;
        host=new(k,stage,null,null,null);
        var op=Op();
        if(stage==3)ledger=new(k,900+flags,op.Id,null);
        if(stage==4)ledger=ledger! with {Second=op.Id};
        if(end)ledger=null;
        int[] argsForMovie=stage switch {1=>[flags&1,flags>>1],2=>[flags>>1],_=>[]};
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),0,true,true,true,false);
        var good=new R.Repeat70207Observation(k,stage,s.Actor,true,true,false,s.Scenes,s.Hidden,argsForMovie,
            end?null:0,end?null:false,stage is 0 or 255?null:1,ledger,end?true:null,end?true:null);
        using(var svc=Open()){
            void Reject(R.Repeat70207Observation bad){
                trace=bad;No(svc.Repeat70207Visit(stage is 3 or 4?op:Op(),k,stage,v,true));
            }
            trace=good;No(svc.Repeat70207Visit(op,k,stage,v));
            foreach(var wrong in new[]{good with {Key=k with {Attempt=100}},good with {Stage=99},
                good with {Actor=s.Actor with {Slot=99}},good with {Active=null},good with {Success=false},
                good with {Cancelled=true},good with {Flag=true},good with {AL=1},good with {AfterAL=0},
                good with {Hidden=[1]},good with {Reward=false},good with {Completed=false},good with {Scenes=[99]}})
                Reject(wrong);
            if(stage is 1 or 2)Reject(good with {Args=argsForMovie.Select(x=>1-x).ToArray()});
            if(end)Reject(good with {Hidden=s.Hidden.Take(4).ToArray()});
            if(ledger is {} active){
                int start=denied;
                Reject(good with {Ticket=null});
                Reject(good with {Ticket=active with {Session=active.Session-1}});
                Reject(good with {Ticket=active with {Key=k with {Attempt=99}}});
                ledger=null;Reject(good);
                ledger=active with {Session=0};Reject(good with {Ticket=ledger});
                if(stage is 4 or 5){
                    ledger=active with {Session=active.Session+1};
                    Reject(good with {Ticket=ledger});
                    ledger=active with {First="missing"};
                    Reject(good with {Ticket=ledger});
                    ledger=active with {First=active.Second!};
                    Reject(good with {Ticket=ledger});
                }
                ledger=active;
                receiptRejects+=denied-start;
            }
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Level=9723274}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Movies=[0]}}})
                No(svc.Repeat70207Visit(op,k,stage,bad,true));
            if(stage==4){
                No(svc.Repeat70207Visit(op,k,stage,v with {Target=path.Steps[3].Actor},true));
                No(svc.Repeat70207Visit(op,k,stage,v with {Cast=v.Cast with {Bound=[]}},true));
                No(svc.Repeat70207Visit(op,k,stage,v with {Target=s.Bound.Single()},true));
            }
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var result=svc.Repeat70207Visit(op,k,stage,v,true);
            Check(result.Accepted && (end?result.Cleared && result.Reward?.Gil==2772:result.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {flags}/{stage} {result.Reason} next {result.Entry?.Seq}");
            if(end)paid++;
            if(stage==4)repeats++;
        }
        using(var svc=Open()){
            if(ledger is {} active){
                ledger=active with {Session=active.Session+1};
                No(svc.Repeat70207Visit(op,k,stage,v,true));
                receiptRejects++;ledger=active;
            }
            Check(svc.Repeat70207Visit(op,k,stage,v,true).Accepted,"retry");
            No(svc.Repeat70207Visit(Op(),k,stage,v,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance+(end?2772:0),"gil");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,repeats,receiptRejects,routes=1}));
