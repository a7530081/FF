#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"skyarrival-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.SkyArrivalPath[]>(File.ReadAllText("skyarrival.json"))!;
int serial=0,birdPaid=0;
void Hold(S.Ack r){Check(!r.Accepted && r.Checkpoint==null && r.Entry==null,"duty changed");denied++;}
using(var plain=new R(jobs,Path.GetFullPath("off.json"))){
    plain.AttachItems(items,starter);plain.AttachQuests(book);
    plain.CreateCharacter(Op(),"GLA");plain.BeforeContactChain(Op(),69972,87);
    Check(plain.QuestAccept(Op(),69973,1040152).Entry?.Seq==1,"off accept");
    Check(plain.QuestTalk(Op(),69973,1040154).Entry?.Seq==2,"off talk");
}
void Replay(R.SkyArrivalPath path,int pick,int answer,int order,int missing=0){
    var steps=path.Steps.ToArray();
    serial++;
    R.RouteLedger? host=null;
    R.SkyArrivalObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"skyarrival-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachBirdRoute(true);
        svc.AttachSkyArrival((x,s)=>trace);
        return svc;
    }
    long balance;
    {
    long start;
    var k=new R.RouteKey("offline","10",69973,100+serial);
    host=new(k,0,null,null,null);
    var first=new R.OpeningVisit(new(k,new(1040152,8962237,961,null),new(1,[new(1040151,8962236,961,0),new(1040153,8962238,961,1)],[],[]),0,true,true,true,false),0,false,0,true,true,null);
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),69972,87);
        No(svc.QuestAccept(Op(),69973,1040152));
        No(svc.TakeBird(Op(),k,first,true));
        No(svc.TakeBird(Op(),k,first,false,true));
        No(svc.TakeBird(Op(),k,first with {Accepted=null},true,true));
        var ok=svc.TakeBird(Op(),k,first,true,true);
        Check(ok.Accepted && ok.Entry?.Seq==1,"offer "+ok.Reason);
    }
    var prompt=new P.Open(4,"LogMessageContentOpen",82,999);
    host=new(k,1,null,null,null);
    var talk=new R.SceneVisit(k,new(1040154,8962240,961,2),new(4,[new(1040155,8962241,961,3),new(1040156,8962242,961,4),new(1040157,8962243,961,5)],[1038061],[]),0,true,true,true,false);
    using(var s=Open()){
        No(s.QuestTalk(Op(),69973,1040154));
        No(s.BirdTalk(Op(),k,talk,0,false,prompt));
        No(s.BirdTalk(Op(),k,talk,0,false,null,true));
        No(s.BirdTalk(Op(),k,talk,0,true,prompt,true));
        No(s.BirdTalk(Op(),k,talk,1,false,prompt,true));
        No(s.BirdTalk(Op(),k,talk with {Cast=new(6,[],[],[])},0,false,prompt,true));
        No(s.BirdTalk(Op(),k,talk with {Target=talk.Target with {Slot=7}},0,false,prompt,true));
        var ok=s.BirdTalk(Op(),k,talk,0,false,prompt,true);
        Check(ok.Accepted && ok.Entry?.Seq==2,"talk "+ok.Reason);
    }
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,606);
    var t=new S.Ticket(a,2,787,82,974);
    var entry=new P.Entry(t,t,new(961,8962246,2012172,854435,0,1900787),true,true,true,true,974);
    var show=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,2,prompt,true);
    var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",13,true,true,false);
    var marks=Enumerable.Range(0,6).Select(i=>new E.Mark(t,30,i,30300+i,true)).ToArray();
    var boss=new E.Actor(t,907,10399,13450);
    var evidence=new E.Evidence(marks,new(boss,boss,true),verdict);
    host=new(k,2,t,null,null);
    S.Win win;
    using(var s=Open()){
        Hold(s.BirdWon(Op(),k,entry,show,evidence));
        Hold(s.BirdWon(Op(),k,entry with {Object=entry.Object with {Zone=974}},show,evidence,true));
        Hold(s.BirdWon(Op(),k,entry,show,null,true));
        Hold(s.BirdWon(Op(),k,entry,null,evidence,true));
        Hold(s.BirdWon(Op(),k with {Attempt=33},entry,show,evidence,true));
        foreach(var bad in new[]{evidence with {Marks=marks[..5]},evidence with {Marks=marks.Reverse().ToArray()},
          evidence with {Last=new(boss,boss with {RuntimeId=99},true)},evidence with {Last=new(boss,boss,false)},
          evidence with {Last=new(boss with {BaseId=0},boss with {BaseId=0},true)}})
            Hold(s.BirdWon(Op(),k,entry,show,bad,true));
        for(int j=0;j<6;j++){
            var copy=marks.ToArray();copy[j]=copy[j] with {Completed=false};
            Hold(s.BirdWon(Op(),k,entry,show,evidence with {Marks=copy},true));
        }
        var ok=s.BirdWon(Op(),k,entry,show,evidence,true);
        Check(ok.Accepted && ok.Entry?.Seq==3 && ok.Checkpoint!=null,"won "+ok.Reason);
        win=ok.Checkpoint!;
    }
    var arrival=new S.Arrival(a,3,25,1,5020000,961,1,false,true,0);
    var other=boss with {RuntimeId=908};
    var swapped=evidence with {Last=new(other,other,true)};
    Check(E.Consistent(a,2,swapped,true)==true,"alternate complete trace");
    var back=Op();
    host=new(k,3,t,win,null);
    using(var s=Open()){
        Hold(s.BirdBack(Op(),k,win,evidence,arrival,8962250,26,[2682,2683],true));
        Hold(s.BirdBack(Op(),k,win,evidence,arrival,8962248,26,[2682,2683],true,true));
        Hold(s.BirdBack(Op(),k,win,evidence,arrival with {Slot=7},8962250,26,[2682,2683],true,true));
        Hold(s.BirdBack(Op(),k,win,evidence,arrival,8962250,26,[2683,2682],true,true));
        Hold(s.BirdBack(Op(),k,win,evidence,arrival with {PriorFlag=true},8962250,26,[2682,2683],true,true));
        Hold(s.BirdBack(Op(),k,win,swapped,arrival,8962250,26,[2682,2683],true,true));
        Hold(s.BirdBack(Op(),k,win,null,arrival,8962250,26,[2682,2683],true,true));
        var ok=s.BirdBack(back,k,win,evidence,arrival,8962250,26,[2682,2683],true,true);
        Check(ok.Accepted && ok.Entry?.Seq==255,"back "+ok.Reason);
    }

    var actor=new R.SceneActor(1040159,8962249,961,26);
    var visit=new R.SceneVisit(k,actor,new(27,[],[],[]),null,true,true,true,false);
    var pay=Op();
    var proof=new R.SingleSlotProof(k,pay.Id,actor,27,true,false,false,true,false,null,-1,0,null,1,2,3,4,5,6,[],[]);
    InventorySnapshot before;
    using(var s=Open()){
        No(s.QuestComplete(Op(),69973,1040159,-1));
        before=s.GetInventorySnapshot(Op());
        host=new(k,255,t,win,"fake");
        No(s.BirdReport(Op(),win,evidence,arrival,"fake",k,visit,(_,id)=>proof with {Operation=id},true));
        host=host with {ReturnedId=back.Id};
        No(s.BirdReport(pay,win,evidence,arrival,back.Id,k,visit,(_,_)=>proof));
        No(s.BirdReport(pay,win,evidence,arrival,back.Id,k,visit,(_,_)=>proof with {DefaultHandled=null},true));
        No(s.BirdReport(pay,win,evidence,arrival,back.Id,k,visit,(_,_)=>proof with {Completed=4},true));
        No(s.BirdReport(Op(),win,swapped,arrival,back.Id,k,visit,(_,id)=>proof with {Operation=id},true));
        var ok=s.BirdReport(pay,win,evidence,arrival,back.Id,k,visit,(_,_)=>proof,true);
        Check(ok.Accepted && ok.Cleared,"payment "+ok.Reason);
    }
    using(var s=Open()){
        Check(s.BirdReport(pay,win,evidence,arrival,back.Id,k,visit,(_,_)=>proof,true).Accepted,"repeat");
        No(s.BirdReport(Op(),win,evidence,arrival,back.Id,k,visit,(_,id)=>proof with {Operation=id},true));
        var after=s.GetInventorySnapshot(Op());
        start=after.Gil;
        Check(start-before.Gil==4000 && s.GetQuestSnapshot(Op()).Completed.Contains(69973),"balance");
        Check(!s.GetQuestSnapshot(Op()).Active.Any(),"automatic acceptance");
        birdPaid++;
    }
    balance=start;
    }
    {
    var k=new R.RouteKey("offline","10",path.Id,serial);
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool obj=s.Kind=="interact-eobj",end=stage==255,guard=!end && (s.Has || obj);
        int count=path.Steps.Take(i).Count(x=>x.Stage==stage);
        var (dest,slot)=(path.Id,stage) switch {
            (69893,2)=>(962,9),(69917,2)=>(198,7),(69974,2)=>(844,1),(69988,3)=>(960,43),(70286,2)=>(844,7),_=>(0,0)};
        bool move=dest!=0;

        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.SkyArrivalObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            move?dest:null,move?slot:null,move?true:null,move?true:null,path.Id==69917 && stage==255?[menu!.Value]:null);
        var op=Op();
        using(var svc=Open()){
            void Reject(R.SkyArrivalObservation bad){
                trace=bad;
                No(svc.SkyArrivalVisit(Op(),k,stage,v,menu,choice,true));
            }
            if(good.Visible!=null){
                Reject(good with {Visible=[]});Reject(good with {Visible=null});
                Reject(good with {Visible=[menu!.Value==1?2:1]});
                Reject(good with {Visible=[menu.Value,menu.Value]});
            }
            if(move){
                Reject(good with {Destination=null});Reject(good with {Destination=s.Actor.Area});
                Reject(good with {TransferSlot=null});Reject(good with {TransferSlot=slot+1});
                Reject(good with {Dispatched=false});Reject(good with {ActiveSource=null});
                Reject(good with {Stage=stage-1});
            }else Reject(good with {Destination=418});
            if(obj){
                Reject(good with {Used=false});Reject(good with {Instance=null});Reject(good with {Instance=s.Actor.Level+1});
                Reject(good with {Counter=count+1});
            }
            if(good.Active==true)Reject(good with {Active=null});
            if(missing!=0){Reject(good);return;}
            trace=good;
            No(svc.SkyArrivalVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[..s.Movies,-1]},good with {Counter=count+11},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.SkyArrivalVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=6};No(svc.SkyArrivalVisit(Op(),k,stage,v,6,choice,true));
            trace=good with {Answer=0};No(svc.SkyArrivalVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.SkyArrivalVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.SkyArrivalVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.SkyArrivalVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.SkyArrivalVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.SkyArrivalVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                No(svc.SkyArrivalVisit(Op(),k,stage,v,menu,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            foreach(int item in path.Fixed){
                var slots=inv.Slots.Where(a=>a.ItemId==item);
                Check(slots.All(a=>!a.Hq) && slots.Sum(a=>a.Quantity)==(end?1:0),"fixed");
            }
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
    using(var final=Open()){
        var log=final.GetQuestSnapshot(Op());
        Check(log.Completed.Contains(69973) && log.Completed.Contains(69974) && !log.Active.Any(),"chain");
    }
    }
}
foreach(var p in paths){
    for(int order=0;order<(1);order++)
      for(int a=0;a<p.Steps.Aggregate(1,(n,s)=>n*Math.Max(1,s.Menu));a++)
        if(p.Options.Length==0)Replay(p,-1,a,order);
        else for(int i=0;i<p.Options.Length;i++)Replay(p,i,a,order);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,birdPaid,routes=paths.Length}));
