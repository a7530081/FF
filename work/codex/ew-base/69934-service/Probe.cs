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
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
void Hold(S.Ack r){Check(!r.Accepted && r.Checkpoint==null && r.Entry==null,"duty changed");denied++;}
int wins=0,returned=0,following=0,retries=0;
InventorySnapshot Snapshot(R r){var op=Op();return Retry(()=>r.GetInventorySnapshot(op));}
T Retry<T>(Func<T> f){
    for(int i=0;;i++)try{return f();}catch(IOException ex) when(i<5 && (ex.HResult&65535) is 1175 or 32 or 33){retries++;Thread.Sleep(75*(i+1));}
}
var plans=JsonSerializer.Deserialize<OutpostProofPlan[]>(File.ReadAllBytes("outpostproof.json"))!;
int high=0;
var pairs=new HashSet<string>();
const int first=69933;
using(var plain=new R(jobs,Path.GetFullPath("off.json"))){
    plain.AttachItems(items,starter);plain.AttachQuests(book);
    plain.CreateCharacter(Op(),"GLA");
    plain.BeforeContactChain(Op(),69933,84);
    Check(plain.QuestAccept(Op(),69934,1039987).Entry?.Seq==1,"off accept");
    Check(plain.QuestTalk(Op(),69934,1039987).Entry?.Seq==2,"off talk");
}
for(int run=0;run<12;run++){
    R.RouteLedger? host=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"outpostproof-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachOutpostProof(true);svc.AttachHeroRoute(true);svc.AttachRouteLedger((o,c,q)=>host);return svc;
    }
    long balance;
    var order=new List<int>();
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,69932,84);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.OrderBy(x=>x.Id)){
    if(p.Id==69935){
    {
    var k=new R.RouteKey("offline","10",69934,100+run);
    host=new(k,0,null,null,null);
    var firstVisit=new R.OpeningVisit(new(k,new(1039987,8951784,959,null),new(1,[],[],[]),null,true,true,true,false),null,null,0,true,true,null);
    using(var s=Open()){
        No(s.QuestAccept(Op(),69934,1039987));
        No(s.TakeHero(Op(),k,firstVisit,true));
        No(s.TakeHero(Op(),k,firstVisit,false,true));
        No(s.TakeHero(Op(),k,firstVisit with {Accepted=null},true,true));
        var ok=s.TakeHero(Op(),k,firstVisit,true,true);
        Check(ok.Accepted && ok.Entry?.Seq==1,"offer "+ok.Reason);
    }
    var prompt=new P.Open(5,"LogMessageContentOpen",20080,1005);
    host=new(k,1,null,null,null);
    var ask=new R.SceneVisit(k,new(1039987,8951784,959,0),new(2,[],[],[]),null,true,true,true,false);
    var fly=Op();
    var ride=new R.HeroFlight(k,fly.Id,ask,true,263,true,[8951909,8954115],1039987,true,true,[2,3,4,5],[2642,2643],1028,prompt,true,false);
    using(var s=Open()){
        No(s.QuestTalk(Op(),69934,1039987));
        No(s.HeroTalk(fly,k,(_,_)=>ride));
        No(s.HeroTalk(fly,k,null,true));
        foreach(var bad in new[]{ride with {Yes=false},ride with {Mount=0},ride with {Flying=null},
          ride with {Ask=ask with {Target=ask.Target with {Slot=null}}},ride with {Operation="old"},
          ride with {Paths=[8954115,8951909]},ride with {Hidden=1039988},ride with {FirstDone=false},
          ride with {SecondDone=null},ride with {Scenes=[2,4,5]},ride with {Movies=[2642]},
          ride with {Destination=959},ride with {Cancelled=true},ride with {Prompt=prompt with {Scene=4}}})
            No(s.HeroTalk(fly,k,(_,_)=>bad,true));
        var ok=s.HeroTalk(fly,k,(_,_)=>ride,true);
        Check(ok.Accepted && ok.Entry?.Seq==2,"talk "+ok.Reason);
    }
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,606);
    var t=new S.Ticket(a,2,802,20080,992);
    var entry=new P.Entry(t,t,new(1028,8981081,2012122,854542,0,1900802),true,true,true,true,992);
    var show=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,2,prompt,true);
    var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",1,true,true,false);
    host=new(k,2,t,null,null);
    S.Win win;
    using(var s=Open()){
        Hold(s.HeroWon(Op(),k,entry,show,verdict));
        Hold(s.HeroWon(Op(),k,entry with {Object=entry.Object with {Zone=992}},show,verdict,true));
        Hold(s.HeroWon(Op(),k,entry,show,null,true));
        Hold(s.HeroWon(Op(),k,entry,null,verdict,true));
        Hold(s.HeroWon(Op(),k with {Attempt=33},entry,show,verdict,true));
        var ok=s.HeroWon(Op(),k,entry,show,verdict,true);
        Check(ok.Accepted && ok.Entry?.Seq==3 && ok.Checkpoint!=null,"won "+ok.Reason);
        win=ok.Checkpoint!;
    }
    var arrival=new S.Arrival(a,3,3,1,5020000,959,1,false,true,null);
    var back=Op();
    host=new(k,3,t,win,null);
    using(var s=Open()){
        Hold(s.HeroBack(Op(),k,win,arrival,8952030,7,[2644,2645],true));
        Hold(s.HeroBack(Op(),k,win,arrival,8952019,7,[2644,2645],true,true));
        Hold(s.HeroBack(Op(),k,win,arrival with {Slot=7},8952030,7,[2644,2645],true,true));
        Hold(s.HeroBack(Op(),k,win,arrival,8952030,7,[2645,2644],true,true));
        Hold(s.HeroBack(Op(),k,win,arrival with {PriorFlag=true},8952030,7,[2644,2645],true,true));
        var ok=s.HeroBack(back,k,win,arrival,8952030,7,[2644,2645],true,true);
        Check(ok.Accepted && ok.Entry?.Seq==255,"back "+ok.Reason);
    }

    var actor=new R.SceneActor(1039989,8952027,959,4);
    var visit=new R.SceneVisit(k,actor,new(8,[],[],[]),null,true,true,true,false);
    var pay=Op();
    var proof=new R.SingleSlotProof(k,pay.Id,actor,8,true,false,false,true,false,null,-1,0,null,1,2,3,4,5,6,[],[]);
    var next=k with {Quest=69935,Attempt=run+1};
    var briefing=new R.OpeningVisit(new(next,actor with {Slot=null},new(1,[],[],[]),null,true,true,true,false),null,null,0,true,true,null);
    InventorySnapshot before;
    using(var s=Open()){
        host=new(next,0,null,null,null);
        No(s.TakeOutpostBriefing(Op(),next,briefing,true,true,true,true));
        No(s.QuestComplete(Op(),69934,1039989,-1));
        before=s.GetInventorySnapshot(Op());
        host=new(k,255,t,win,"fake");
        No(s.HeroReport(Op(),win,arrival,"fake",k,visit,(_,id)=>proof with {Operation=id},true));
        host=host with {ReturnedId=back.Id};
        No(s.HeroReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof));
        No(s.HeroReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof with {DefaultHandled=null},true));
        No(s.HeroReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof with {Completed=4},true));
        var ok=s.HeroReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof,true);
        Check(ok.Accepted && ok.Cleared,"payment "+ok.Reason);
    }
    using(var s=Open()){
        Check(s.HeroReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof,true).Accepted,"repeat");
        No(s.HeroReport(Op(),win,arrival,back.Id,k,visit,(_,id)=>proof with {Operation=id},true));
        var after=s.GetInventorySnapshot(Op());
        balance+=3000;
        Check(after.Gil==balance && after.Gil-before.Gil==3000 && s.GetQuestSnapshot(Op()).Completed.Contains(69934),"balance");
        Check(!s.GetQuestSnapshot(Op()).Active.Any(),"automatic acceptance");
        paid++;wins++;returned++;
    }
    host=new(next,0,null,null,null);
    using(var s=Open()){
        No(s.QuestAccept(Op(),69935,1039989));
        No(s.TakeOutpostBriefing(Op(),next,briefing,true,true,true));
        No(s.TakeOutpostBriefing(Op(),next,briefing,false,true,true,true));
        No(s.TakeOutpostBriefing(Op(),next,briefing,true,null,true,true));
        No(s.TakeOutpostBriefing(Op(),next,briefing,true,true,null,true));
        No(s.TakeOutpostBriefing(Op(),next,briefing with {Visit=visit},true,true,true,true));
        foreach(var wrong in new[]{actor,new R.SceneActor(1039987,8951784,959,0),new R.SceneActor(1039988,8952027,959,2)})
            No(s.TakeOutpostBriefing(Op(),next,briefing with {Visit=briefing.Visit with {Target=wrong}},true,true,true,true));
        var ok=s.TakeOutpostBriefing(Op(),next,briefing,true,true,true,true);
        Check(ok.Accepted && ok.Entry?.Seq==1,"next "+ok.Reason);
    }
    using(var s=Open()){
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==1 && s.GetInventorySnapshot(Op()).Gil==balance,"restart");
        following++;
    }
    }
    }
    {
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.OutpostProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=-1;
        int Qty(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==35686 && !x.Hq).Sum(x=>x.Quantity);
        int prior;

        using(var r=Open()){
            var a=Op();if(p.Id!=69935){var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);}prior=Qty(r);
        }
        R.OutpostProofReceipt V(R.OutpostProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.OutpostProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitOutpostProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.OutpostProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Film=p.Id==69933?2641:p.Id==69935?2646:2647,Menu=p.Id==69936?1+run/6:null};
        void Step(R.OutpostProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitOutpostProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Defeated!=null)Reject(r,e with {Defeated=false});
            Reject(r,e with {Menu=1});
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
            combo=run;
            for(int j=0;j<total;j++){
                int idx=combat && j==0?0:combo%group.Count;
                if(!combat || j!=0)combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                bool done=group.Count==0;
                var e=V(x) with {Count=j,StageComplete=done};
                if(x.Kind==5){e=e with {Defeated=true};order.Add(x.Level);}
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Menu=0});Reject(r,claim with {Menu=3});Reject(r,claim with {Film=0});Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance && Qty(r)==prior+(p.Id==69935?1:0),"gil and item");

        }
    }
    }
    using(var s=Open()){
        var log=s.GetQuestSnapshot(Op());
        if(order.Order().SequenceEqual(new[]{8951774,8951775,8951776}))pairs.Add(string.Join(",",order)+"/"+(1+run/6));
        Check(new[]{69933,69934,69935,69936}.All(id=>log.Completed.Contains(id)) && !log.Active.Any(),"chain");
        Check(Snapshot(s).Gil==balance,"final balance");
    }
}
Check(pairs.Count==12,"orders x menus");
Console.WriteLine(JsonSerializer.Serialize(new{pairs=pairs.Count,checks,denied,paid,high,retries,wins,returned,following}));
record OutpostProofPlan(int Id,int Issuer,int Gil,int[][] Rows,OutpostProofItem[] Items);
record OutpostProofItem(int Id,int Count,bool Hq);
