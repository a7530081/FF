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
var plans=JsonSerializer.Deserialize<ForestVisitPlan[]>(File.ReadAllBytes("forestvisit.json"))!;
int high=0;
const int first=68861;
for(int run=0;run<24;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"forestvisit-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachForestVisit(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,68860,74);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.ForestVisitRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.ForestReceipt V(R.ForestVisitRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.ForestReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitForestVisit(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.ForestReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Menu=1+((run>>(p.Id-68861))&1),Answer=p.Id==68863?1+run/8:null,Item=p.Id==68863?2002545:null,Qty=p.Id==68863?1:null};
        void Step(R.ForestReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitForestVisit(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Gesture!=null){Reject(r,e with {Gesture=47});Reject(r,e with {Gesture=null});}
            if(e.Channel!=null){Reject(r,e with {Channel="Party"});Reject(r,e with {Phrase="阿金托"});}
            if(e.Load!=null){
                Reject(r,e with {Status=null});Reject(r,e with {Carry=8});Reject(r,e with {Delivered=null});
                if(e.Row.Stage>1)Reject(r,e with {Load=e.Load==91?92:91});
            }
            if(e.Action!=null)Reject(r,e with {Action=21});
            if(e.Item!=null)Reject(r,e with {Qty=0});
            if(e.Range!=null){Reject(r,e with {Range=e.Row.Marker});Reject(r,e with {Owner=false});Reject(r,e with {Defeated=false});}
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
                    (68861,3)=>e with {Gesture=19},
                    (68861,4)=>e with {Channel="Say",Phrase=run%2==0?"阿金托塔":"你好，阿金托塔！"},
                    (68862,_)=>e with {Load=g.Key<=2?91:92,Status=404,Carry=7,Delivered=g.Key%2==0},
                    (68863,1)=>e with {Action=50},
                    (68863,2)=>e with {Range=7944200,Owner=true,Defeated=true},
                    (68863,4)=>e with {Action=22,Item=2002545,Qty=1},
                    (68863,5)=>e with {Item=2002545,Qty=1},
                    _=>e
                };
                Step(e,points.Count==0?next:g.Key);
                if(points.Count>0){using var r=Open();Reject(r,e with {Count=j+1});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Menu=null});
            if(p.Id==68863){Reject(r,claim with {Answer=4});Reject(r,claim with {Item=null});}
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
record ForestVisitPlan(int Id,int Issuer,int Gil,int[][] Rows,ForestVisitItem[] Items);
record ForestVisitItem(int Id,int Count,bool Hq);
