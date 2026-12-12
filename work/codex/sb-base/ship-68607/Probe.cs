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
var plans=JsonSerializer.Deserialize<ShipSurveyPlan[]>(File.ReadAllBytes("shipsurvey.json"))!;
int high=0;
const int first=68607;
for(int run=0;run<18;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"shipsurvey-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachShipSurvey(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run<6?68606:run<12?68608:68612,70);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>t.Id==(run<6?68607:run<12?68609:68679))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.ShipSurveyRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;
        int Qty(R r)=>pick<0?Snapshot(r).Slots.Where(s=>s.ItemId==22469 && !s.Hq).Sum(s=>s.Quantity):Snapshot(r).Slots.Where(s=>s.ItemId==p.Items[pick].Id && s.Hq==p.Items[pick].Hq).Sum(s=>s.Quantity);
        int prior;
        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);prior=Qty(r);
        }
        R.ShipSurveyVisit V(R.ShipSurveyRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.ShipSurveyVisit e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitShipSurvey(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.ShipSurveyVisit e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=p.Id==68607?claim with {Movie=1694,Dispatched=true}:claim with {Warp=true};
        void Step(R.ShipSurveyVisit e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitShipSurvey(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Dispatched!=null)Reject(r,e with {Dispatched=null});
            if(e.Movie!=null)Reject(r,e with {Movie=null});
            if(e.Present!=null)Reject(r,e with {Present=null});
            if(e.Menu!=null)Reject(r,e with {Menu=3});
            if(e.Warp!=null)Reject(r,e with {Warp=false});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var g in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            int next=rows.First(x=>x.Stage>g.Key).Stage;
            var points=g.ToList();
            int rank=run%2;
            for(int j=0;points.Count>0;j++){
                int idx=rank%points.Count;rank/=points.Count;
                var x=points[idx];points.RemoveAt(idx);
                var e=V(x) with {Count=j};
                e=(p.Id,g.Key) switch{
                    (68607,1) when x.Level==0=>e with {Present=true},
                    (68607,3) or (68607,4)=>e with {Dispatched=true},
                    (68609,1)=>e with {Dispatched=true,Menu=run%2+1},
                    (68679,1)=>e with {Movie=1807,Menu=run%2+1},
                    _=>e
                };
                Step(e,points.Count==0?next:g.Key);
                if(points.Count>0){using var r=Open();Reject(r,e with {Count=j+1});}
            }
        }
        using(var r=Open()){
            if(p.Id==68607){Reject(r,claim with {Movie=null});Reject(r,claim with {Dispatched=null});}
            else Reject(r,claim with {Warp=false});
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
record ShipSurveyPlan(int Id,int Issuer,int Gil,int[][] Rows,ShipSurveyItem[] Items);
record ShipSurveyItem(int Id,int Count,bool Hq);
