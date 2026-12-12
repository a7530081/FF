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
var plans=JsonSerializer.Deserialize<FourItemsPlan[]>(File.ReadAllBytes("fouritems.json"))!;
int high=0;
const int first=68871;
for(int run=0;run<24;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"fouritems-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachFourItems(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,68870,75);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.FourItemsRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.FourReceipt V(R.FourItemsRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.FourReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitFourItems(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.FourReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        void Step(R.FourReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitFourItems(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Tool!=null){Reject(r,e with {Tool=2002846});Reject(r,e with {Row=e.Row with {Kind=1}});}
            if(e.Item!=null){Reject(r,e with {Item=2002552});Reject(r,e with {Qty=3});}
            if(e.Menu!=null){
                Reject(r,e with {Agreed=false});
                for(int i=1;i<=8;i++)if(i!=4)Reject(r,e with {Menu=i});
            }
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var g in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            int next=rows.First(x=>x.Stage>g.Key).Stage;
            var points=g.ToList();
            int rank=run%24;
            for(int j=0;points.Count>0;j++){
                int idx=rank%points.Count;rank/=points.Count;
                var x=points[idx];points.RemoveAt(idx);
                var e=V(x) with {Count=j};
                e=(p.Id,g.Key) switch{
                    (68871,3)=>e with {Tool=2002552,Item=2002846,Qty=1},
                    (68871,4)=>e with {Item=2002846,Qty=4},
                    (68871,5)=>e with {Agreed=true,Menu=4},
                    _=>e
                };
                Step(e,points.Count==0?next:g.Key);
                if(points.Count>0){using var r=Open();Reject(r,e with {Count=j+1});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Menu=4});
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
record FourItemsPlan(int Id,int Issuer,int Gil,int[][] Rows,FourItemsItem[] Items);
record FourItemsItem(int Id,int Count,bool Hq);
