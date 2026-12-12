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
var plans=JsonSerializer.Deserialize<ShoreVisitPlan[]>(File.ReadAllBytes("shorevisit.json"))!;
int high=0;
const int first=68820;
for(int run=0;run<18;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"shorevisit-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachShoreVisit(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,68819,70);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.OrderBy(t=>t.Id)){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.ShoreVisitRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        const int pick=-1;
        int[] Qty(R r){
            var inv=Snapshot(r);
            return p.Items.Select(id=>inv.Slots.Where(s=>s.ItemId==id && !s.Hq).Sum(s=>s.Quantity)).ToArray();
        }
        int[] prior;
        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);prior=Qty(r);
        }
        R.ShoreReceipt V(R.ShoreVisitRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.ShoreReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitShoreVisit(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.ShoreReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};


        void Step(R.ShoreReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitShoreVisit(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Movie!=null)Reject(r,e with {Movie=null});
            if(e.Defeated!=null)Reject(r,e with {Defeated=false});
            if(e.Rescued!=null)Reject(r,e with {Rescued=false});
            if(e.Received!=null)Reject(r,e with {Received=null});
            if(e.Used!=null){
                Reject(r,e with {Used=false});Reject(r,e with {InRange=false});
                Reject(r,e with {ActiveSlot=35-e.Row.Slot});Reject(r,e with {Remaining=null});Reject(r,e with {Remaining=2});
            }
            if(e.Dispatched!=null)Reject(r,e with {Dispatched=null});
            if(e.Item!=null){Reject(r,e with {Item=null});Reject(r,e with {Item=e.Item+1});}
            if(e.Menu!=null)Reject(r,e with {Menu=4});
            if(e.Warp!=null)Reject(r,e with {Warp=false});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var g in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            int next=rows.First(x=>x.Stage>g.Key).Stage;
            var points=g.ToList();
            if(p.Id==68820 && g.Key==3){
                using(var r=Open())Reject(r,V(points[1]) with {Defeated=true});
                Step(V(points[0]),3);
                points.RemoveAt(0);
            }
            if(p.Id==68822 && g.Key==6)points=[points[run%3]];
            if(p.Id==68822 && g.Key==7)points=[points[run%2]];
            int rank=run%6;
            for(int j=0;points.Count>0;j++){
                int idx=rank%points.Count;rank/=points.Count;
                var x=points[idx];points.RemoveAt(idx);
                var e=V(x) with {Count=j};
                int answer=run%2+1;
                e=(p.Id,g.Key) switch{
                    (68820,1)=>e with {Dispatched=true},
                    (68820,3)=>e with {Defeated=true},
                    (68820,4)=>e with {Dispatched=true,Rescued=true},
                    (68820,5)=>e with {Movie=1964},
                    (68821,1)=>e with {Menu=answer},
                    (68821,3)=>e with {Dispatched=true,Movie=1965},
                    (68821,4)=>e with {Rescued=true},
                    (68822,2)=>e with {Warp=true,Movie=1966},
                    (68822,4)=>e with {Dispatched=true,Received=2002700},
                    (68822,5)=>e with {Item=2002700,Received=2002575},
                    (68822,7)=>e with {Item=2002575,Used=true,InRange=true,Remaining=run/2%2,ActiveSlot=x.Slot},
                    (68822,8)=>e with {Menu=run/6+1},
                    (68822,9)=>e with {Movie=1967},
                    _=>e
                };
                Step(e,points.Count==0?next:g.Key);
                if(points.Count>0){using var r=Open();Reject(r,e with {Count=j+1});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r).SequenceEqual(prior),"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance,"gil");
            Check(Qty(r).SequenceEqual(prior.Select(i=>i+1)),"fixed");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record ShoreVisitPlan(int Id,int Issuer,int Gil,int[][] Rows,int[] Items);
