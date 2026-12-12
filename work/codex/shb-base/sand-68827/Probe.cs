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
var plans=JsonSerializer.Deserialize<SandStepsPlan[]>(File.ReadAllBytes("sandsteps.json"))!;
int high=0;
const int first=68827;
for(int run=0;run<8;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"sandsteps-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachSandSteps(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run<4?68817:68832,70);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>t.Id==(run<4?68827:68833))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.SandStepsRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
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
        R.SandReceipt V(R.SandStepsRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.SandReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitSandSteps(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.SandReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick,Item=p.Id==68833?2002452:null};


        void Step(R.SandReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitSandSteps(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Movie!=null)Reject(r,e with {Movie=null});
            if(e.Wipe!=null)Reject(r,e with {Wipe=0});
            if(e.Dispatched!=null)Reject(r,e with {Dispatched=null});
            if(e.Item!=null){Reject(r,e with {Item=null});Reject(r,e with {Item=e.Item+1});}
            if(e.Warp!=null)Reject(r,e with {Warp=false});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var g in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            int next=rows.First(x=>x.Stage>g.Key).Stage;
            var e=V(g.Single());
            e=(p.Id,g.Key) switch{
                (68827,1)=>e with {Item=2002542,Dispatched=true},
                (68827,2)=>e with {Dispatched=true},
                (68827,3)=>e with {Movie=1969,Warp=true},
                (68833,<=3)=>e with {Wipe=32},
                (68833,5)=>e with {Item=2002452},
                (68833,7)=>e with {Dispatched=true,Movie=1972},
                _=>e
            };
            if((p.Id,g.Key) is (68827,2) or (68833,7)){
                using var r=Open();
                var last=rows.Single(x=>x.Stage==g.Key-1);
                Reject(r,e with {Row=last});
                Reject(r,e with {Row=e.Row with {Slot=last.Slot}});
            }
            Step(e,next);
        }
        using(var r=Open()){
            if(p.Id==68833){Reject(r,claim with {Item=null});Reject(r,claim with {Item=2002542});}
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
record SandStepsPlan(int Id,int Issuer,int Gil,int[][] Rows,int[] Items);
