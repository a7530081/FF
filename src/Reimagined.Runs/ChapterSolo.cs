namespace Reimagined.Runs;

// Trusted controller observations only. No client message can submit a win.
// Range membership (including height) and prompt replies come from the host.
public sealed record ChapterSoloVisit(int Battle,int Instance,string Token,bool Won);
public sealed record ChapterSoloFact(int Quest,int Sequence,int Territory,int Actor,int Level,int Scene,
    bool Dispatched,bool Confirmed,bool Cancelled,int Emote=0,bool Inside=false,bool Active=false);
public sealed record ChapterSoloResult(int Quest,int Battle,int Cfc,int Arena,int Instance,string Token,
    bool Complete,bool Won);

public sealed partial class RunService
{
    private static bool ChapterSoloEnabled => MsqBatchCatalog.Enabled &&
        Environment.GetEnvironmentVariable("OF_CHAPTER_SOLO")=="1";

    // No reward is issued by these transitions. They end at the existing NPC report.
    public bool ChapterLook(Operation op,ChapterSoloFact fact) =>
        store.Mutate(op,new {kind="chapter-look",fact},state=>
        {
            var c=Own(state,op);
            if(!ChapterSoloEnabled || fact!=new ChapterSoloFact(67180,1,401,5010000,5859631,3,true,true,false,22,true,true) ||
                QRules().Catalog.Find(67180) is not {} q ||
                BatchProgressBlock(c,q,1)!=null || q.NextSeq(1)!=2 ||
                c.ClientQuests?.Active.GetValueOrDefault(67180) is not {ChapterSolo:null} p ||
                p.Counters.GetValueOrDefault("UI8AL")!=0) return false;
            QuestRules.Advance(q,p);
            return true;
        });

    private sealed record SoloRoute(ChapterSoloFact Prompt,int Battle,int Cfc,int Arena);
    private static SoloRoute? SoloFor(int id) => id switch
    {
        67180 => new(new(id,2,401,5010000,5859634,10,true,true,false,22,true,true),107,401,461),
        68085 => new(new(id,1,621,1021705,6870612,7,true,true,false),158,467,686),
        69174 => new(new(id,1,814,1030239,7943557,3,true,true,false),192,665,864),
        67142 => new(new(id,1,397,1011905,5789885,5,true,true,false),108,397,457),
        _ => null
    };

    private sealed record PromptReceipt(ChapterSoloVisit? Visit);

    public ChapterSoloVisit? StartChapterSolo(Operation op,ChapterSoloFact fact,int instance) =>
        store.Mutate<PromptReceipt>(op,new {kind="chapter-solo-start",fact,instance},state=>
        {
            var c=Own(state,op);
            int id=fact.Quest;
            if(!ChapterSoloEnabled || SoloFor(id) is not {} route || fact!=route.Prompt || instance<=0 ||
                QRules().Catalog.Find(id) is not {} q || BatchProgressBlock(c,q,fact.Sequence)!=null ||
                c.ClientQuests?.Active.GetValueOrDefault(id) is not {ChapterSolo:null} p ||
                p.Counters.GetValueOrDefault("UI8AL")!=0 || BusyForExpansion(state,c)) return new PromptReceipt(null);
            p.ChapterSolo=new(route.Battle,instance,Guid.NewGuid().ToString("N"),false);
            return new PromptReceipt(p.ChapterSolo);
        }).Visit;

    public bool EndChapterSolo(Operation op,ChapterSoloResult result) =>
        store.Mutate(op,new {kind="chapter-solo-result",result},state=>
        {
            var c=Own(state,op);
            int id=result.Quest;
            if(!ChapterSoloEnabled || SoloFor(id) is not {} route ||
                (result.Battle,result.Cfc,result.Arena)!=(route.Battle,route.Cfc,route.Arena) ||
                !result.Complete || QRules().Catalog.Find(id) is not {} q ||
                BatchProgressBlock(c,q,route.Prompt.Sequence)!=null ||
                c.ClientQuests?.Active.GetValueOrDefault(id) is not {ChapterSolo:{Won:false} visit} p ||
                visit.Instance!=result.Instance || visit.Token!=result.Token || visit.Battle!=result.Battle)
                return false;
            // A terminal loss consumes this attempt. It cannot subsequently win.
            if(!result.Won) {p.ChapterSolo=null;return true;}
            p.ChapterSolo=visit with {Won=true};
            QuestRules.Advance(q,p);
            return true;
        });

    public bool ReturnChapterSolo(Operation op,ChapterSoloFact fact,ChapterSoloVisit attempt) =>
        store.Mutate(op,new {kind="chapter-solo-arrival",fact,attempt},state=>
        {
            var c=Own(state,op);
            if(!ChapterSoloEnabled || fact!=new ChapterSoloFact(68085,2,621,5020000,6872405,16,true,true,false) ||
                QRules().Catalog.Find(68085) is not {} q ||
                BatchProgressBlock(c,q,2)!=null ||
                c.ClientQuests?.Active.GetValueOrDefault(68085) is not {ChapterSolo:{Battle:158,Won:true} v} p ||
                v!=(attempt with {Won=true})) return false;
            QuestRules.Advance(q,p);
            return true;
        });
}
