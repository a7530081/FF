using Reimagined.Runs;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int checks=0,reopened=0,index=0;
void Check(bool ok){if(!ok)throw new InvalidOperationException("check "+checks);checks++;}
Operation Op()=>new($"op{++index}","test","10");
Environment.SetEnvironmentVariable("CODEX_REQUIRE_REWARD_ROWS","1");
const int q=67775;
var log=new ClientQuestLog();
Check(QuestLinkEvidence.Derive(null,null,true)==null);
Check(QuestLinkEvidence.Derive(log,new(){q},true)==null);
log.Completed.Add(q);
Check(QuestLinkEvidence.Derive(log,new(){q})==null);
Check(QuestLinkEvidence.Derive(log,new(){q-1},true)==null);
Check(QuestLinkEvidence.Derive(log,new(){q},true)==306);
log.Active.Add(q,new QuestProgress{Seq=255});
Check(QuestLinkEvidence.Derive(log,new(){q},true)==null);
for(int i=0;i<3;i++){
    var file=Path.GetFullPath($"test-{i}.json");
    RunService Open(){
        var r=new RunService(jobs,file);r.AttachItems(items,starter);r.AttachQuests(book);return r;
    }
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");
        Check(r.ReadLink(Op(),true)==null);
        if(i==0)r.QuestGrant(Op(),[q]);
        else{
            r.AtReport(Op(),q,5825,0);
            Check(r.ReadLink(Op(),true)==null);
            var o=r.QuestComplete(Op(),q,book.Find(q)!.ReceiverNpc,i==1?14392:5825);
            Check(i==1?o.Reason=="missing-reward-row":o.Cleared && o.Reward!.Gil==2793);
        }
        Check(r.ReadLink(Op(),false)==null);
        Check(r.ReadLink(Op(),true)==(i==2?306:(int?)null));
    }
    using(var r=Open()){
        Check(r.ReadLink(Op(),true)==(i==2?306:(int?)null));
        Check(r.ReadLink(Op(),false)==null);
        reopened++;
    }
}
Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(new{checks,reopened}));
