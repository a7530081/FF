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
var plans=JsonSerializer.Deserialize<HavenProofPlan[]>(File.ReadAllBytes("havenproof.json"))!;
int high=0;
const int first=69969;
for(int run=0;run<6;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"havenproof-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachHavenProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run<2?69968:69971,87);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>(t.Id==69972)==(run>=2))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.HavenProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=-1;


        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.HavenProofReceipt V(R.HavenProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.HavenProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitHavenProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.HavenProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Film=p.Id==69969?2679:p.Id==69972?2681:null,Menu=p.Id==69970?null:run%2+1};
        void Step(R.HavenProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitHavenProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Arrived!=null)Reject(r,e with {Arrived=false});
            if(e.Escort!=null)Reject(r,e with {Escort=null});
            if(e.Sync!=null)Reject(r,e with {Sync=false});
            if(p.Id==69970 && e.Row.Stage==3){
                foreach(var a in p.Incidental)
                    Reject(r,e with {Row=e.Row with {Slot=a[0],Kind=a[1],Actor=a[2],Level=a[3]}});
            }
            Reject(r,e with {StageComplete=!e.StageComplete});Reject(r,e with {StageComplete=null});
            Reject(r,e with {Row=e.Row with {Actor=-1}});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        var groups=rows.GroupBy(x=>x.Stage).ToList();
        for(int i=0;i<groups.Count-1;i++){
            var x=groups[i].ElementAt(groups[i].Count()==1?0:(run-2)/2);
            var e=V(x);
            if(x.Actor is 2012151 or 2012153)e=e with {Arrived=true};
            if(p.Id==69972)e=e with {Escort=76,Sync=i==0?true:null};
            Step(e,groups[i+1].Key);
        }
        using(var r=Open()){
            Reject(r,claim with {Menu=0});Reject(r,claim with {Menu=3});Reject(r,claim with {Film=0});Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            if(p.Id==69970){var skip=Op();Check(!Retry(()=>r.QuestAccept(skip,69972,plans.Last().Issuer)).Accepted,"skip 69971");}
            Reject(r,claim);Check(Snapshot(r).Gil==balance,"gil");

        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record HavenProofPlan(int Id,int Issuer,int Gil,int[][] Rows,HavenProofItem[] Items,int[][] Incidental);
record HavenProofItem(int Id,int Count,bool Hq);
