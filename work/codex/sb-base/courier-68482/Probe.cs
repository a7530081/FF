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
var plans=JsonSerializer.Deserialize<PortFlowPlan[]>(File.ReadAllBytes("portflow.json"))!;
int high=0;
const int first=68482;
for(int run=0;run<12;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"portflow-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachPortFlow(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run>=6?68483:68055,67);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>(t.Id==68058)==(run>=6))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.PortFlowRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;
        int Qty(R r)=>pick<0?Snapshot(r).Slots.Where(s=>s.ItemId==20001 && !s.Hq).Sum(s=>s.Quantity):Snapshot(r).Slots.Where(s=>s.ItemId==p.Items[pick].Id && s.Hq==p.Items[pick].Hq).Sum(s=>s.Quantity);
        int Fixed(R r)=>Snapshot(r).Slots.Where(s=>s.ItemId==20001 && !s.Hq).Sum(s=>s.Quantity);
        int prior,before;
        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);prior=Qty(r);before=Fixed(r);
        }
        R.PortFlowVisit V(R.PortFlowRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.PortFlowVisit e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitPortFlow(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.PortFlowVisit e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==68482)claim=claim with {Item=2002175,Trade=20,Follow=21};
        if(p.Id==68058)claim=claim with {Item=2002178,Trade=42,Follow=43};
        void Step(R.PortFlowVisit e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitPortFlow(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Item!=null){Reject(r,e with {Item=null});Reject(r,e with {Trade=-1});Reject(r,e with {Follow=null});}
            if(e.Received!=null)Reject(r,e with {Received=null});
            if(e.Menu!=null)Reject(r,e with {Menu=3});
            if(e.Movie!=null)Reject(r,e with {Movie=null});
            if(e.Range!=null)Reject(r,e with {Range=null});
            if(e.Defeated!=null)Reject(r,e with {Defeated=false});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var g in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            bool battle=p.Id==68056 && g.Key==6;
            int next=rows.First(x=>x.Stage>g.Key).Stage;
            var points=g.Where(x=>x.Kind!=10).ToList();
            if(battle){
                using(var r=Open())Reject(r,V(points[0]) with {Range=6869459,Defeated=true});
                Step(V(g.First()) with {Range=6869459},6);
            }
            if(p.Id==68482 && g.Key==1){
                using var r=Open();
                foreach(var alt in points.Skip(1)){
                    var bad=V(alt) with {Item=2002379,Received=2002174,Trade=alt.Slot*2+1,Follow=alt.Slot*2+2};
                    Reject(r,bad);Reject(r,bad with {Trade=3,Follow=4});
                }
                points.RemoveRange(1,2);
            }
            int rank=run%6;
            for(int j=0;points.Count>0;j++){
                int idx=rank%points.Count;rank/=points.Count;
                var x=points[idx];points.RemoveAt(idx);
                var v=V(x) with {Count=j};
                if(p.Id==68482)v=g.Key==1?v with {Item=2002379,Received=2002174,Trade=3,Follow=4}:v with {Item=2002174,Received=2002175,Trade=13,Follow=14};
                if(p.Id==68056 && g.Key==4)v=v with {Menu=run%2+1};
                if(p.Id==68056 && g.Key==7)v=v with {Movie=1493};
                if(p.Id==68058 && g.Key==5)v=v with {Received=2002178};
                if(battle)v=v with {Range=6869459,Defeated=true};
                Step(v,points.Count==0?next:g.Key);
            }
        }
        using(var r=Open()){
            if(claim.Trade!=null){Reject(r,claim with {Item=null});Reject(r,claim with {Trade=null});Reject(r,claim with {Follow=null});}
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});
            if(claim.Menu!=null)Reject(r,claim with {Menu=null});
            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance,"gil");
            if(p.Id==68056)Check(Fixed(r)==before+3,"fixed");if(pick>=0){Check(Qty(r)==prior+p.Items[pick].Count,"qty");if(p.Items[pick].Hq)high++;}
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record PortFlowPlan(int Id,int Issuer,int Gil,int[][] Rows,PortFlowItem[] Items);
record PortFlowItem(int Id,int Count,bool Hq);
