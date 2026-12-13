#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.StoryDuty;
using P=Reimagined.Runs.PhysicalDuty;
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
var plans=JsonSerializer.Deserialize<SuppliesProofPlan[]>(File.ReadAllBytes("suppliesproof.json"))!;
int high=0;
var later=JsonSerializer.Deserialize<R.LaterTalkPath>(File.ReadAllBytes("talk.json"))!;
void No(QuestOutcome a){Check(!a.Accepted && a.Reward==null,"unexpected credit");denied++;}
void Hold(S.Ack a){Check(!a.Accepted && a.Checkpoint==null,"unexpected win");denied++;}
var left=new HashSet<(int,int)>();
var right=new HashSet<(int,int)>();
using(var r=new R(jobs,Path.GetFullPath("off.json"))){
    r.AttachItems(items,starter);r.AttachQuests(book);r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),70212,90);
    Check(r.QuestAccept(Op(),70213,1037646).Entry?.Seq==1,"off offer");
    Check(r.QuestTalk(Op(),70213,1041091).Entry?.Seq==2,"off talk");
}
for(int index=0;index<75;index++){
    R.RouteLedger? host=null;
    R.LaterTalkObservation? trace=null;
    int choice=index%3;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"route-{index}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);
        svc.AttachSuppliesProof(true);svc.AttachGolbezRoute(true);
        svc.AttachRouteLedger((o,c,q)=>host);svc.AttachLaterTalk((k,s)=>trace);
        return svc;
    }
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");
        r.BeforeContactChain(Op(),70211,90);
        balance=Snapshot(r).Gil;
    }
    void Supply(int firstId,int run){
    foreach(var p in plans.Where(p=>p.Id==firstId)){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.SuppliesProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Id==70273?-1:run%5;
        bool hq=pick>=0 && p.Items[pick].Hq;
        int item=pick<0?36059:p.Items[pick].Id;
        int Contents(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq==hq).Sum(x=>x.Quantity);
        int Other(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq!=hq).Sum(x=>x.Quantity);
        int prior,other;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Contents(r);other=Other(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.SuppliesProofReceipt V(R.SuppliesProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.SuppliesProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitSuppliesProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.SuppliesProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id!=70273)claim=claim with {Scene=7,Menu=p.Id==70212?run/10+1:run/5+1,Film=p.Id==70212?"2980,2981":"3049,3050"};
        void Step(R.SuppliesProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitSuppliesProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Source!=null)Reject(r,e with {Source=null});
            if(e.Item!=null)Reject(r,e with {Item=0});
            if(e.Used!=null){Reject(r,e with {Used=false});Reject(r,e with {Row=e.Row with {Level=9836075}});}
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
            combo=run;
            for(int j=0;j<total;j++){
                int idx=combo%group.Count;
                combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                bool done=group.Count==0;
                var e=V(x) with {Count=j,StageComplete=done};
                if(p.Id==70212)e=e with {Source=x.Stage==1?958:x.Stage==2?963:null};
                if(p.Id==70273 && x.Stage==1)e=e with {Source=962};
                if(p.Id==70271 && x.Stage is 2 or 3)e=e with {Item=2003461,Used=x.Stage==3?true:null};
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Menu=0});Reject(r,claim with {Menu=6});Reject(r,claim with {Scene=0});
            if(claim.Source!=null)Reject(r,claim with {Source=0});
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
            Reject(r,claim);Check(Other(r)==other,"quality");Check(Snapshot(r).Gil==balance && Contents(r)==prior+(pick<0?0:p.Items[pick].Count),"gil and item");

        }
    }
}

    Supply(70212,index/3%20);
    {
        var k=new R.RouteKey("offline","10",70213,index+1);
        R.SceneVisit Visit(R.SceneActor actor,int scene)=>new(k,actor,new(scene,[],[],[]),null,true,true,true,false);
        var take=new R.OpeningVisit(Visit(new(1037646,8866625,957,null),1),null,null,0,true,true,null);
        host=new(k,0,null,null,null);
        using(var r=Open()){
            No(r.QuestAccept(Op(),70213,1037646));
            No(r.TakeGolbez(Op(),k,take,true));
            No(r.TakeGolbez(Op(),k,take,false,true));
            No(r.TakeGolbez(Op(),k,take with {Visit=take.Visit with {Target=take.Visit.Target with {Slot=8}}},true,true));
            var ok=r.TakeGolbez(Op(),k,take,true,true);
            Check(ok.Entry?.Seq==1,"take "+ok.Reason);
        }
        R.GolbezContact Talk(R.GolbezContact? prior){
            int stage=prior==null?1:2;
            var op=Op();
            host=new(k,stage,null,null,null);
            var v=prior==null?Visit(new(1041091,8994064,957,0),2):Visit(new(1037697,8866699,957,2),4);
            var e=new R.GolbezContact(v,0,false,prior==null?null:true,op.Id);
            using var r=Open();
            No(r.QuestTalk(Op(),70213,v.Target.Npc));
            No(r.GolbezTalk(op,k,e,prior));
            No(r.GolbezTalk(op,k,e with {Flag=true},prior,true));
            No(r.GolbezTalk(op,k,e with {AL=1},prior,true));
            No(r.GolbezTalk(op,k,e with {Answer=false},prior,true));
            No(r.GolbezTalk(op,k,e with {Visit=v with {Cast=new(9,[],[],[])}},prior,true));
            if(prior!=null){
                var bad=Op();
                No(r.GolbezTalk(bad,k,e with {Id=bad.Id},prior with {Id="other"},true));
            }
            var ok=r.GolbezTalk(op,k,e,prior,true);
            Check(ok.Entry?.Seq==stage+1,"contact "+ok.Reason);
            return e;
        }
        var first=Talk(null);
        var second=Talk(first);
        var prompt=new P.Open(8,"LogMessageContentOpen",20086,1156);
        var move=Op();
        var entry=new R.GolbezEntry(first,second,957,1125,9620424,1,5020000,5,1,false,true,[7,8],[2982],true,prompt,move.Id);
        host=new(k,3,null,null,null);
        using(var r=Open()){
            No(r.GolbezEnter(move,k,entry));
            foreach(var bad in new[]{entry with {Source=1125},entry with {Zone=1095},entry with {Slot=13},
                entry with {Set=true},entry with {Dispatched=null},entry with {Scenes=[8,7]},entry with {Movies=[]},
                entry with {Level=9618770},entry with {Prompt=prompt with {Scene=7}},entry with {Second=second with {Id="stale"}}}){
                var o=Op();No(r.GolbezEnter(o,k,bad with {Id=o.Id},true));
            }
            var ok=r.GolbezEnter(move,k,entry,true);
            Check(ok.Entry?.Seq==4,"move "+ok.Reason);
        }
        using(var r=Open())Check(r.GolbezEnter(move,k,entry,true).Accepted,"move retry");
        var active=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,101);
        var t=new S.Ticket(active,4,886,20086,1095);
        host=new(k,4,t,null,null);
        var fight=new R.GolbezFight(entry,new(t,t,new(1125,9618770,2013240,854657,0,1900821),true,true,true,true,1095),
            new(k.Owner,k.Actor,k.Attempt,k.Quest,4,prompt,true),new(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",9,true,true,false));
        S.Win win;
        using(var r=Open()){
            Hold(r.GolbezWon(Op(),k,fight));
            Hold(r.GolbezWon(Op(),k,fight with {Arrival=entry with {Id="stale"}},true));
            Hold(r.GolbezWon(Op(),k,fight with {Door=fight.Door with {Interacted=false}},true));
            Hold(r.GolbezWon(Op(),k,fight with {Display=fight.Display with {Seen=false}},true));
            Hold(r.GolbezWon(Op(),k,fight with {Result=fight.Result with {Won=false}},true));
            var ok=r.GolbezWon(Op(),k,fight,true);
            Check(ok.Entry?.Seq==5 && ok.Checkpoint!=null,"victory "+ok.Reason);
            win=ok.Checkpoint!;
        }
        var leave=Op();
        var back=new R.GolbezReturn(fight,win,new(active,5,13,1,5020000,957,1,false,true,null),9618794,15,[2983,2984,2985],true,leave.Id);
        host=new(k,5,t,win,null);
        using(var r=Open()){
            Hold(r.GolbezBack(leave,k,back));
            foreach(var bad in new[]{back with {Movies=[2983,2985]},back with {Scene=16},back with {Ended=null},
              back with {Back=back.Back with {Territory=1125}},back with {Fight=fight with {Arrival=entry with {Id="other"}}}}){
                var o=Op();Hold(r.GolbezBack(o,k,bad with {Id=o.Id},true));
            }
            var ok=r.GolbezBack(leave,k,back,true);
            Check(ok.Entry?.Seq==255,"return "+ok.Reason);
        }
        var pay=Op();
        var visit=Visit(new(1044291,9553602,957,14),16);
        var proof=new R.SingleSlotProof(k,pay.Id,visit.Target,16,true,false,false,true,false,null,choice,33918+choice,false,
            1,2,3,4,5,6,[],[]);
        host=new(k,255,t,win,back.Id);
        InventorySnapshot before;
        using(var r=Open()){
            before=Snapshot(r);
            No(r.QuestComplete(Op(),70213,1044291,choice));
            No(r.GolbezReport(pay,k,back,visit,choice,(_,_)=>proof));
            No(r.GolbezReport(pay,k,back,visit,choice,(_,_)=>proof with {DefaultHandled=null},true));
            No(r.GolbezReport(pay,k,back,visit,choice,(_,_)=>proof with {High=true},true));
            No(r.GolbezReport(pay,k,back,visit,choice,(_,_)=>proof with {Item=33917},true));
            No(r.GolbezReport(pay,k,back,visit,3,(_,_)=>proof,true));
            No(r.GolbezReport(Op(),k,back with {Level=9620424},visit,choice,(_,id)=>proof with {Operation=id},true));
            Check(Snapshot(r).Gil==balance,"early payout");
            var ok=r.GolbezReport(pay,k,back,visit,choice,(_,_)=>proof,true);
            Check(ok.Cleared && ok.Reward?.Gil==4235,"pay "+ok.Reason);
            paid++;balance+=4235;
        }
        using(var r=Open()){
            Check(r.GolbezReport(pay,k,back,visit,choice,(_,_)=>proof,true).Accepted,"retry");
            No(r.GolbezReport(Op(),k,back,visit,choice,(_,id)=>proof with {Operation=id},true));
            var after=Snapshot(r);
            Check(after.Gil==balance,"balance");
            foreach(int item in new[]{33918,33919,33920})foreach(bool highQuality in new[]{false,true}){
                int Qty(InventorySnapshot inv)=>inv.Slots.Where(x=>x.ItemId==item && x.Hq==highQuality).Sum(x=>x.Quantity);
                Check(Qty(after)-Qty(before)==(item==proof.Item && !highQuality?1:0),"quality");
            }
        }
    }
    {
        var k=new R.RouteKey("offline","10",70214,index+1);
        foreach(var s in later.Steps){
            int stage=s.Stage;
            host=new(k,stage,null,null,null);
            bool end=stage==255;
            int? pick=end?-1:null;
            var visit=new R.SceneVisit(k,s.Actor,new(s.Scenes[^1],s.Bound,s.Made,s.Movies),null,true,true,true,false);
            var good=new R.LaterTalkObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
                s.Has?0:null,s.Gate?true:null,s.Has?false:null,null,pick,end?true:null,end?true:null);
            var op=Op();
            using(var r=Open()){
                trace=good;
                No(r.LaterTalkVisit(op,k,stage,visit,null,pick));
                foreach(var bad in new[]{good with {Confirmed=false},good with {Cancelled=true},good with {Films=[2988]},good with {Arrived=null}}){
                    trace=bad;No(r.LaterTalkVisit(op,k,stage,visit,null,pick,true));
                }
                trace=good;
                if(stage==0)No(r.LaterTalkVisit(op,k,stage,visit with {Target=s.Actor with {Slot=14}},null,pick,true));
                var ok=r.LaterTalkVisit(op,k,stage,visit,null,pick,true);
                Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==1274:ok.Entry?.Seq==(stage==0?1:255)),"next "+stage+" "+ok.Reason);
                if(end){paid++;balance+=1274;}
            }
            using(var r=Open()){
                Check(r.LaterTalkVisit(op,k,stage,visit,null,pick,true).Accepted,"follow retry");
                Check(Snapshot(r).Gil==balance,"follow balance");
            }
        }
    }
    Supply(70271,index/3);
    using(var r=Open()){
        var log=r.GetQuestSnapshot(Op());
        Check(new[]{70212,70213,70214,70271}.All(id=>log.Completed.Contains(id)) && !log.Active.Any(),"chain");
        Check(Snapshot(r).Gil==balance,"last balance");
        left.Add((index/3%20,choice));right.Add((index/3,choice));
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries,first=left.Count,last=right.Count}));
record SuppliesProofPlan(int Id,int Issuer,int Gil,int[][] Rows,int[][] Plan,SuppliesProofItem[] Items);
record SuppliesProofItem(int Id,int Count,bool Hq);
