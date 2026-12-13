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
var plans=JsonSerializer.Deserialize<MemoryGatesProofPlan[]>(File.ReadAllBytes("memorygatesproof.json"))!;
int high=0,mealCount=0;
const int first=70484;
foreach(bool mealHq in new[]{false,true})for(int run=0;run<24;run++){
    foreach(var firstId in new[]{first,70486}){
    if(firstId==first && run>0)continue;

    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"memorygatesproof-{firstId}-{run}-{mealHq}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachMemoryGatesProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,firstId-1,99);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(p=>(p.Id==first)==(firstId==first))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.MemoryGatesProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Id==70487?run/6:-1;
        bool hq=p.Id==70484 && mealHq;
        int item=pick<0?44097:p.Items[pick].Id;
        int Contents(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq==hq).Sum(x=>x.Quantity);
        int Other(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq!=hq).Sum(x=>x.Quantity);
        int prior,other;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Contents(r);other=Other(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.MemoryGatesProofReceipt V(R.MemoryGatesProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.MemoryGatesProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitMemoryGatesProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.MemoryGatesProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==70484)claim=claim with {Quality=new(new(k.Quest,k.Attempt,k.Actor,claim.Event,-1),new(44097,1,mealHq?1:3,2,mealHq?4:2),true,false,true)};
        claim=claim with {Film=p.Id switch {70484=>"3382,3383,3384,3385",70486=>"3387,3388,3389",_=>"3390,3391"},Phase=p.Id==70487?true:null};
        void Step(R.MemoryGatesProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitMemoryGatesProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Item!=null){Reject(r,e with {Item=0});Reject(r,e with {Qty=3});}
            if(e.Phase!=null)Reject(r,e with {Phase=null});
            if(e.Kills!=null)Reject(r,e with {Kills=e.Kills+1});
            if(e.Defeated!=null){
                Reject(r,e with {Defeated=false});
                Reject(r,e with {Row=e.Row with {Kind=e.Row.Kind==5?9:5}});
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
            bool combat=p.Id==70486 && group[0].Stage==2 || p.Id==70487 && group[0].Stage==4;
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
                if(p.Id==70486 && x.Stage==3)e=e with {Item=2003504,Qty=1};
                if(p.Id==70486 && x.Stage is 1 or 3 or 5 || p.Id==70487 && x.Actor==1047889)e=e with {Phase=true};
                if(p.Id==70484)e=e with {Source=x.Stage switch {1=>1185,2=>1189,4=>1222,_=>null}};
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
            if(claim.Quality is {} quality){
                foreach(var wrong in new R.Meal70484?[]{null,quality with {Settled=false},quality with {Cancelled=null},
                    quality with {Inventory=new(44097,1,2,2,3)},quality with {Inventory=new(44097,1,1,2,2)},
                    quality with {Isolated=false},quality with {Context=quality.Context with {Choice=0}}}){
                    var ticket=Op();
                    var bad=wrong==null?null:wrong with {Context=wrong.Context with {Operation=ticket.Id}};
                    Check(!Send(r,claim with {Event=ticket.Id,Quality=bad}).Accepted,"invalid proof");denied++;
                }
                if(mealHq)mealCount++;
            }
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;if(hq)high++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Other(r)==other,"quality");Check(Snapshot(r).Gil==balance && Contents(r)==prior+(pick<0?(p.Id==70484?2:0):p.Items[pick].Count),"gil and item");

        }
    }
}
}
Console.WriteLine(JsonSerializer.Serialize(new{mealCount,checks,denied,paid,high,retries}));
record MemoryGatesProofPlan(int Id,int Issuer,int Gil,int[][] Rows,int[][] Plan,MemoryGatesProofItem[] Items);
record MemoryGatesProofItem(int Id,int Count,bool Hq);
