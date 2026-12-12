using System.Text.Json;
using Reimagined.Runs;
using Q = Reimagined.Runs.QuestJobIdentity;

var catalog=JobData.LoadManifest(args[0]);
var rules=new QuestRules(QuestCatalog.Load(args[1]));
using var src=JsonDocument.Parse(File.ReadAllBytes(args[2]));
var data=src.RootElement;
var jobs=data.GetProperty("jobs").EnumerateArray().ToArray();
int checks=0, prepared=0, unsupported=0, matrix=0, jobLevelPass=0;
int allowed=0, refused=0, hostPass=0, oldFalsePositive=0, missing=0;
void Check(bool value,string text)
{
    if (!value) throw new InvalidDataException(text);
    checks++;
}
int I(JsonElement row,string key) => row.GetProperty(key).GetInt32();
var absent=new List<int>();
foreach (var row in jobs)
{
    int id=I(row,"id");
    string code=row.GetProperty("code").GetString()!;
    bool formal=row.GetProperty("manifest").GetBoolean();
    var actor=new Career { SelectedJobId=code };
    Check(Q.Identify(code)==null && Q.Identify(code,true)==id,"lookup");
    Check(Q.Identify(code.ToLowerInvariant(),true)==null && Q.Identify(code+" ",true)==null,"imprecise");
    var recorded=new QuestProgress { AcceptJob=id };
    Check(Q.ReadRecorded(recorded)==null && Q.ReadRecorded(recorded,true)==code,"recorded");
    Check(Q.ForNewAcceptance(catalog,actor,true)==null,"locked");
    actor.UnlockedJobs.Add(code);
    Check(Q.ForNewAcceptance(catalog,actor)==null,"default");
    Check(Q.ForNewAcceptance(new SkillCatalog(),actor,true)==null,"empty catalog");
    // A missing old value remains missing even when the current job is known.
    recorded.AcceptJob=0;
    Check(Q.ReadRecorded(recorded,true)==null && recorded.AcceptJob==0,"zero inferred");
    var legacy=QuestCatalog.ClassJobIds.GetValueOrDefault(code,0);
    if (legacy==0) { absent.Add(id); ++missing; }
    else Check(legacy==id,"old mapping disagreement");
    Check(formal==catalog.Jobs.Any(j=>j.Id==code) && formal==catalog.Kits.ContainsKey(code),"job data");
    if (formal)
    {
        Check(Q.ForNewAcceptance(catalog,actor,true)==id && legacy==id,"loaded");
        ++prepared;
    }
    else
    {
        Check(Q.ForNewAcceptance(catalog,actor,true)==null && legacy==0,"unavailable");
        ++unsupported;
    }
    foreach (var entry in data.GetProperty("category35").EnumerateObject())
    {
        int quest=int.Parse(entry.Name), min=entry.Value.GetInt32();
        Check(Q.MeetsCategory35(quest,id,code,min)==null,"default clause");
        bool expected=id is >=8 and <=18;
        Check(Q.MeetsCategory35(quest,id,code,min,true)==expected,"native membership");
        Check(Q.MeetsCategory35(quest,id,code,min-1,true)==false,"minimum");
        Check(Q.MeetsCategory35(quest,id==8?9:8,code,min,true)==false,"ID/code mismatch");
        if (expected) ++jobLevelPass;
        ++matrix;
    }
    foreach (int quest in new[] {67087,69428})
    {
        var def=rules.Catalog.Find(quest)!;
        var at=data.GetProperty("proof").GetProperty(quest.ToString());
        int npc=I(at,"issuer"),loc=I(at,"location"),territory=I(at,"territory");
        var log=new ClientQuestLog();
        actor.ClientQuests=log;
        if (formal) actor.Progress[catalog.ProgressionTrack(code)]=new JobProgress { Level=def.Level };
        Check(!rules.Catalog.Reachable(quest),"registered");
        Check(Q.Preview(rules,log,quest,npc,loc,territory,id,code,def.Level)=="disabled","preview default");
        Check(Q.HostBlock(catalog,actor,rules,quest,npc,loc,territory)=="disabled","host default");
        Check(Q.Preview(rules,log,quest,npc,loc,territory,id,code,def.Level,true)=="prerequisite","missing prerequisite");
        log.Completed.Add(quest==67087 ? 67634 : 69385);
        Check(Q.Preview(rules,log,quest,npc,loc,territory,id,code,def.Level-1,true)=="level","level");
        Check(Q.Preview(rules,log,quest,npc+1,loc,territory,id,code,def.Level,true)=="issuer","wrong issuer");
        Check(Q.Preview(rules,log,quest,npc,loc+1,territory,id,code,def.Level,true)=="issuer","wrong Level");
        Check(Q.Preview(rules,log,quest,npc,loc,territory+1,id,code,def.Level,true)=="issuer","wrong territory");
        Check(Q.Preview(rules,log,quest,npc,loc,territory,0,code,def.Level,true)=="class","zero");
        string? host=Q.HostBlock(catalog,actor,rules,quest,npc,loc,territory,true);
        if (host==null) ++hostPass;
        Check(host==(formal ? "class" : "job-unavailable"),"ineligible host");
        var reason=Q.Preview(rules,log,quest,npc,loc,territory,id,code,def.Level,true);
        if (id is >=8 and <=18)
        {
            Check(reason==null,"native review");
            var (progress,entry)=rules.Accept(log,def,id);
            Check(entry.AcceptJob==id && entry.Seq==255 && Q.ReadRecorded(progress,true)==code,"pure preview");
            actor.SelectedJobId="PLD";
            Check(Q.ReadRecorded(progress,true)==code,"relabelled after job change");
            actor.SelectedJobId=code;
            Check(rules.CompleteBlock(log,def,def.ReceiverNpc)=="not-ready" &&
                !rules.HandOver(log,def,def.ReceiverNpc).Ok && !rules.Talk(log,def,def.ReceiverNpc).Ok,"bypass");
            Check(Q.Preview(rules,log,quest,npc,loc,territory,id,code,def.Level,true)=="already-active","repeated accept");
            Check(!log.Completed.Contains(quest) && actor.RewardedQuestIds.Count==0,"award");
            ++allowed;
        }
        else
        {
            if (rules.AcceptBlock(log,def,code,def.Level,0)==null) ++oldFalsePositive;
            Check(reason=="class" && log.Active.Count==0,"wrong class");
            ++refused;
        }
    }
}
foreach (int bad in new[] {-1,0,43,44,45,46,255})
    Check(Q.ReadRecorded(new QuestProgress { AcceptJob=bad },true)==null,"out of range");
Check(Q.ReadRecorded(null,true)==null && Q.Identify(null,true)==null && Q.Identify("ADV",true)==null,"unknown");
Check(Q.MeetsCategory35(67820,19,"PLD",60,true)==null,"out of scope");
Check(prepared==19 && unsupported==23 && missing==23 && matrix==4284 && jobLevelPass==1122,"matrix");
Check(allowed==22 && refused==62 && hostPass==0,"review scope");
Console.WriteLine(JsonSerializer.Serialize(new { checks,prepared,unsupported,absent,matrix,jobLevelPass,
    allowed,refused,oldFalsePositive,hostPass,awards=0 }));
