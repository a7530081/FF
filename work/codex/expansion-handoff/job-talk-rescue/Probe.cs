using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int stages=0,checks=0,n=0,rejected=0;
Operation Op()=>new($"rescue-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
foreach(var row in cases.RootElement.EnumerateArray()){
    int V(int i)=>row.GetProperty("identity")[i].GetInt32();
    var last=row.GetProperty("prior");
    int P(int i)=>last.GetProperty("identity")[i].GetInt32();
    int q=V(0),stage=V(1),next=row.GetProperty("next").GetInt32();
    var op=Op();var ret=Op();
    var link=new S.RescueLink("test","10",12,76,q,stage,op.Id);
    var e=new S.Rescue(link,ret.Id,V(2),V(3),V(4),V(5),true,true,true,false,0,false);
    S Open(string mode="main"){
        var s=new S(jobs,Path.GetFullPath($"rescue-{q}-{mode}.json"));s.AttachQuests(book);return s;
    }
    using(var s=Open("no-prior")){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stage);
        s.AttachJobRescue(true);
        Check(s.ObserveRescue(ret,e,(_,_,_)=>e)==-1,"no prior");
    }
    var kills=last.GetProperty("enemies").EnumerateArray().Select((x,i)=>
        new S.JobEnemyReceipt(76,x[0].GetInt32(),x[1].GetInt32(),100+i,100+i,i,i+1,true,true,true)).ToArray();
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,P(1));
        s.AttachJobRescue(true);
        if(q==68119){
            var g=new S.JobObjectEvent("test","10",12,op.Id,76,q,P(1),P(2),P(3),P(4),P(5),P(6),0,true,false,true,true,false,true,kills);
            Check(s.ObserveJobObjectEvent(op,g,(_,_,_)=>g,true)==3,"prior encounter");
            var early=Op();var bad=e with{Token=early.Id};
            Check(s.ObserveRescue(early,bad,(_,_,_)=>bad)==-1,"cannot skip dialogue");
        }else if(q==67244){
            var g=new S.JobGroup("test","10",12,op.Id,76,q,P(1),P(2),P(3),P(4),P(5),true,false,true,true,false,true,kills);
            Check(s.ObserveJobGroup(op,g,(_,_,_)=>g,true)==stage,"contact group");
        }else{
            var g=new S.JobRangeEvent("test","10",12,op.Id,76,q,P(1),P(2),P(3),P(4),P(5),P(6),0,true,false,true,true,false,true,kills);
            if(q==68099 || q==70388){
                void Reject(S.JobRangeEvent x){
                    var o=Op();var bad=x with{Token=o.Id};
                    Check(s.ObserveJobRangeEvent(o,bad,(_,_,_)=>bad,true)==-1,"bad range");rejected++;
                }
                Reject(g with{Kills=kills.Skip(1).ToArray()});
                Reject(g with{Kills=kills.Select(k=>k with{Base=1046398}).ToArray()});
                Reject(g with{Kills=kills.Select(k=>k with{Attributed=false}).ToArray()});
                Reject(g with{Kills=kills.Select(k=>k with{Encounter=77}).ToArray()});
                Reject(g with{Entered=false});
                Reject(g with{Cancelled=true});
                Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==P(1),"no progress");
            }
            Check(s.ObserveJobRangeEvent(op,g,(_,_,_)=>g,true)==stage,"range");
        }
    }
    if(q==68119){
        using var between=Open();
        Check(!between.QuestTalk(Op(),q,1021775).Accepted,"wrong actor");
        Check(between.QuestTalk(Op(),q,1021774).Accepted,"required dialogue");
    }
    using(var s=Open()){
        Check(!s.QuestTalk(Op(),q,V(3)).Accepted,"generic");
        Check(s.ObserveRescue(ret,e,(_,_,_)=>e)==-1,"off");
        s.AttachJobRescue(true);
        foreach(var bad in new[]{e with{Link=link with{Attempt=13}},e with{Link=link with{Encounter=77}},
            e with{Link=link with{Operation="other"}},e with{Link=link with{Character="11"}},
            e with{Slot=99},e with{Npc=0},e with{Zone=0},e with{Placement=0},e with{Active=false},
            e with{Dispatched=false},e with{Helped=false},e with{Cancelled=true},e with{Counter=1},e with{Flag=true}}){
            var o=Op();var x=bad with{Token=o.Id};
            Check(s.ObserveRescue(o,x,(_,_,_)=>x)==-1,"invalid");rejected++;
        }
        var stale=Op();var wrong=e with{Token=stale.Id};
        Check(s.ObserveRescue(stale,wrong,(_,_,_)=>wrong with{Helped=false})==-1,"host");
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==stage,"changed");
        Check(s.ObserveRescue(ret,e,(_,_,_)=>e)==next,"credit "+q);
    }
    using(var s=Open()){
        s.AttachJobRescue(true);
        Check(s.ObserveRescue(ret,e,(_,_,_)=>e)==next,"retry");
        var o=Op();var x=e with{Token=o.Id};
        Check(s.ObserveRescue(o,x,(_,_,_)=>x)==-1,"duplicate");
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==next,"saved");stages++;
        if(q==68119){
            Check(!s.QuestTalk(Op(),q,1021775).Accepted,"different placement");
            Check(s.QuestTalk(Op(),q,1021778).Accepted,"next dialogue");
        }
        if(q==68099){
            var c=Op();
            var contact=new S.ListenerContact("test","10",c.Id,12,q,6,5,21,1021877,154,6879068,0,1,true,true,true,false,false);
            Check(s.ObserveListenerContact(c,contact,(_,_,_)=>contact,true)==7,"find after rescue");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,stages,rejected}));
