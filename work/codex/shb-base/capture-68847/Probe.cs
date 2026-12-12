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
var plans=JsonSerializer.Deserialize<CaptureRoutePlan[]>(File.ReadAllBytes("captureroute.json"))!;
int high=0;
const int first=68847;
for(int run=0;run<21;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"captureroute-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachCaptureRoute(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run<15?68846:68849,run<15?72:73);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>(t.Id==68847)==(run<15))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.CaptureRouteRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;
        int Qty(R r)=>pick<0?Snapshot(r).Slots.Where(s=>s.ItemId==26845 && !s.Hq).Sum(s=>s.Quantity):Snapshot(r).Slots.Where(s=>s.ItemId==p.Items[pick].Id && s.Hq==p.Items[pick].Hq).Sum(s=>s.Quantity);
        int prior;
        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);prior=Qty(r);
        }
        R.CaptureReceipt V(R.CaptureRouteRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.CaptureReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitCaptureRoute(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.CaptureReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==68850)claim=claim with {Menu=run%3+1,Item=2002537,Qty=2};
        void Step(R.CaptureReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitCaptureRoute(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Tool!=null){Reject(r,e with {Tool=0});Reject(r,e with {Alive=false});Reject(r,e with {Weakened=null});Reject(r,e with {Caught=false});}
            if(e.Film1!=null)Reject(r,e with {Film1=1991,Film2=1990});
            if(e.Menu!=null)Reject(r,e with {Menu=4});
            if(e.Item!=null){Reject(r,e with {Item=0});Reject(r,e with {Qty=0});}
            if(e.Drop!=null)Reject(r,e with {Drop=null});
            if(e.Dispatched!=null)Reject(r,e with {Dispatched=null});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var g in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            int next=rows.First(x=>x.Stage>g.Key).Stage;
            var points=g.ToList();
            int rank=run%6;
            for(int j=0;points.Count>0;j++){
                int idx=rank%points.Count;rank/=points.Count;
                var x=points[idx];points.RemoveAt(idx);
                var e=V(x) with {Count=j};
                e=(p.Id,g.Key) switch{
                    (68847,1)=>e with {Menu=run%3+1,Tool=2002572,Alive=true,Weakened=true,Caught=true,Item=2002573,Qty=1},
                    (68847,2)=>e with {Item=2002573,Qty=1,Film1=1990,Film2=1991,Film3=1992},
                    (68850,2)=>e with {Item=2002537,Qty=run%2+1,Drop=101},
                    (68851,2)=>e with {Dispatched=true},
                    _=>e
                };
                if(e.Drop!=null && e.Qty==1){
                    Step(e,2);
                    using(var r=Open()){Reject(r,e with {Count=1});Reject(r,e with {Count=1,Qty=2,Drop=102});}
                    e=e with {Event=Op().Id,Drop=102,Count=1};
                }
                Step(e,points.Count==0?next:g.Key);
                if(points.Count>0){using var r=Open();Reject(r,e with {Count=j+1});}
            }
        }
        using(var r=Open()){
            if(p.Id==68850){Reject(r,claim with {Menu=null});Reject(r,claim with {Qty=1});}
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance,"gil");
            if(p.Id==68851)Check(Qty(r)==prior+1,"fixed");
            if(pick>=0){Check(Qty(r)==prior+p.Items[pick].Count,"qty");if(p.Items[pick].Hq)high++;}
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record CaptureRoutePlan(int Id,int Issuer,int Gil,int[][] Rows,CaptureRouteItem[] Items);
record CaptureRouteItem(int Id,int Count,bool Hq);
