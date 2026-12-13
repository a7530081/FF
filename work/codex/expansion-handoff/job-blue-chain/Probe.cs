using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
var inventory=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int checks=0,n=0;
Operation Op()=>new($"limited-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
S.BlueClear? clear=null;
int link=0,spell=0;
S.BlueSelection? selected=null;
S Open(bool enable=true){
    var s=new S(jobs,Path.GetFullPath("limited.json")){EnforceReviewedJobAcceptance=true,EnableBlueQuestProgress=enable,ReadBlueClear=(_,_,_)=>clear,HasBlueReward=(u,a,l,i)=>u=="test" && a=="10" && link==l && spell==i,ReadBlueSelection=(_,_)=>selected};
    s.AttachItems(inventory,starter);s.AttachQuests(book);return s;
}
Check(!jobs.Kits.ContainsKey("BLU"),"unexpected kit");
var synthetic=new Career{ClientQuests=new ClientQuestLog()};
synthetic.ClientQuests.Completed.Add(68728);
Check(S.PaidBlueSpell(synthetic,true)==null,"grant without payment");
synthetic.ClientQuests.Completed.Clear();
synthetic.RewardedQuestIds.Add(68728);
Check(S.PaidBlueSpell(synthetic,true)==null,"payment without completion");
using(var s=Open()){
    s.CreateCharacter(Op(),"GLA");
    Check(!s.QuestAccept(Op(),68728,1026928).Accepted,"early");
    s.BeforeFirst(Op(),70058,50);
    Check(s.QuestAccept(Op(),68728,1026928).Accepted,"accept");
}
foreach(int npc in new[]{1026929,1026936,1028430,1026930}){
    using var s=Open();
    Check(!s.QuestComplete(Op(),68728,1026932,0).Accepted,"skip");
    Check(s.ProbeSpell(Op(),true)==0,"not yet paid");
    Check(s.QuestTalk(Op(),68728,npc).Accepted,"talk");
}
var claim=Op();
using(var s=Open()){
    var r=s.QuestComplete(claim,68728,1026932,0);
    Check(r.Cleared && r.Accepted,"report");
    Check(r.Reward!.Items.Select(x=>x.ItemId).Order().SequenceEqual(new[]{22746,22747,24587}),"items");
}
var ready=new S.BlueSelection("test","10",36,false);
selected=ready;
using(var s=Open(false))Check(!s.QuestAccept(Op(),68729,1026932).Accepted,"default");
int[] before;
using(var s=Open()){
    before=s.Tracks(Op());
    Check(before[2]==0 && before[3]==0,"no payment");
    foreach(var invalid in new S.BlueSelection?[]{null,ready with{Job=1},ready with{Owner="x"},ready with{Actor="x"}}){
        selected=invalid;Check(!s.QuestAccept(Op(),68729,1026932).Accepted,"selection");
    }
    selected=ready;
    Check(!s.QuestAccept(Op(),68729,0).Accepted,"issuer");
    var a=s.QuestAccept(Op(),68729,1026932);
    Check(a.Accepted && a.Entry?.AcceptJob==36,"accept "+a.Reason);
}
{
var cast=Op();
var e=new S.PlacedAction("test","10",cast.Id,7,42,68729,1,1026934,1,135,7780599,11385,0,true,true,false,false,true);
using(var s=Open()){
    Check(!s.QuestComplete(Op(),68729,1026937,0).Accepted,"early report");
    var o=Op();var u=e with{Token=o.Id};
    Check(s.ObservePlacedAction(o,u,(_,_,_)=>u,true)==-1,"not equipped");
    selected=ready with{Equipped=true};
    foreach(var bad in new[]{e with{Target=0},e with{Action=11383},e with{Resolved=false},e with{Cancelled=true}}){
        var b=Op();var x=bad with{Token=b.Id};
        Check(s.ObservePlacedAction(b,x,(_,_,_)=>x,true)==-1,"bad");
    }
    Check(s.ObservePlacedAction(cast,e,(_,_,_)=>e,true)==255,"cast");
}
}
var turn=Op();
using(var s=Open(false))Check(!s.QuestComplete(Op(),68729,1026937,0).Accepted,"no fallback");
using(var s=Open()){
    Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==255,"reload");
    selected=null;Check(!s.QuestComplete(Op(),68729,1026937,0).Accepted,"wrong job");
    selected=ready;
    Check(!s.QuestComplete(Op(),68729,0,0).Accepted,"wrong npc");
    var done=s.QuestComplete(turn,68729,1026937,0);
    Check(done.Accepted && done.Cleared,"claim "+done.Reason);
}
using(var last=Open()){
var after=last.Tracks(Op());
Check(after.Take(2).SequenceEqual(before.Take(2)),"original experience");
Check(after[2]>1 || after[3]>0,"blue xp");
Check(last.QuestComplete(turn,68729,1026937,0).Accepted,"retry");
Check(!last.QuestComplete(Op(),68729,1026937,0).Accepted,"repeat");
Check(after.SequenceEqual(last.Tracks(Op())),"paid once");
}
using var cases=JsonDocument.Parse(File.ReadAllBytes("blue.json"));
int claims=0,clears=0;
using var gates=JsonDocument.Parse(File.ReadAllBytes("gates.json"));
foreach(var row in cases.RootElement.EnumerateArray()){
    int Get(string k)=>row.GetProperty(k).GetInt32();
    int q=Get("q"),issuer=Get("issuer"),npc=Get("report");
    using(var s=Open()){
        Check(s.GetQuestSnapshot(Op()).Completed.Contains(Get("prior")),"prior");
        var extra=row.GetProperty("extra").EnumerateArray().Select(x=>x.GetInt32()).ToArray();
        if(extra.Length>0)s.QuestGrant(Op(),extra);
        var gate=gates.RootElement.EnumerateArray().FirstOrDefault(x=>x.GetProperty("q").GetInt32()==q);
        if(gate.ValueKind==JsonValueKind.Object){
            clear=null;
            Check(s.QuestAccept(Op(),q,issuer).Reason=="blue-duty","missing clear");
            clear=new S.BlueClear("test","10",gate.GetProperty("cfc").GetInt32(),gate.GetProperty("content").GetInt32(),true);
            clears++;
        }
        s.SetBlueLevel(Op(),Get("level")-1);
        link=Get("link");spell=Get("spell");
        Check(!s.QuestAccept(Op(),q,issuer).Accepted,"under level");
        s.SetBlueLevel(Op(),Get("level"));
        spell=11385;
        if(link!=0)Check(s.QuestAccept(Op(),q,issuer).Reason=="missing-blue-reward","wrong spell");
        spell=Get("spell");
        var a=s.QuestAccept(Op(),q,issuer);
        Check(a.Accepted && a.Entry?.AcceptJob==36,"accept "+q+" "+a.Reason);
    }
    foreach(var step in row.GetProperty("steps").EnumerateArray()){
        using var s=Open();
        int seq=step.GetProperty("seq").GetInt32();
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==seq,"seq");
        var ar=step.GetProperty("args");int V(int i)=>ar[i].GetInt32();
        var o=Op();
        switch(step.GetProperty("kind").GetString()){
            case "talk":Check(s.QuestTalk(o,q,V(0)).Accepted,"talk");break;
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
                    }else{
                        var e=new S.JobRangeEvent("test","10",7,o.Id,76,q,seq,V(0),V(1),V(2),V(3),V(4),0,true,false,true,true,false,true,kills);
                        Check(s.ObserveJobRangeEvent(o,e,(_,_,_)=>e,true)>seq,"range");

                    }
                    break;}

            case "job-event-groups":{
                var kills=ar[4].EnumerateArray().Select((x,i)=>new S.JobEnemyReceipt(76,x[0].GetInt32(),x[1].GetInt32(),100+i,100+i,i,i+1,true,true,true)).ToArray();
                var e=new S.JobGroup("test","10",7,o.Id,76,q,seq,V(0),V(1),V(2),V(3),true,false,true,true,false,true,kills);
                Check(s.ObserveJobGroup(o,e,(_,_,_)=>e,true)>seq,"group");break;}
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

            case "job-listener-contacts":{
                    var e=new S.ListenerContact("test","10",o.Id,9,q,seq,V(0),V(1),V(2),V(3),V(4),0,1,true,true,true,false,false);
                    Check(s.ObserveListenerContact(o,e,(_,_,_)=>e,true)>seq,"listener "+q);break;}

            case "job-split-contacts":{
                int mask=0;
                foreach(var t in ar.EnumerateArray()){
                    int I(int k)=>t[k].GetInt32();
                    var u=Op();int next=mask|(1<<(I(4)-1));
                    var contact=new S.SplitContact("test","10",13,u.Id,q,seq,I(0),I(1),I(2),I(3),I(4),mask,next,true,true,true,true,false,1045584,777,true,true);
                    Check(s.ObserveSplitContact(u,contact,(_,_,_)=>contact,true)>0,"split");mask=next;
                }
                break;}
            case "job-lookout":{
                var look=new S.JobLook("test","10",o.Id,9,q,seq,seq-1,V(0),V(1),V(2),V(3),0,1,true,true,true,false);
                Check(s.ObserveJobLook(o,look,(_,_,_)=>look,true)==step.GetProperty("next").GetInt32(),"look");break;}
            case "pair":{
                Check(s.QuestTalk(o,q,V(1)).Accepted,"pair1");
                Check(!s.QuestTalk(Op(),q,V(1)).Accepted,"repeat");
                Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==2,"premature");
                Check(s.QuestTalk(Op(),q,V(0)).Accepted,"pair2");break;}
            case "trade":{
                var trade=new S.ItemProgress("test","10",o.Id,7,41,q,seq,"trade",V(0),V(1),V(2),
                    true,true,true,false,null,new[]{new S.ItemProof(V(3),1,1,0)});
                Check(s.ObserveItemProgress(o,trade,(_,_,_)=>trade,true)==5,"trade");break;}
            default:throw new Exception();
        }
    }
    using var back=Open();
    Check(back.GetQuestSnapshot(Op()).Active.Single().Seq==255,"report");
    Check(back.QuestComplete(Op(),q,npc,0).Cleared,"claim "+q);
    Check(!back.QuestComplete(Op(),q,npc,0).Accepted,"double");
    Check(back.Tracks(Op()).Take(2).SequenceEqual(before.Take(2)),"original");
    claims++;
}
Console.WriteLine(JsonSerializer.Serialize(new{claims,checks,clears}));
