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
var plans=JsonSerializer.Deserialize<PatrolProofPlan[]>(File.ReadAllBytes("patrolproof.json"))!;
int high=0;
const int first=69924;
for(int run=0;run<145;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"patrolproof-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachPatrolProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run<120?69923:69926,83);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>(t.Id==69927)==(run>=120))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.PatrolProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=-1;


        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.PatrolProofReceipt V(R.PatrolProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.PatrolProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitPatrolProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.PatrolProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Film=p.Id==69924?2631:p.Id==69927?2632:null,Menu=p.Id==69925?run%2+1:null};
        void Step(R.PatrolProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitPatrolProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Defeated!=null)Reject(r,e with {Defeated=false});
            Reject(r,e with {Menu=1});
            if(e.Found!=null){Reject(r,e with {Found=null});Reject(r,e with {Found=!e.Found});}
            if(e.Item!=null){Reject(r,e with {Item=0});Reject(r,e with {Qty=0});}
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
            bool combat=group.Any(v=>v.Kind==5);
            if(combat){
                using var r=Open();
                Reject(r,V(group[1]) with {Defeated=true,StageComplete=false});
            }
            int total=group.Count;
            bool search=group[0].Kind==8;
            if(search)total=1+(run-120)/5;
            combo=p.Id==69925?run:run>>(group[0].Stage switch {1=>0,3=>1,_=>2});
            for(int j=0;j<total;j++){
                int idx=search?group.FindIndex(z=>z.Bit==(run+j)%5+1):combat && j==0?0:combo%group.Count;
                if(!combat || j!=0)combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                bool done=j+1==total;
                var e=V(x) with {Count=j,StageComplete=done};
                if(x.Kind==5)e=e with {Defeated=true};
                if(search)e=e with {Item=2003229,Qty=1,Found=done};
                if(p.Id==69927 && x.Stage==3)e=e with {Item=2003230,Qty=1};
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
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
            if(p.Id==69925){var skip=Op();Check(!Retry(()=>r.QuestAccept(skip,69927,plans.Last().Issuer)).Accepted,"missing 69926");}
            Reject(r,claim);Check(Snapshot(r).Gil==balance,"gil");

        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record PatrolProofPlan(int Id,int Issuer,int Gil,int[][] Rows,PatrolProofItem[] Items);
record PatrolProofItem(int Id,int Count,bool Hq);
