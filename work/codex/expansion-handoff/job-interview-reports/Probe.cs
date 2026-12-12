using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("guarded.json");
var jobs=JobData.LoadManifest("data/jobs");
var inventory=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int checks=0,n=0,unlocked=0,followups=0,disabled=0;
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
Operation Op()=>new($"grant-{++n}","test","10");
foreach(var (q,seq,npc) in new[]{(68097,1,1021843),(70387,2,1046374)}){
    using var s=new S(jobs,Path.GetFullPath($"off-{q}.json"));
    s.AttachQuests(book);s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,seq);
    Check(s.QuestTalk(Op(),q,npc).Accepted && s.GetQuestSnapshot(Op()).Active.Single().Seq==seq+1,"off baseline");
}
int permutations=0;
foreach(var (q,seq,first) in new[]{(68097,1,1021843),(70387,2,1046374)})
foreach(int a in Enumerable.Range(0,3))
foreach(int b in Enumerable.Range(0,3).Where(i=>i!=a)){
    string path=Path.GetFullPath($"order-{q}-{a}-{b}.json");
    S OpenOrder(){var s=new S(jobs,path){RequireThreeJobContacts=true};s.AttachQuests(book);return s;}
    using(var s=OpenOrder()){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,seq);
        Check(!s.QuestTalk(Op(),q,first+3).Accepted,"unknown");
        Check(s.QuestTalk(Op(),q,first+a).Accepted,"first");
    }
    using(var s=OpenOrder()){
        Check(!s.QuestTalk(Op(),q,first+a).Accepted,"repeat after reload");
        Check(s.QuestTalk(Op(),q,first+b).Accepted,"second");
    }
    using(var s=OpenOrder()){
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==seq,"not yet");
        Check(s.QuestTalk(Op(),q,first+3-a-b).Accepted,"third");
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==seq+1,"done");
    }
    permutations++;
}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
foreach(var row in cases.RootElement.EnumerateArray())
foreach(bool on in new[]{false,true}){
    int id=row.GetProperty("id").GetInt32(),unlock=row.GetProperty("unlock").GetInt32(),level=row.GetProperty("start").GetInt32();
    string code=row.GetProperty("code").GetString()!;
    S Open(){
        var s=new S(jobs,Path.GetFullPath($"grant-{code}-{on}.json")){RequireThreeJobContacts=true,EnforceReviewedJobAcceptance=true,GrantReviewedJobsOnReport=on};
        s.AttachItems(inventory,starter);s.AttachQuests(book);s.AttachJobRescue(true);return s;
    }
    void Locked(S s){
        try{s.SelectJob(Op(),code);throw new Exception("early selection");}
        catch(RuleException e){Check(e.Code=="job-locked","locked");}
        try{s.UnlockJob(Op(),code);throw new Exception("early unlock");}
        catch(RuleException e){Check(e.Code=="job-requirements-unmet","flag");}
    }
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");
        var prior=row.GetProperty("previous");
        if(prior.GetArrayLength()>0)s.BeforeFirst(Op(),prior[0].GetInt32(),50);
        else s.TestLevel(Op(),Math.Max(50,level));
        Locked(s);
    }
    bool granted=false;
    Operation replay=Op();int reportNpc=0;
    foreach(var quest in row.GetProperty("chain").EnumerateArray()){
        int q=quest.GetProperty("q").GetInt32(),issuer=quest.GetProperty("issuer").GetInt32();
        using(var s=Open()){
            if(quest.TryGetProperty("prev",out var prev)){
                int needed=quest.GetProperty("level").GetInt32();
                s.TestLevel(Op(),needed);
                var missing=prev.EnumerateArray().Select(v=>v.GetInt32()).Except(s.GetQuestSnapshot(Op()).Completed).ToArray();
                if(q is 70388)Check(missing.Length==0,"real link");
                if(missing.Length>0){
                    Check(!s.QuestAccept(Op(),q,issuer).Accepted,"missing prerequisite "+q);
                    s.QuestGrant(Op(),missing);
                }
                s.TestLevel(Op(),needed-1);
                Check(!s.QuestAccept(Op(),q,issuer).Accepted,"under level "+q);
                s.TestLevel(Op(),needed);
                Check(!s.QuestAccept(Op(),q,0).Accepted,"wrong issuer "+q);
            }
            var a=s.QuestAccept(Op(),q,issuer);
            Check(a.Accepted && a.Entry?.AcceptJob==(granted?id:1),"accept "+q+" "+a.Reason);
        }
        S.JobWin? saved=null;S.RescueLink? pending=null;
        foreach(var step in quest.GetProperty("steps").EnumerateArray()){
            int seq=step.GetProperty("seq").GetInt32();
            var ar=step.GetProperty("args");
            int V(int i)=>ar[i].GetInt32();
            using var s=Open();
            Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==seq,"saved "+q+" "+seq);
            var o=Op();
            switch(step.GetProperty("kind").GetString()){
                case "talk":Check(!s.QuestTalk(Op(),q,0).Accepted,"wrong talk");Check(s.QuestTalk(o,q,V(0)).Accepted,"talk");break;
                case "placed":{
                    int prior=0;
                    foreach(var t in ar[2].EnumerateArray().Reverse()){
                        int I(int i)=>t[i].GetInt32();
                        var z=Op();
                        var e=new S.PlacedAction("test","10",z.Id,7,42,q,seq,I(0),I(1),I(2),I(3),V(0),prior,true,true,false,false,true);
                        Check(s.ObservePlacedAction(z,e,(_,_,_)=>e)==-1,"off");
                        var bad=e with{Action=0};
                        Check(s.ObservePlacedAction(z,bad,(_,_,_)=>bad,true)==-1,"wrong action");
                        int want=++prior==ar[2].GetArrayLength()?V(1):seq;
                        Check(s.ObservePlacedAction(z,e,(_,_,_)=>e,true)==want,"placed "+q);
                        Check(s.ObservePlacedAction(z,e,(_,_,_)=>e,true)==want,"replay action");
                        var again=Op();var dup=e with{Token=again.Id,Prior=prior};
                        Check(s.ObservePlacedAction(again,dup,(_,_,_)=>dup,true)==-1,"duplicate target");
                    }
                    break;}
                case "job-event-groups":
                case "job-mixed-contact":{
                    var kills=ar[ar.GetArrayLength()-1].EnumerateArray().Select((x,i)=>new S.JobEnemyReceipt(76,x[0].GetInt32(),x[1].GetInt32(),100+i,100+i,i,i+1,true,true,true)).ToArray();
                    if(ar.GetArrayLength()==5){
                        var e=new S.JobGroup("test","10",7,o.Id,76,q,seq,V(0),V(1),V(2),V(3),true,false,true,true,false,true,kills);
                        Check(s.ObserveJobGroup(o,e,(_,_,_)=>e,true)>seq,"group "+q);
                        pending=new S.RescueLink("test","10",7,76,q,seq+1,o.Id);
                    }else{
                        var e=new S.JobMixedContact("test","10",7,o.Id,76,q,seq,V(0),V(1),V(2),V(3),V(4),V(5),true,false,true,true,false,true,kills);
                        Check(s.ObserveJobMixedContact(o,e,(_,_,_)=>e,true)>seq,"mixed "+q);
                    }
                    break;}
                case "job-listener-contacts":{
                    var e=new S.ListenerContact("test","10",o.Id,9,q,seq,V(0),V(1),V(2),V(3),V(4),0,1,true,true,true,false,false);
                    Check(s.ObserveListenerContact(o,e,(_,_,_)=>e,true)>seq,"listener "+q);break;}
                case "job-object-sets":{
                    int mask=0;
                    var visits=ar[1].EnumerateArray().Reverse().Select((g,i)=>{
                        int Read(string k)=>g.GetProperty(k).GetInt32();
                        long encounter=100+i;
                        var kills=g.GetProperty("enemies").EnumerateArray().Select((x,r)=>
                            new S.JobEnemyReceipt(encounter,x[0].GetInt32(),x[1].GetInt32(),r+1,r+1,r,r+1,true,true,true)).ToArray();
                        int before=mask;mask|=1<<(Read("bit")-1);
                        return new S.PointVisit(Read("obj"),Read("slot"),Read("zone"),Read("place"),Read("bit"),Read("area"),before,mask,true,true,false,kills.Length>0?encounter:0,kills,V(0),0,0);
                    }).ToArray();
                    var e=new S.ObjectSet("test","10",5,o.Id,q,seq,true,true,visits);
                    Check(s.ObserveObjectSet(o,e,(_,_,_)=>e,true)>seq,"objects "+q);break;}
                case "job-interviews":{
                    int flags=0;
                    foreach(var r in ar.EnumerateArray()){
                        int I(int i)=>r[i].GetInt32();
                        var u=Op();
                        var e=new S.JobInterview("test","10",7,u.Id,q,seq,I(0),I(1),I(2),I(3),I(4),flags,flags|(1<<(I(4)-1)),true,true,true,true,false);
                        Check(s.ObserveJobInterview(u,e,(_,_,_)=>e,true)>0,"interview");
                        flags=e.After;
                    }
                    break;}
                case "job-single-contact":{
                    var e=new S.JobContact("test","10",7,o.Id,q,seq,V(0),V(1),V(2),V(3),0,false,true,true,true,true,false,false);
                    Check(s.ObserveJobContact(o,e,(_,_,_)=>e,true)>seq,"contact");break;}
                case "job-search-contact":{
                    var e=new S.JobSearch("test","10",7,o.Id,q,seq,V(0),V(1),V(2),V(3),V(4),true,0,false,true,true,true,true,false,false);
                    Check(s.ObserveJobSearch(o,e,(_,_,_)=>e,true)>seq,"search");break;}
                case "job-object-events":
                case "job-range-events":{
                    var kills=ar[5].EnumerateArray().Select((x,i)=>new S.JobEnemyReceipt(76,x[0].GetInt32(),x[1].GetInt32(),100+i,100+i,i,i+1,true,true,true)).ToArray();
                    if(step.GetProperty("kind").GetString()=="job-object-events"){
                        var e=new S.JobObjectEvent("test","10",7,o.Id,76,q,seq,V(0),V(1),V(2),V(3),V(4),0,true,false,true,true,false,true,kills);
                        Check(s.ObserveJobObjectEvent(o,e,(_,_,_)=>e,true)>seq,"object");
                        if(q==68119)pending=new S.RescueLink("test","10",7,76,q,4,o.Id);
                    }else{
                        var e=new S.JobRangeEvent("test","10",7,o.Id,76,q,seq,V(0),V(1),V(2),V(3),V(4),0,true,false,true,true,false,true,kills);
                        Check(s.ObserveJobRangeEvent(o,e,(_,_,_)=>e,true)==seq+1,"range");
                        pending=new S.RescueLink("test","10",7,76,q,seq+1,o.Id);
                    }
                    break;}
                case "job-rescue":{
                    var e=new S.Rescue(pending!,o.Id,V(0),V(1),V(2),V(3),true,true,true,false,0,false);
                    var u=Op();var stale=e with{Token=u.Id,Link=pending! with{Encounter=77}};
                    Check(s.ObserveRescue(u,stale,(_,_,_)=>stale)==-1,"wrong rescue");
                    Check(s.ObserveRescue(o,e,(_,_,_)=>e)>seq,"rescue");break;}
                case "record":{
                    saved=new S.JobWin("test","10",7,41,o.Id,q,seq,V(1),V(2),ar[3].GetString()!,V(4),true,true,true,true,true,false);
                    Check(s.RecordJobWin(o,saved,(_,_,_)=>saved,true)==seq+1,"win");break;}
                case "return":{
                    var e=new S.JobReturn(saved!,o.Id,seq,V(5),V(6),V(7),5020000,true,false,true,true);
                    var u=Op();var stale=e with{Token=u.Id,Win=saved! with{Instance=42}};
                    Check(s.RecordJobReturn(u,stale,(_,_,_)=>stale,true)==-1,"stale");
                    Check(s.RecordJobReturn(o,e,(_,_,_)=>e,true)>seq,"return");break;}
                case "job-headquarters-entry":{
                    var consent=new S.GateConsent("test","10",7,Op().Id,q,V(0),V(1),V(2),V(5),true,true,false);
                    var e=new S.GateArrival(consent,o.Id,7,5,5020000,V(3),V(4),true,true,false,0,1,true);
                    Check(s.ObserveGateArrival(o,e,_=>e,true)==255,"arrival");break;}
                case "job-single-look":{
                    var e=new S.JobLook("test","10",o.Id,7,q,seq,seq-1,V(0),V(1),V(2),V(3),0,1,true,true,true,false);
                    Check(s.ObserveJobLook(o,e,(_,_,_)=>e,true)==step.GetProperty("next").GetInt32(),"look");break;}
                case "job-callback-contacts":{
                    var e=new S.SplitContact("test","10",7,o.Id,q,seq,V(0),V(1),V(2),V(3),V(4),0,1,true,true,true,true,false,0,0,true,false);
                    Check(s.ObserveSplitContact(o,e,(_,_,_)=>e,true)==step.GetProperty("next").GetInt32(),"callback");break;}
                case "job-escort-info":{
                    var e=new S.EscortInfo("test","10",o.Id,7,q,seq,V(0),V(1),V(2),V(3),130,1046345,777,true,true,true,true,true,true,false,0,1,false,seq!=6);
                    Check(s.ObserveEscortInfo(o,e,(_,_,_)=>e,true)>seq,"escort");break;}
                case "use":{
                    var e=new S.ItemProgress("test","10",o.Id,7,41,q,seq,"use",V(0),V(1),V(2),
                        true,true,true,false,false,new[]{new S.ItemProof(V(3),V(4),V(4),null)});
                    Check(s.ObserveItemProgress(o,e,null,true)==-1,"no host");
                    Check(s.ObserveItemProgress(o,e,(_,_,_)=>e,true)==V(5),"use "+q);break;}
                case "three":{
                    for(int i=2;i>=0;i--){
                        Check(s.QuestTalk(Op(),q,V(i)).Accepted,"three "+q);
                        if(i>0){
                            Check(!s.QuestTalk(Op(),q,V(i)).Accepted,"repeat "+q);
                            Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==seq,"early");
                        }
                    }
                    break;}
                case "sites":{
                    int count=0;
                    foreach(var a in ar.EnumerateArray().Reverse()){
                        int I(int k)=>a[k].GetInt32();
                        var z=Op();
                        var e=new S.SiteCredit("test","10",z.Id,7,q,seq,I(0),I(1),I(2),I(3),I(4),false,count,count+1,true,false,true);
                        Check(s.ObserveJobSite(z,e,(_,_,_)=>e,true)==(++count==ar.GetArrayLength()?step.GetProperty("next").GetInt32():seq),"sites "+q);
                    }
                    break;}
                case "job-herb-search":{
                    int flags=0;
                    for(int i=0;i<3;i++){
                        int I(int k)=>ar[i][k].GetInt32();
                        var z=Op();
                        var enemy=new S.JobEnemyReceipt(19,10208575,17641,38,38,0,1,true,true,true);
                        var e=new S.HerbSearch("test","10",z.Id,12,q,seq,612,I(1),I(0),I(2),I(3),I(4),flags,flags|(1<<i),i,2003478,i,i+1,true,true,false,i==2?19:0,i==2?enemy:null);
                        Check(s.ObserveHerbSearch(z,e,_=>e,true)==(i==2?7:6),"herb");
                        flags|=1<<i;
                    }
                    break;}
                case "site":{
                    var e=new S.SiteCredit("test","10",o.Id,7,q,seq,V(0),V(1),V(2),V(3),V(4),false,0,1,true,false,true);
                    Check(s.ObserveJobSite(o,e,(_,_,_)=>e,true)==step.GetProperty("next").GetInt32(),"site "+q);break;}
                case "win":{
                    var w=new S.JobWin("test","10",7,41,o.Id,q,seq,V(1),V(2),ar[3].GetString()!,V(4),true,true,true,true,true,false);
                    var e=new S.ReleasedJobWin(w,7,41,true,false);
                    Check(s.ObserveDirectJobWin(o,e,(_,_,_)=>e,true)==V(5),"win");break;}
                case "report":{
                    Check(!s.QuestComplete(Op(),q,0,0).Accepted,"wrong npc");
                    if(!granted)Locked(s);
                    var a=s.QuestComplete(o,q,V(0),0);
                    Check(a.Accepted && a.Cleared,"claim "+q+" "+a.Reason);
                    Check(s.QuestComplete(o,q,V(0),0).Accepted,"retry");
                    Check(!s.QuestComplete(Op(),q,V(0),0).Accepted,"duplicate");
                    if(q==unlock){replay=o;reportNpc=V(0);}
                    if(granted)followups++;
                    break;}
                default:throw new Exception();
            }
        }
        if(q!=unlock)continue;
        using var back=Open();
        Check(back.GetQuestSnapshot(Op()).Job=="GLA","auto switch");
        if(!on){Locked(back);disabled++;break;}
        back.SelectJob(Op(),code);
        var snap=back.GetQuestSnapshot(Op());
        Check(snap.JobId==id && snap.Level==level,"starting level "+code);
        back.UnlockJob(Op(),code);
        Check(back.GetQuestSnapshot(Op()).Level==level,"unlock flag");
        unlocked++;granted=true;
    }
    if(on){
        using(var s=Open()){
            s.TestLevel(Op(),level+9);
            var late=s.QuestComplete(replay,unlock,reportNpc,0);
            Check(!late.Accepted && late.Reason=="not-active","late replay "+code+" "+late.Reason);
            Check(!s.QuestComplete(Op(),unlock,reportNpc,0).Accepted,"later duplicate");
        }
        using var back=Open();
        Check(back.GetQuestSnapshot(Op()).Level==level+9,"preserve progress");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,permutations,unlocked,followups,disabled}));
