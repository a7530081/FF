#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using L=Reimagined.Runs.RecordedLayout69985;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"orbitobject-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.OrbitObjectPath[]>(File.ReadAllText("orbitobject.json"))!;
int serial=0,layouts=0,doors=0;
var covered=new HashSet<string>();
var layout=JsonSerializer.Deserialize<L.Layout>(File.ReadAllBytes("layout.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
void Hold(S.Ack a){Check(!a.Accepted && a.Checkpoint==null && a.Entry==null,"duty advanced");denied++;}
using(var r=new R(jobs,Path.GetFullPath("off.json"))){
    r.AttachItems(items,starter);r.AttachQuests(book);r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),69984,89);
    Check(r.QuestAccept(Op(),69985,1040478).Entry?.Seq==1,"off offer");
    Check(r.QuestTalk(Op(),69985,1040487).Entry?.Seq==2,"off talk");
}
void Replay(R.OrbitObjectPath path,int pick,int answer,int order,int missing=0){
    var selections=new List<int>();
    var steps=path.Steps.ToArray();
    if(path.Id==69971){
        int selector=order;
        steps=steps.GroupBy(s=>s.Stage).Select(g=>{
            int i=selector%g.Count();selector/=g.Count();return g.ElementAt(i);
        }).ToArray();
    }
    if(path.Id==69926)steps=steps.Where(x=>x.Stage!=4 || x.Actor.Npc==new[]{2012100,2012097,2012098,2012099}[order%4]).ToArray();
    foreach(int seq in new[]{1,2}){
        int first=Array.FindIndex(steps,s=>s.Stage==seq);
        int len=steps.Count(s=>s.Stage==seq);
        int permutation=order;
        for(int j=len;j>1;j--){
            int index=first+permutation%j;permutation/=j;
            (steps[first+j-1],steps[index])=(steps[index],steps[first+j-1]);
        }
    }
    path=path with {Steps=steps};
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.OrbitObjectObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"orbitobject-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachChildrenRoute(true);
        svc.AttachOrbitObject((x,s)=>trace);
        return svc;
    }
    long balance;
    {
    var child=new R.RouteKey("offline","10",69985,1000+serial);
    var cast=new[]{1036118,1036118,1036119,1026569,1026571,1026570,1032779,1036120,1015833};
    var start=new R.OpeningVisit(new(child,new(1040478,8957106,956,null),new(1,
        Enumerable.Range(0,8).Select(i=>new R.SceneActor(1040479+i,8957107+i,956,i)).ToArray(),[],[]),0,true,true,true,false),
        0,false,0,true,true,null);
    host=new(child,0,null,null,null);
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");
        r.BeforeContactChain(Op(),69984,89);
        balance=r.GetInventorySnapshot(Op()).Gil;
        No(r.QuestAccept(Op(),69985,1040478));
        No(r.TakeChildren(Op(),child,start,true));
        No(r.TakeChildren(Op(),child,start with {Flag=true},true,true));
        No(r.TakeChildren(Op(),child,start with {Visit=start.Visit with {Cast=new(1,[],[],[])}},true,true));
        var ok=r.TakeChildren(Op(),child,start,true,true);
        Check(ok.Entry?.Seq==1,"accept "+ok.Reason);
    }
    var prompt=new P.Open(10,"LogMessageContentOpen",81,1000);
    var other=new P.Open(29,"LogMessageContentOpen",20077,1007);
    var begin=new R.SceneVisit(child,new(1040487,8957141,956,8),new(10,[],cast,[]),0,true,true,true,false);
    host=new(child,1,null,null,null);
    using(var r=Open()){
        No(r.QuestTalk(Op(),69985,1040487));
        No(r.ChildrenOpen(Op(),child,begin,0,false,prompt));
        No(r.ChildrenOpen(Op(),child,begin,0,false,other,true));
        No(r.ChildrenOpen(Op(),child,begin with {Cast=new(10,[],cast[1..],[])},0,false,prompt,true));
        var ok=r.ChildrenOpen(Op(),child,begin,0,false,prompt,true);
        Check(ok.Entry?.Seq==2,"open "+ok.Reason);
    }
    bool alternate=serial%2==0;
    R.ChildrenReturn Fight(bool first,R.ChildrenReturn? prior){
        int stage=first?2:4;
        var active=new S.Active(child.Owner,child.Actor,69985,child.Attempt,first?900:901);
        var t=new S.Ticket(active,stage,first?786:790,first?81:20077,first?978:995);
        host=new(child,stage,t,null,null);
        var door=new P.Entry(t,t,first?new(956,8957150,2012229,854520,0,1900790):new(1030,8994535,2012230,854521,0,1900791),true,true,true,true,t.Zone);
        var display=new P.Display(child.Owner,child.Actor,child.Attempt,69985,stage,first?prompt:other,true);
        var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",first?17:31,true,true,false);
        var boss=new E.Actor(t,456,10293,13422);
        var obj=new E.Evidence(Enumerable.Range(0,6).Select(i=>new E.Mark(t,31,i,30100+i,true)).ToArray(),new(boss,boss,true),result);
        var layer=new L.Activation(t,layout,7,true,true,true,true);
        var observed=new L.Arrival(t,t,layout,new(854520,0,1900790),7,978,true,true,true,true,true,true,null);
        bool lgb=first && alternate;
        var f=new R.ChildrenFight(t,lgb?null:door,lgb?layer:null,lgb?observed:null,display,result,first?obj:null);
        S.Win win;
        using(var r=Open()){
            Hold(r.ChildrenWon(Op(),child,f,prior));
            Hold(r.ChildrenWon(Op(),child,f with {Display=display with {Seen=false}},prior,true));
            Hold(r.ChildrenWon(Op(),child,f with {Result=result with {Won=false}},prior,true));
            Hold(r.ChildrenWon(Op(),child,f with {Door=door,Layer=layer,Layout=observed},prior,true));
            if(first){
                Hold(r.ChildrenWon(Op(),child,f with {Objectives=null},prior,true));
                Hold(r.ChildrenWon(Op(),child,f with {Objectives=obj with {Marks=obj.Marks[..5]}},prior,true));
                Hold(r.ChildrenWon(Op(),child,f with {Objectives=obj with {Last=new(boss,boss with {RuntimeId=1},true)}},prior,true));
                Hold(r.ChildrenWon(Op(),child,f with {Door=null,Layer=layer with {Visible=null},Layout=observed},prior,true));
                Hold(r.ChildrenWon(Op(),child,f with {Door=null,Layer=layer,Layout=observed with {LevelEvidence=door.Object}},prior,true));
            }else{
                Hold(r.ChildrenWon(Op(),child,f,null,true));
                Hold(r.ChildrenWon(Op(),child,f,prior! with {Id="other"},true));
                Hold(r.ChildrenWon(Op(),child,f,prior! with {Films=[2702,2701]},true));
                Hold(r.ChildrenWon(Op(),child,f with {Objectives=obj},prior,true));
            }
            var ok=r.ChildrenWon(Op(),child,f,prior,true);
            Check(ok.Entry?.Seq==stage+1 && ok.Checkpoint!=null,"win "+stage+" "+ok.Reason);
            win=ok.Checkpoint!;
        }
        host=new(child,stage+1,t,win,null);
        var where=new S.Arrival(active,stage+1,first?27:41,1,5020000,first?1030:956,1,false,true,0);
        var backOp=Op();
        var back=new R.ChildrenReturn(f,win,where,first?8957166:8957152,first?[28,29]:[42],first?[2701,2702]:[2703],true,first?other:null,backOp.Id);
        using(var r=Open()){
            Hold(r.ChildrenBack(backOp,child,back,prior));
            Hold(r.ChildrenBack(backOp,child,back with {Next=prompt},prior,true));
            Hold(r.ChildrenBack(backOp,child,back with {Films=[]},prior,true));
            void RejectBack(R.ChildrenReturn bad){
                var test=Op();
                Hold(r.ChildrenBack(test,child,bad with {Id=test.Id},prior,true));
            }
            RejectBack(back with {Arrival=where with {Territory=962}});
            RejectBack(back with {Arrival=where with {PriorFlag=true}});
            RejectBack(back with {Win=win with {ReceiptId="foreign"}});
            if(first)RejectBack(back with {Fight=f with {Door=lgb?door:null,Layer=lgb?null:layer,Layout=lgb?null:observed}});
            var ok=r.ChildrenBack(backOp,child,back,prior,true);
            Check(ok.Entry?.Seq==(first?4:6),"back "+stage+" "+ok.Reason);
        }
        using(var r=Open())Check(r.ChildrenBack(backOp,child,back,prior,true).Accepted,"back retry");
        return back;
    }
    var one=Fight(true,null);
    var two=Fight(false,one);
    var talk=new R.SceneVisit(child,new(1040503,8957153,956,42),new(43,[],[..cast,1036857],[]),0,true,true,true,false);
    var said=Op();
    host=new(child,6,two.Fight.Ticket,two.Win,two.Id);
    using(var r=Open()){
        No(r.QuestTalk(Op(),69985,1040503));
        No(r.ChildrenTalk(Op(),child,one,two,talk,0,false));
        No(r.ChildrenTalk(Op(),child,one,two,talk,0,true,true));
        No(r.ChildrenTalk(Op(),child,one with {Id="wrong"},two,talk,0,false,true));
        var ok=r.ChildrenTalk(said,child,one,two,talk,0,false,true);
        Check(ok.Entry?.Seq==255,"talk "+ok.Reason);
    }
    var target=new R.SceneActor(1038588,8929174,962,52);
    var visit=new R.SceneVisit(child,target,new(53,[],[],[]),null,true,true,true,false);
    var pay=Op();
    var proof=new R.SingleSlotProof(child,pay.Id,target,53,true,false,false,true,false,true,-1,0,null,1,2,3,4,5,6,[],[]);
    host=host with {Stage=255};
    using(var r=Open()){
        No(r.QuestComplete(Op(),69985,target.Npc,-1));
        No(r.ChildrenReport(pay,child,one,two,talk,said.Id,visit,(_,_)=>proof));
        foreach(var bad in new[]{proof with {Reply=null},proof with {Reply=false},proof with {DefaultHandled=null},proof with {CalledAccept=true}})
            No(r.ChildrenReport(pay,child,one,two,talk,said.Id,visit,(_,_)=>bad,true));
        No(r.ChildrenReport(Op(),child,one,two,talk,"wrong",visit,(_,id)=>proof with {Operation=id},true));
        No(r.ChildrenReport(Op(),child,one,two with {Id="wrong"},talk,said.Id,visit,(_,id)=>proof with {Operation=id},true));
        Check(r.GetInventorySnapshot(Op()).Gil==balance,"early credit");
        var ok=r.ChildrenReport(pay,child,one,two,talk,said.Id,visit,(_,_)=>proof,true);
        Check(ok.Cleared && ok.Reward?.Gil==4000,"pay "+ok.Reason);
    }
    using(var r=Open()){
        Check(r.ChildrenReport(pay,child,one,two,talk,said.Id,visit,(_,_)=>proof,true).Accepted,"retry");
        No(r.ChildrenReport(Op(),child,one,two,talk,said.Id,visit,(_,id)=>proof with {Operation=id},true));
        balance+=4000;
        Check(r.GetInventorySnapshot(Op()).Gil==balance && r.GetQuestSnapshot(Op()).Completed.Contains(69985),"balance");
    }
    if(alternate)layouts++;else doors++;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool obj=s.Kind=="interact-eobj",end=stage==255,guard=!end && (s.Has || obj);
        int count=path.Steps.Take(i).Count(x=>x.Stage==stage);
        var (id,qty)=path.Id switch {69926=>(2003228,1),_=>(0,0)};
        bool trade=end && id!=0;

        host=new(k,stage,null,null,null);
        var answers=s.Menu.Select(width=>{int a=answer%width+1;answer/=width;return a;}).ToArray();
        selections.AddRange(answers);
        int? menu=answers.Length==0?null:answers[0],choice=end?pick:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        bool alt=path.Id==69971 && obj || path.Id==69926 && stage==4;
        var good=new R.OrbitObjectObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?(obj?count:0):null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            trade?id:null,trade?qty:null,trade?true:null,trade?qty:null,answers,alt?s.Actor.Level:null,alt?true:null);
        var op=Op();
        using(var svc=Open()){
            if(serial<=2){
            void Reject(R.OrbitObjectObservation bad){
                trace=bad;
                No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,choice,true));
            }
            Reject(good with {Answers=[..answers,1]});
            for(int a=0;a<answers.Length;a++){
                int[] wrong=answers.ToArray();wrong[a]=s.Menu[a]+1;
                Reject(good with {Answers=wrong});
            }
            if(alt){Reject(good with {Goal=null});Reject(good with {GoalConfirmed=false});Reject(good with {Goal=s.Actor.Level+1});}
            if(obj){
                Reject(good with {Used=false});Reject(good with {Instance=null});Reject(good with {Instance=s.Actor.Level+1});
                Reject(good with {Counter=count+1});
            }
            if(good.Active==true)Reject(good with {Active=null});
            if(trade){
                Reject(good with {TradeItem=1});Reject(good with {Given=0});Reject(good with {Transferred=null});
            }
            if(trade){
                Reject(good with {Held=null});Reject(good with {Held=qty-1});Reject(good with {Given=qty+1});
            }
            if(missing!=0){Reject(good);return;}
            trace=good;
            No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[888]},good with {Counter=count+11},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};No(svc.OrbitObjectVisit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};No(svc.OrbitObjectVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.OrbitObjectVisit(Op(),k,stage,bad,menu,choice,true));
            }
            trace=good;
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.OrbitObjectVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.OrbitObjectVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,choice,true));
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
    using(var r=Open()){
        Check(covered.Add((serial%2)+"/"+string.Join(",",selections)),"duplicate answers");
        var log=r.GetQuestSnapshot(Op());
        Check(log.Completed.Contains(69985) && log.Completed.Contains(69986) && !log.Active.Any(),"chain");
    }
}
foreach(var p in paths){
    int combinations=p.Steps.SelectMany(s=>s.Menu).Aggregate(1,(n,width)=>n*width);
    int orders=p.Id switch {69971=>81,69926=>24,69928=>2,_=>1};
    Check(combinations==144,"menu widths");
    for(int a=0;a<combinations;a++)
        for(int entrance=0;entrance<2;entrance++)Replay(p,-1,a,a%orders);
}
Console.WriteLine(JsonSerializer.Serialize(new{pairs=covered.Count,checks,denied,paid,layouts,doors,routes=paths.Length}));
