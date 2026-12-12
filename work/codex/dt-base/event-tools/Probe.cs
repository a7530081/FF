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
var plans=JsonSerializer.Deserialize<EventToolsProofPlan[]>(File.ReadAllBytes("eventtoolsproof.json"))!;
int high=0;
const int first=70473;
for(int run=0;run<6;run++){
    foreach(var firstId in new[]{first,70475,70479}){
    if(firstId==first && run>0 || firstId==70475 && run>=2)continue;

    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"eventtoolsproof-{firstId}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachEventToolsProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,firstId-1,firstId==70479?99:98);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(p=>p.Id==firstId)){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.EventToolsProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=-1;
        bool hq=false;
        int item=p.Id==70475?43521:43520;
        int Contents(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq==hq).Sum(x=>x.Quantity);
        int Other(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq!=hq).Sum(x=>x.Quantity);
        int prior,other;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Contents(r);other=Other(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.EventToolsProofReceipt V(R.EventToolsProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.EventToolsProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitEventToolsProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.EventToolsProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Film=p.Id switch {70473=>"3361",70479=>"3373",_=>null},Phase=p.Id==70479?true:null,Item=p.Id==70475?2003577:null,Qty=p.Id==70475?1:null};
        void Step(R.EventToolsProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitEventToolsProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Item!=null){Reject(r,e with {Item=0});Reject(r,e with {Qty=3});}
            if(e.Used!=null){Reject(r,e with {Used=false});Reject(r,e with {Item=2003560});}
            if(e.Phase!=null)Reject(r,e with {Phase=null});
            if(e.Qty==2)Reject(r,e with {Qty=1});
            if(e.Kills!=null)Reject(r,e with {Kills=e.Kills+1});
            if(e.Defeated!=null){
                Reject(r,e with {Defeated=false});

            }
            if(e.Source!=null)Reject(r,e with {Source=0});
            if(e.Film!=null)Reject(r,e with {Film="wrong"});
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
            bool combat=p.Id==70475 && group[0].Stage==5;
            if(combat){
                using var t=Open();Reject(t,V(group[1]) with {Kills=0,Defeated=true,StageComplete=false});
            }
            int total=group.Count;
            combo=run;
            for(int j=0;j<total;j++){
                int idx=combat && j==0?0:combo%group.Count;
                if(!combat || j>0)combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                bool done=group.Count==0;
                var e=V(x) with {Count=j,StageComplete=done};
                if(combat)e=e with {Kills=Math.Max(0,j-1),Defeated=j>0?true:null};
                if(p.Id==70473){
                    if(x.Stage==1)e=e with {Source=1186,Film="3360"};
                    if(x.Stage==2)e=e with {Source=1207};
                    if(x.Stage==3)e=e with {Item=2003579,Qty=2};
                    if(x.Stage==4)e=e with {Item=2003561,Used=true};
                    if(x.Stage==5)e=e with {Item=2003560,Qty=1,Source=1186};
                }
                if(p.Id==70475 && x.Stage==1)e=e with {Phase=true};
                if(p.Id==70475 && x.Stage==3)e=e with {Phase=true,Film="3362"};
                if(p.Id==70479 && x.Stage==2)e=e with {Source=1186};
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Source=0});
            Reject(r,claim with {Phase=claim.Phase==null?true:null});
            Reject(r,claim with {Qty=2});Reject(r,claim with {Item=0});
            Reject(r,claim with {Film="wrong"});Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Contents(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;if(hq)high++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Other(r)==other,"quality");Check(Snapshot(r).Gil==balance && Contents(r)==prior+(p.Id==70479?0:1),"gil and item");

        }
    }
}
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record EventToolsProofPlan(int Id,int Issuer,int Gil,int[][] Rows,int[][] Plan,EventToolsProofItem[] Items);
record EventToolsProofItem(int Id,int Count,bool Hq);
