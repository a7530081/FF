#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"shared-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
int retries=0;
InventorySnapshot Snapshot(R r){var op=Op();return Retry(()=>r.GetInventorySnapshot(op));}
T Retry<T>(Func<T> f){
    for(int i=0;;i++)try{return f();}catch(IOException ex) when(i<5 && (ex.HResult&65535) is 1175 or 32 or 33){retries++;Thread.Sleep(75*(i+1));}
}
var plans=JsonSerializer.Deserialize<RoleGatePlan[]>(File.ReadAllBytes("rolegate.json"))!;
int high=0;
const int first=69184;
for(int run=0;run<33;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"rolegate-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachRoleGate(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run==0?69183:69185,79);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>t.Id==(run==0?69184:69186))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.RoleGateRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.RoleReceipt V(R.RoleGateRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.RoleReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitRoleGate(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.RoleReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==69186)claim=claim with {Agreed=true};
        void Step(R.RoleReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitRoleGate(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Gesture!=null){Reject(r,e with {Gesture=19});Reject(r,e with {Menu=e.Menu<=2?3:1});}
            if(e.Action!=null)Reject(r,e with {Action=null});
            if(e.Dispatch!=null)Reject(r,e with {Dispatch=false});
            if(e.Kill!=null){Reject(r,e with {Owner=false});Reject(r,e with {Kill=0});Reject(r,e with {Defeated=false});}
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        int menu=(run-1)/2%4+1;
        foreach(var x in rows.Where(x=>x.Stage!=255)){
            if(x.Kind==5){
                for(int j=0;j<3;j++){
                    var kill=V(x) with {Count=j,Kill=101+j,Owner=true,Defeated=true};
                    Step(kill,j==2?255:4);
                    if(j<2){using var r=Open();Reject(r,kill with {Count=j+1});}
                }
                continue;
            }
            if(x.Kind==2 && menu<=2){
                using var r=Open();
                int[] earlier=[66241,67747,68614];
                var add=Op();Retry(()=>{r.SeedRoleTest(add,earlier[run%3]);return true;});
            }
            var e=V(x);
            e=(p.Id,x.Stage) switch{
                (69184,1)=>e with {Action=35},
                (69186,1)=>e with {Dispatch=true,Menu=1+(run-1)%2},
                (69186,3)=>e with {Gesture=30,Dispatch=true,Menu=menu},
                _=>e
            };
            Step(e,rows.First(y=>y.Stage>x.Stage).Stage);
        }
        using(var r=Open()){
            if(p.Id==69186){
                Reject(r,claim);
                int[] roles=[68784,68808,68814,69164];
                var add=Op();Retry(()=>{r.SeedRoleTest(add,roles[(run-1)/8]);return true;});
                Reject(r,claim with {Agreed=false});
            }
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance,"gil");

        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record RoleGatePlan(int Id,int Issuer,int Gil,int[][] Rows,RoleGateItem[] Items);
record RoleGateItem(int Id,int Count,bool Hq);
