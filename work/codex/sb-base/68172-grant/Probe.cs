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
Operation Op()=>new($"herb68172-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.Herb68172Path[]>(File.ReadAllText("herb68172.json"))!;
int serial=0,orders=0,grants=0,gathers=0,trades=0,stale=0;
void Replay(R.Herb68172Path path,int[] order){
    for(int attempt=0;;attempt++){
        var prior=(checks,denied,paid,orders,grants,gathers,trades,stale);
        try{SingleRun(path,order);return;}
        catch(IOException ex) when(attempt<2 && OperatingSystem.IsWindows() &&
            (ex.HResult & 65535)==1175 && ex.StackTrace?.Contains("WriteEnvelope")==true){
            (checks,denied,paid,orders,grants,gathers,trades,stale)=prior;
            retries++;
            System.Threading.Thread.Sleep(150);
        }
    }
}
void SingleRun(R.Herb68172Path path,int[] order){
    orders++;
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    var actions=new Dictionary<string,R.Herb68172Observation>();
    var journal=new Dictionary<string,R.Herb68172Change>();
    R.RouteLedger? host=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"herb68172-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachHerb68172(id=>actions.GetValueOrDefault(id),id=>journal.GetValueOrDefault(id));
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior.Single(),path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    R.Herb68172Step[] steps=[..path.Steps.Take(2),..order.Select(x=>path.Steps[x+2]),path.Steps[^1]];
    string? previous=null;
    string? grantOp=null;
    for(int i=0;i<steps.Length;i++){
        var s=steps[i];
        int stage=s.Stage;
        bool end=stage==255,site=stage==2;
        host=new(k,stage,null,null,null);
        var op=Op();
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),null,true,true,true,false);
        // Two synthetic producers use separate records. The positive per-site sample is a test assumption.
        int before=stage==1?0:site?i:6;
        int after=stage==1?2:site?i+1:0;
        R.Herb68172Change Change()=>new(k,op.Id,previous,1000*orders+i,stage,s.Actor,2002077,"BH",
            before,after-before,after,site?s.Actor.Npc-2007950:null,true,true,end?1:null);
        var change=stage==0?null:Change();
        var good=new R.Herb68172Observation(k,op.Id,stage,s.Actor,s.Scenes,true,true,false,
            site?i-2:stage==1?0:null,s.Has?false:null,change,end?true:null,end?true:null);
        using(var svc=Open()){
            void Reject(R.Herb68172Observation bad){
                actions[op.Id]=bad;
                No(svc.Herb68172Visit(op,k,stage,v,true));
            }
            No(svc.Herb68172Visit(op,k,stage,v,true));
            if(change!=null){
                Reject(good); // missing journal
                journal[op.Id]=Change() with {Event=change.Event+1};
                Reject(good);stale++;
                journal[op.Id]=Change();
                Reject(good with {Change=null});
                Reject(good with {Change=change with {After=0,Delta=0}});
                void Corrupt(R.Herb68172Change bad){
                    journal[op.Id]=bad with {};
                    Reject(good with {Change=bad});
                }
                Corrupt(change with {Source=s.Actor with {Level=6869664}});
                Corrupt(change with {Field="AL"});
                Corrupt(change with {Op="old"});
                Corrupt(change with {Key=k with {Attempt=serial+1}});
                Corrupt(change with {Delta=change.Delta+1});
                Corrupt(change with {Committed=false});
                Corrupt(change with {Performed=null});
                Corrupt(change with {Item=2002177});
                if(stage==1){
                    Corrupt(change with {Before=1,Delta=1});
                    Corrupt(change with {After=1,Delta=1});
                    Corrupt(change with {After=6,Delta=6});
                }else{
                    Corrupt(change with {Previous=null});
                    Corrupt(change with {Previous=op.Id});
                    Corrupt(change with {Event=change.Event-1});
                    if(site){
                        Corrupt(change with {Bit=0});
                        Corrupt(change with {Delta=0,After=before});
                        Corrupt(change with {Delta=2,After=before+2});
                        Reject(good with {AL=i-1});
                        if(i>2)Corrupt(change with {Previous=grantOp});
                    }else{
                        Corrupt(change with {TradeResult=0});
                        Corrupt(change with {Delta=-5,After=1});
                        Corrupt(change with {Before=5,Delta=-5});
                    }
                    journal[op.Id]=Change();
                    var saved=journal[grantOp!];
                    journal[grantOp!]=saved with {Key=k with {Attempt=99+serial}};
                    Reject(good);
                    journal[grantOp!]=saved;
                }
                journal[op.Id]=Change();
                Check(!ReferenceEquals(change,journal[op.Id]),"shared record");
            }
            Reject(good with {Cancelled=true});
            Reject(good with {Scenes=[-99]});
            Reject(good with {Succeeded=null});
            Reject(good with {Active=false});
            Reject(good with {Flag=true});
            Reject(good with {Reward=false});
            Reject(good with {Completed=false});
            actions[op.Id]=good;
            No(svc.Herb68172Visit(op,k,stage,v));
            No(svc.Herb68172Visit(op,k,stage,v with {Target=s.Actor with {Slot=99}},true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early gil");
            var ok=svc.Herb68172Visit(op,k,stage,v,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==615:ok.Entry?.Seq==steps[i+1].Stage),
                $"route {orders}/{i}/{stage} {ok.Reason}");
            if(stage==1){grants++;grantOp=op.Id;}
            if(site)gathers++;
            if(end){trades++;paid++;}
        }
        using(var svc=Open()){
            Check(svc.Herb68172Visit(op,k,stage,v,true).Accepted,"retry");
            var repeat=Op();
            var again=change==null?null:change with {Op=repeat.Id,Event=change.Event+10};
            if(again!=null)journal[repeat.Id]=again with {};
            actions[repeat.Id]=good with {Op=repeat.Id,Change=again};
            No(svc.Herb68172Visit(repeat,k,stage,v,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance+(end?615:0),"gil");
        }
        if(change!=null)previous=op.Id;
    }
}
var path=paths.Single();
for(int i=0;i<4;i++)
    for(int j=0;j<4;j++)if(j!=i)
        for(int k=0;k<4;k++)if(k!=i && k!=j)Replay(path,[i,j,k,6-i-j-k]);
Check(orders==24 && stale==144,"all permutations");
Console.WriteLine(JsonSerializer.Serialize(new{checks,retries,denied,orders,paid,grants,gathers,trades,stale,routes=paths.Length}));
