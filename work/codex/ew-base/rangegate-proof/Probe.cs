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
var plans=JsonSerializer.Deserialize<RangeGateProofPlan[]>(File.ReadAllBytes("rangegateproof.json"))!;
int high=0;
const int first=69998;
for(int run=0;run<24;run++){
    foreach(var firstId in new[]{first,70063}){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"rangegateproof-{firstId}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachRangeGateProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,firstId-1,90);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(p=>(p.Id!=70063)==(firstId==first))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.RangeGateProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=-1;
        int Contents(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==44274 && !x.Hq).Sum(x=>x.Quantity);
        int prior;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Contents(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.RangeGateProofReceipt V(R.RangeGateProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.RangeGateProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitRangeGateProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.RangeGateProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Source=p.Id==69999?1027:p.Id==70063?963:null};
        void Step(R.RangeGateProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitRangeGateProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Phase!=null)Reject(r,e with {Phase=null});
            if(e.Source!=null)Reject(r,e with {Source=null});
            if(e.Counter!=null)Reject(r,e with {Counter="wrong"});
            if(e.Effect!=null)Reject(r,e with {Effect=false});
            if(e.Film!=null)Reject(r,e with {Film=0});
            Reject(r,e with {StageComplete=!e.StageComplete});Reject(r,e with {StageComplete=null});
            Reject(r,e with {Row=e.Row with {Actor=-1}});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        var groups=rows.GroupBy(x=>x.Stage).ToList();
        int combo=run;
        for(int index=0;index<groups.Count-1;index++){
            var group=groups[index].ToList();
            int total=group.Count;
            combo=group.Count==6?(run%6)+6*(run/6*29):run;
            for(int j=0;j<total;j++){
                int idx=combo%group.Count;
                combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                bool done=group.Count==0;
                var e=V(x) with {Count=j,StageComplete=done};
                if(p.Id==69999 && x.Stage==3)e=e with {Phase=true};
                if(p.Id==69999 && x.Stage==1)e=e with {Counter=new[]{"UI8DH","UI8CL","UI8AL","UI8BH","UI8BL","UI8CH"}[x.Slot-1]};
                if(p.Id==70063 && x.Stage==1)e=e with {Source=156};
                if(p.Id==70063 && x.Stage==3)e=e with {Counter=new[]{"UI8BL","UI8AL","UI8BH"}[x.Slot-4],Effect=true,Film=2813};
                if(p.Id!=70063 && x.Stage==4){
                    e=e with {Counter=x.Kind==10?"UI8BH":"UI8AL",Source=p.Id==69999 && j==0?960:null,Effect=p.Id==69998 && x.Kind==10?true:null};
                    if(x.Kind==10){
                        using var test=Open();
                        foreach(int other in p.Plan.Skip(1))Reject(test,e with {Row=x with {Level=other}});
                    }
                }
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
        }
        using(var r=Open()){
            if(claim.Source!=null)Reject(r,claim with {Source=0});
            Reject(r,claim with {Film=0});Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Contents(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance && Contents(r)==prior+(p.Id==70063?1:0),"gil and item");

        }
    }
}
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record RangeGateProofPlan(int Id,int Issuer,int Gil,int[][] Rows,int[] Plan,RangeGateProofItem[] Items);
record RangeGateProofItem(int Id,int Count,bool Hq);
