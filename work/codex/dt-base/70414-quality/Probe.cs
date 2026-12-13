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
var plans=JsonSerializer.Deserialize<RouteJoinProofPlan[]>(File.ReadAllBytes("routejoinproof.json"))!;
int high=0,mealCount=0;
foreach(var plan in plans){
    int firstId=plan.Id;
    foreach(bool mealHq in new[]{false,true})for(int run=0;run<(firstId==70414?4:1);run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"routejoinproof-{firstId}-{run}-{mealHq}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachRouteJoinProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        int[] completed=firstId!=70414?[firstId-1]:run switch {0=>[70406,70413],1=>[70406],2=>[70413],_=>[]};
        var seed=Op();Retry(()=>{r.BeforeRouteJoin(seed,firstId==70414?91:92,completed);return true;});
        if(run>0){
            var early=Op();
            var blocked=Retry(()=>r.QuestAccept(early,firstId,plan.Issuer));
            Check(!blocked.Accepted && blocked.Reason=="prerequisite","partial "+blocked.Reason);
            denied++;continue;
        }
        balance=Snapshot(r).Gil;
    }
    foreach(var p in new[]{plan}){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.RouteJoinProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=-1;
        bool hq=p.Id==70414 && mealHq;
        int item=p.Id switch {70414=>44074,70417=>43488,_=>43489};
        int Contents(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq==hq).Sum(x=>x.Quantity);
        int Other(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq!=hq).Sum(x=>x.Quantity);
        int prior,other;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Contents(r);other=Other(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.RouteJoinProofReceipt V(R.RouteJoinProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.RouteJoinProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitRouteJoinProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.RouteJoinProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==70414)claim=claim with {Quality=new(new(k.Quest,k.Attempt,k.Actor,claim.Event,-1),new(44074,1,mealHq?1:3,2,mealHq?4:2),true,false,true)};
        claim=claim with {Film=p.Id switch {70417=>"3290",70420=>"3294,3295",_=>null}};
        void Step(R.RouteJoinProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitRouteJoinProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Item!=null)Reject(r,e with {Item=null});
            if(e.Range!=null)Reject(r,e with {Range=0});
            if(e.Phase!=null)Reject(r,e with {Phase=null});
            if(e.Source!=null)Reject(r,e with {Source=0});
            if(e.Obtained!=null){
                Reject(r,e with {Obtained=false});
                foreach(int d in new[]{1,2})Reject(r,e with {Row=e.Row with {Level=e.Row.Level+d,Slot=6+d,Actor=2013599+d}});
            }
            if(p.Id==70420 && e.Row.Stage is 6 or 7)Reject(r,e with {Row=e.Row with {Stage=e.Row.Stage-1,Slot=e.Row.Slot-6}});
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
            int total=group.Count;
            combo=p.Id==70414 && group[0].Stage==3?run/2:run;
            for(int j=0;j<total;j++){
                int idx=combo%group.Count;
                combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                bool done=group.Count==0;
                var e=V(x) with {Count=j,StageComplete=done};
                if(p.Id==70417 && x.Stage is 4 or 5)e=e with {Item=2003483,Obtained=x.Stage==4?true:null};
                if(p.Id==70414 && x.Stage==2)e=e with {Range=10654618};
                if(p.Id==70420 && x.Stage==2)e=e with {Source=1185};
                if((p.Id,x.Stage) is (70414,1) or (70417,3))e=e with {Phase=true};
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Range=0});Reject(r,claim with {Source=0});
            Reject(r,claim with {Film="wrong"});Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Contents(r)==prior,"early");
            if(claim.Quality is {} quality){
                foreach(var wrong in new R.Meal70414?[]{null,quality with {Settled=false},quality with {Cancelled=null},
                    quality with {Inventory=new(44074,1,2,2,3)},quality with {Inventory=new(44074,1,1,2,2)},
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
            Reject(r,claim);Check(Other(r)==other,"quality");Check(Snapshot(r).Gil==balance && Contents(r)==prior+(p.Id==70414?2:1),"gil and item");

        }
    }
}
}
Console.WriteLine(JsonSerializer.Serialize(new{mealCount,checks,denied,paid,high,retries}));
record RouteJoinProofPlan(int Id,int Issuer,int Gil,int[][] Rows,int[][] Plan,RouteJoinProofItem[] Items);
record RouteJoinProofItem(int Id,int Count,bool Hq);
