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
var plans=JsonSerializer.Deserialize<TopicVisitPlan[]>(File.ReadAllBytes("topicvisit.json"))!;
int high=0;
const int first=69146;
for(int run=0;run<36;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"topicvisit-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachTopicVisit(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,69145,76);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.TopicVisitRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int Qty(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==26859 && !x.Hq).Sum(x=>x.Quantity);
        int prior;
        int pick=p.Items.Length==0?-1:run%p.Items.Length;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Qty(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.TopicReceipt V(R.TopicVisitRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.TopicReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitTopicVisit(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.TopicReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==69146)claim=claim with {Rope=1,Rail=1,Ship=1,Menu=3};
        void Step(R.TopicReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitTopicVisit(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Dispatch!=null)Reject(r,e with {Dispatch=null});
            if(e.Located!=null)Reject(r,e with {Located=false});
            if(e.Item!=null){Reject(r,e with {Item=e.Item==2002556?2002557:2002556});Reject(r,e with {Qty=2});}
            if(e.Enemy!=null){Reject(r,e with {Enemy=null});Reject(r,e with {Position=e.Row.Marker});Reject(r,e with {Defeated=false});Reject(r,e with {Owner=false});}
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var g in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            int next=rows.First(x=>x.Stage>g.Key).Stage;
            var points=g.ToList();
            int rank=p.Id==69146?run%6:run/6%6;
            for(int j=0;points.Count>0;j++){
                int idx=rank%points.Count;rank/=points.Count;
                var x=points[idx];points.RemoveAt(idx);
                var e=V(x) with {Count=j};
                e=(p.Id,g.Key) switch{
                    (69146,1)=>e with {Dispatch=true},
                    (69146,2)=>e with {Item=x.Slot switch {3=>2002558,4=>2002556,5=>2002557,_=>throw new Exception()},Qty=1,Located=x.Slot==5?true:null},
                    (69147,5)=>e with {Enemy=10882,Position=8005228,Owner=true,Defeated=true},
                    _=>e
                };
                Step(e,points.Count==0?next:g.Key);
                if(points.Count>0){using var r=Open();Reject(r,e with {Count=j+1});}
            }
        }
        using(var r=Open()){
            if(p.Id==69146){
                Reject(r,claim with {Menu=1});Reject(r,claim with {Menu=2});Reject(r,claim with {Menu=4});
                Reject(r,claim with {Rope=0});Reject(r,claim with {Rail=0});Reject(r,claim with {Ship=0});
            }
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance && Qty(r)==prior+(p.Id==69147?1:0),"gil and item");

        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record TopicVisitPlan(int Id,int Issuer,int Gil,int[][] Rows,TopicVisitItem[] Items);
record TopicVisitItem(int Id,int Count,bool Hq);
