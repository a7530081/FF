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
var plans=JsonSerializer.Deserialize<PatientVisitPlan[]>(File.ReadAllBytes("patientvisit.json"))!;
int high=0;
const int first=69211;
for(int run=0;run<84;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"patientvisit-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachPatientVisit(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run<24?69210:69213,80);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>(t.Id==69211)==(run<24))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.PatientVisitRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Id==69211?run/6:p.Id==69215?(run-24)/12:-1;
        int Qty(R r)=>pick<0?0:Snapshot(r).Slots.Where(x=>x.ItemId==p.Items[pick].Id && !x.Hq).Sum(x=>x.Quantity);
        int prior;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Qty(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.PatientReceipt V(R.PatientVisitRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.PatientReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitPatientVisit(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.PatientReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==69214)claim=claim with {Industry=1,Security=1,Living=1};
        if(p.Id==69215)claim=claim with {Menu=run/6%2+1};
        void Step(R.PatientReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitPatientVisit(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Arrived!=null){Reject(r,e with {Source=844});Reject(r,e with {Arrived=false});}
            if(e.Film!=null)Reject(r,e with {Film=null});
            if(e.Dispatch!=null)Reject(r,e with {Dispatch=false});
            if(e.Located!=null)Reject(r,e with {Located=null});
            if(e.Item!=null)Reject(r,e with {Item=e.Item==2002917?2002918:2002917});
            if(e.Used!=null)Reject(r,e with {Used=false});
            if(e.Qty!=null)Reject(r,e with {Qty=2});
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
                    (69211,1)=>e with {Source=813,Arrived=true,Film=2188},
                    (69211,4)=>e with {Item=2002904,Used=true},
                    (69214,1)=>e with {Item=x.Slot==1?2002917:x.Slot==6?2002918:2002919,Qty=1,Located=x.Slot==7?true:null},
                    (69215,3)=>e with {Dispatch=true},
                    (69215,5)=>e with {Film=2191},
                    _=>e
                };
                Step(e,points.Count==0?next:g.Key);
                if(points.Count>0){using var r=Open();Reject(r,e with {Count=j+1});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Menu=3});
            if(p.Id==69214){Reject(r,claim with {Industry=0});Reject(r,claim with {Security=0});Reject(r,claim with {Living=0});}
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance && Qty(r)==prior+(pick<0?0:2),"gil and item");

        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record PatientVisitPlan(int Id,int Issuer,int Gil,int[][] Rows,PatientVisitItem[] Items);
record PatientVisitItem(int Id,int Count,bool Hq);
