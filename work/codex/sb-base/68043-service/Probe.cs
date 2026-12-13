#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using P=Reimagined.Runs.PhysicalDuty;
using E=Reimagined.Runs.DutyObjective;
using T=Reimagined.Runs.DutyTurnIn;
using R=Reimagined.Runs.RunService;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,denied=0,checks=0;
var stages=new List<int>();
Operation Op()=>new($"single-{++n}","offline","10");
void Check(bool pass,string why){if(!pass)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome a){Check(!a.Accepted && a.Reward==null,"unsafe "+n);denied++;}
void Hold(S.Ack a){Check(!a.Accepted,"unsafe duty "+n);denied++;}
int[] itemsByPick=[18362,18368,18374,18386,5668];
foreach(int pick in Enumerable.Range(0,5)){
    var k=new R.RouteKey("offline","10",68043,100+pick);
    var next=k with {Quest=68044,Attempt=200+pick};
    R.RouteLedger ledger=new(k,0,null,null,null);
    R Open(){
        var s=new R(jobs,Path.GetFullPath($"bard-{pick}.json"));
        s.AttachItems(items,starter);s.AttachQuests(book);
        s.AttachRouteLedger((o,a,q)=>ledger.Key.Quest==q?ledger:null);
        return s;
    }
    var prompt=new P.Open(1,"LogMessageContentOpen",53,493);
    var first=new R.OpeningVisit(new(k,new(1020679,6862819,622,null),new(1,[new(1020680,6862820,622,0),new(1020681,6862822,622,1)],[],[]),0,true,true,true,false),null,null,0,true,true,prompt);
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");
        s.BeforeContactChain(Op(),68042,65);
        No(s.TakeBard(Op(),k,first,true));
        No(s.TakeBard(Op(),k,first,false,true));
        No(s.TakeBard(Op(),k,first with {Prompt=null},true,true));
        No(s.TakeBard(Op(),k,first with {Visit=first.Visit with {Cast=new(1,[],[],[])}},true,true));
        var ok=s.TakeBard(Op(),k,first,true,true);
        Check(ok.Accepted && ok.Entry?.Seq==1,"accept "+ok.Reason);
    }
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,606);
    var t=new S.Ticket(a,1,240,53,1143);
    var entry=new P.Entry(t,t,new(622,6864823,2008249,853545,0,1900694),true,true,true,true,1143);
    var show=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,1,prompt,true);
    var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",2,true,true,false);
    ledger=new(k,1,t,null,null);
    S.Win win;
    using(var s=Open()){
        Hold(s.BardWon(Op(),k,entry,show,verdict));
        Hold(s.BardWon(Op(),k,entry with {Object=entry.Object with {Zone=1143}},show,verdict,true));
        Hold(s.BardWon(Op(),k,entry,show,null,true));
        Hold(s.BardWon(Op(),k,entry,null,verdict,true));
        Hold(s.BardWon(Op(),k with {Attempt=33},entry,show,verdict,true));
        var ok=s.BardWon(Op(),k,entry,show,verdict,true);
        Check(ok.Accepted && ok.Entry?.Seq==2 && ok.Checkpoint!=null,"won "+ok.Reason);
        win=ok.Checkpoint!;
    }
    var arrival=new S.Arrival(a,2,6,1,5020000,622,1,false,true,0);
    var back=Op();
    ledger=new(k,2,t,win,null);
    using(var s=Open()){
        Hold(s.BardBack(Op(),k,win,arrival,7005923));
        Hold(s.BardBack(Op(),k,win,arrival,6875066,true));
        Hold(s.BardBack(Op(),k,win,arrival with {Slot=7},7005923,true));
        var ok=s.BardBack(back,k,win,arrival,7005923,true);
        Check(ok.Accepted && ok.Entry?.Seq==255,"back "+ok.Reason);
    }
    var actor=new R.SceneActor(1020682,6864849,622,7);
    var visit=new R.SceneVisit(k,actor,new(9,[],[1019571,1019571,1019544,1019710],[]),null,true,true,true,false);
    var pay=Op();
    var p=new R.SingleSlotProof(k,pay.Id,actor,9,true,false,false,true,false,null,pick,itemsByPick[pick],pick<4,1,2,3,4,5,6,[1045261,1045262],[6980376,6980404]);
    InventorySnapshot before;
    using(var s=Open()){
        before=s.GetInventorySnapshot(Op());
        ledger=new(k,255,t,win,"fake");
        No(s.BardReport(Op(),win,arrival,"fake",k,visit,pick,(_,id)=>p with {Operation=id},true));
        ledger=ledger with {ReturnedId=back.Id};
        No(s.SingleSlotReport(pay,k,visit,pick,(_,_)=>p,true));
        No(s.BardReport(pay,win,arrival,back.Id,k,visit,pick,(_,_)=>p));
        No(s.BardReport(pay,win,arrival,back.Id,k,visit,pick,(_,_)=>p with {DefaultHandled=null},true));
        No(s.BardReport(pay,win,arrival,back.Id,k,visit,pick,(_,_)=>p with {High=pick>=4},true));
        var ok=s.BardReport(pay,win,arrival,back.Id,k,visit,pick,(_,_)=>p,true);
        Check(ok.Accepted && ok.Cleared,"report "+ok.Reason);
    }
    using(var s=Open()){
        Check(s.BardReport(pay,win,arrival,back.Id,k,visit,pick,(_,_)=>p,true).Accepted,"retry");
        No(s.BardReport(Op(),win,arrival,back.Id,k,visit,pick,(_,id)=>p with {Operation=id},true));
        var after=s.GetInventorySnapshot(Op());
        Check(after.Gil-before.Gil==717 && s.GetQuestSnapshot(Op()).Completed.Contains(68043),"balance");
        foreach(int item in itemsByPick.Append(20555))
        foreach(bool high in new[]{true,false}){
            int Count(InventorySnapshot inv)=>inv.Slots.Where(x=>x.ItemId==item && x.Hq==high).Sum(x=>x.Quantity);
            int expected=item==20555&&!high?1:item==itemsByPick[pick]&&high==(pick<4)?(pick==4?3:1):0;
            Check(Count(after)-Count(before)==expected,"item");
        }
        ledger=new(next,0,null,null,null);
        var second=first with {Prompt=null,Visit=new(next,actor with {Slot=null},new(1,[],[],[]),0,true,true,true,false)};
        No(s.TakeBard(Op(),next,first,true,true));
        var ok=s.TakeBard(Op(),next,second,true,true);
        Check(ok.Accepted && ok.Entry?.Seq==255,"next "+ok.Reason);
        stages.Add(itemsByPick[pick]);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,stages}));
