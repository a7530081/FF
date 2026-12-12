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
var plans=JsonSerializer.Deserialize<BasinPlan[]>(File.ReadAllBytes("basin.json"))!;
int high=0;
const int first=68045;
for(int run=0;run<25;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"basin-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachBasin(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run==24?68051:68044,66);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>(t.Id==68052)==(run==24))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.BasinRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;
        int Qty(R r)=>pick<0?Snapshot(r).Slots.Where(s=>s.ItemId==20307 && !s.Hq).Sum(s=>s.Quantity):Snapshot(r).Slots.Where(s=>s.ItemId==p.Items[pick].Id && s.Hq==p.Items[pick].Hq).Sum(s=>s.Quantity);
        int prior;
        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);prior=Qty(r);
        }
        R.BasinVisit V(R.BasinRow x)=>new(k,Op().Id,x,622,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.BasinVisit e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitBasin(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.BasinVisit e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick,Menu=p.Id==68046?run/12+1:null};
        void Step(R.BasinVisit e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitBasin(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Item!=null){Reject(r,e with {Item=null});Reject(r,e with {After=-1});}
            if(e.Dispatched!=null)Reject(r,e with {Dispatched=null});
            if(e.Yes!=null)Reject(r,e with {Yes=false});
            if(e.Emote!=null){Reject(r,e with {Emote=665});Reject(r,e with {Emote=e.Emote==22?122:22});}
            if(e.Range!=null)Reject(r,e with {Range=null});
            if(e.Defeated!=null)Reject(r,e with {Defeated=false});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1,After=e.After+1});
        }
        foreach(var g in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            bool gather=p.Id==68045 && g.Key==3;
            bool rescue=p.Id==68047 && g.Key==3;
            int next=rows.First(x=>x.Stage>g.Key).Stage;
            var points=g.Where(x=>!rescue || x.Kind==5).ToList();
            if(rescue){
                using(var r=Open())Reject(r,V(points[0]) with {Range=6875161,Defeated=true});
                Step(V(g.First()) with {Range=6875161},3);
            }
            int rank=gather?run*1691:run;
            for(int j=0;points.Count>0;j++){
                int idx=rank%points.Count;rank/=points.Count;
                var x=points[idx];points.RemoveAt(idx);
                var v=V(x) with {Count=j};
                if(gather)v=v with {Item=2002207,After=j+1};
                else if(p.Id==68045){
                    v=v with {Dispatched=true,Yes=x.Stage is 2 or 4?true:null};
                    if(x.Stage==4)v=v with {Item=2002207,Count=8,After=0};
                }
                if(x.Kind==2)v=v with {Emote=p.Id==68052?122:22,Range=x.Level};
                if(rescue){
                    using(var r=Open())Reject(r,V(g.Last()) with {Range=6875161,Count=j});
                    v=v with {Range=6875161,Defeated=true};
                }
                Step(v,points.Count==0 && !rescue?next:g.Key);
            }
            if(rescue)Step(V(g.Last()) with {Range=6875161,Count=3},next);
        }
        using(var r=Open()){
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
            if(p.Id==68052)Check(Qty(r)==prior+1,"fixed");if(pick>=0){Check(Qty(r)==prior+p.Items[pick].Count,"qty");if(p.Items[pick].Hq)high++;}
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record BasinPlan(int Id,int Issuer,int Gil,int[][] Rows,BasinItem[] Items);
record BasinItem(int Id,int Count,bool Hq);
