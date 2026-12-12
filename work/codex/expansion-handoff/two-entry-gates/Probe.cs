using Reimagined.Runs;
using System.Text.Json;
using E=Reimagined.Runs.RunService.EntryObservation;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
int checks=0,n=0,accepted=0,rejected=0;
Operation Op()=>new($"entry-{++n}","test","10");
void Check(bool ok,string name){if(!ok)throw new Exception(name);checks++;}
foreach(int q in new[]{69931,70272}){
    RunService Open(){
        var s=new RunService(jobs,Path.GetFullPath($"test-{q}.json"));
        s.AttachQuests(book);return s;
    }
    void At(int stage){
        using var s=Open();
        var log=s.GetQuestSnapshot(Op());
        Check(log.Completed.SequenceEqual(new[]{q-1}) && log.Active.Single().Seq==stage,"persist");
    }
    void Talk(int npc,int to){
        using var s=Open();
        Check(s.QuestTalk(Op(),q,npc).Entry?.Seq==to,"talk");
    }
    void Gate(int before,int zone,int slot,int target,int level,int scene,int bind1,int bind2){
        At(before);
        using(var s=Open()){
            var op=Op();
            E e=new("test","10",7,op.Id,q,before,before+1,zone,slot,target,level,scene,bind1,bind2,
                true,true,true,false,true,q==69931,q==69931,before==5,0,false);
            Check(s.ObserveEntryStep(op,e,(_,_,_)=>e)==-1,"off");
            Check(s.ObserveEntryStep(op,e,null,true)==-1,"no host");
            var errors=new List<E>{e with{Zone=1},e with{Before=0},e with{After=255},e with{Slot=slot+1},
                e with{Target=0},e with{Placement=1},e with{Scene=scene-1},e with{Bound1=1},e with{Bound2=1},
                e with{Attempt=0},e with{Owner="other"},e with{Actor="11"},e with{Active=false},e with{Arrived=false},
                e with{Dispatched=false},e with{Cancelled=true},e with{Successful=false},e with{Counter=1},e with{Flag=true}};
            if(q==69931)errors.AddRange([e with{WaitStarted=false},e with{WaitFinished=false},e with{Target=1042016,Placement=9024249,Slot=21}]);
            else if(before==2)errors.Add(e with{Target=1039602,Placement=9160179});
            else errors.AddRange([e with{InRange=false},e with{Placement=9842563},e with{Target=1045766,Placement=10011076,Slot=23}]);
            foreach(var x in errors){
                var o=Op();var bad=x with{Operation=o.Id};
                Check(s.ObserveEntryStep(o,bad,(_,_,_)=>bad,true)==-1,"invalid");rejected++;
            }
            foreach(var stale in new[]{e with{Attempt=8},e with{Operation="old"},e with{Successful=false}}){
                var o=Op();var candidate=e with{Operation=o.Id};
                var other=stale with{Operation=stale.Operation==e.Operation?o.Id:stale.Operation};
                Check(s.ObserveEntryStep(o,candidate,(_,_,_)=>other,true)==-1,"host");rejected++;
            }
            Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==before,"no change");
            Check(s.ObserveEntryStep(op,e,(_,_,_)=>e,true)==before+1,"advance");accepted++;
            Check(s.ObserveEntryStep(op,e,(_,_,_)=>e,true)==before+1,"retry");
            var again=Op();var repeat=e with{Operation=again.Id};
            Check(s.ObserveEntryStep(again,repeat,(_,_,_)=>repeat,true)==-1,"stale stage");
        }
        At(before+1);
    }
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.BeforeContactChain(Op(),q-1,q==69931?83:90);
        Check(s.QuestAccept(Op(),q,q==69931?1039940:1045397).Entry?.Seq==1,"accept");
    }
    if(q==69931){
        Talk(1039942,2);Talk(1039946,3);Gate(3,958,20,2012112,8951668,24,0,0);
    }else{
        Talk(1039602,2);Gate(2,963,5,1045401,9836195,7,9836196,9836197);
        Talk(1038588,4);Talk(1045407,5);Gate(5,956,17,1045412,9842558,21,10011076,0);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,accepted,rejected}));
