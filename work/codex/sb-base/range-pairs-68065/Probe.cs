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
var plans=JsonSerializer.Deserialize<TwinTrailPlan[]>(File.ReadAllBytes("twintrail.json"))!;
int high=0;
const int first=68062;
for(int run=0;run<12;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"twintrail-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachTwinTrail(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run<4?68061:run<8?68064:68069,run<8?67:68);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>t.Id==(run<4?68062:run<8?68065:68070))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.TwinTrailRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;
        int Qty(R r)=>pick<0?Snapshot(r).Slots.Where(s=>s.ItemId==20001 && !s.Hq).Sum(s=>s.Quantity):Snapshot(r).Slots.Where(s=>s.ItemId==p.Items[pick].Id && s.Hq==p.Items[pick].Hq).Sum(s=>s.Quantity);
        int prior;
        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);prior=Qty(r);
        }
        R.TwinTrailVisit V(R.TwinTrailRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.TwinTrailVisit e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitTwinTrail(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.TwinTrailVisit e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==68062)claim=claim with {Movie=1459,Second=1460};
        void Step(R.TwinTrailVisit e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitTwinTrail(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Dispatched!=null)Reject(r,e with {Dispatched=null});
            if(e.Movie!=null)Reject(r,e with {Movie=null});
            if(e.Range!=null)Reject(r,e with {Range=null});
            if(e.Defeated!=null)Reject(r,e with {Defeated=false});
            if(e.Row.Stage>1 || e.Count>0 || e.Row.Kind==5)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var g in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            int next=rows.First(x=>x.Stage>g.Key).Stage;
            if(p.Id==68065 && g.Key==1){
                var split=g.ToDictionary(x=>x.Slot);
                R.TwinTrailVisit Hit(int slot,int count)=>V(split[slot]) with {Count=count,Range=slot<9?7021090:7021091,Defeated=slot is 7 or 9?null:true};
                using(var r=Open()){Reject(r,Hit(8,0));Reject(r,Hit(10,0));Reject(r,Hit(11,0));}
                int a=run%2==0?10:11,b2=21-a;
                int[] order=run<6?[7,8,9,a,b2]:[9,a,b2,7,8];
                foreach(var s in order){
                    var h=Hit(s,s==b2?1:0);
                    using(var r=Open())Reject(r,h with {Range=s<9?7021091:7021090});
                    Step(h,s==order.Last()?next:1);
                    if(s==a){using var dup=Open();Reject(dup,h with {Count=1});}
                }
            }else{
                var e=V(g.Single());
                if(p.Id==68070 && g.Key==1)e=e with {Dispatched=true};
                if(p.Id==68070 && g.Key==2)e=e with {Movie=1468};
                Step(e,next);
            }
        }
        using(var r=Open()){
            if(p.Id==68062){Reject(r,claim with {Movie=1460,Second=1459});Reject(r,claim with {Second=null});}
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
            if(pick>=0){Check(Qty(r)==prior+p.Items[pick].Count,"qty");if(p.Items[pick].Hq)high++;}
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record TwinTrailPlan(int Id,int Issuer,int Gil,int[][] Rows,TwinTrailItem[] Items);
record TwinTrailItem(int Id,int Count,bool Hq);
