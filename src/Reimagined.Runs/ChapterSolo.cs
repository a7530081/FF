namespace Reimagined.Runs;

// Trusted controller observations only. No client message can submit a win.
// Range membership (including height) and prompt replies come from the host.
public sealed record ChapterSoloVisit(int Battle,int Instance,string Token,bool Won);
public sealed record ChapterSoloFact(int Quest,int Sequence,int Territory,int Actor,int Level,int Scene,
    bool Dispatched,bool Confirmed,bool Cancelled,int Emote=0,bool Inside=false,bool Active=false,
    int ReplyScene=0,bool ReplyAccepted=false,string? ClipIds=null);
public sealed record ChapterSoloResult(int Quest,int Battle,int Cfc,int Arena,int Instance,string Token,
    bool Complete,bool Won);

// Trusted in-process observations. The map marker is a search hint only.
// The caller must establish range membership and actual companion presence.
public sealed record ChapterEscortFact(int Quest,int Sequence,int Territory,int Marker,int Actor,
    int Companion,int Second,bool Active,bool Inside,bool Completed,bool Cancelled);

public sealed partial class RunService
{
    private static ChapterEscortFact? EscortStep(int quest,int seq)
    {
        int marker=(quest,seq) switch
        {
            (69972,1)=>8962229,(69972,2)=>8962231,(69972,3)=>8962233,(69972,4)=>8962235,
            (70470,4)=>10508706,(70470,5)=>10554525,(70470,6)=>10508710,_=>0
        };
        if(marker==0) return null;
        return quest==69972
            ? new(quest,seq,961,marker,1040149,1040149,0,true,true,true,false)
            : new(quest,seq,1186,marker,1048065,1048065,1048066,true,true,true,false);
    }

    public bool ChapterEscort(Operation op,ChapterEscortFact fact) =>
        store.Mutate(op,new {kind="chapter-escort",fact},state=>
        {
            var c=Own(state,op);
            if(Environment.GetEnvironmentVariable("OF_CHAPTER_ESCORT")!="1" ||
                EscortStep(fact.Quest,fact.Sequence)!=fact || QRules().Catalog.Find(fact.Quest) is not {} q ||
                BatchProgressBlock(c,q,fact.Sequence)!=null || BusyForExpansion(state,c) ||
                c.ClientQuests?.Active.GetValueOrDefault(q.Id) is not {ChapterSolo:null} p ||
                q.NextSeq(fact.Sequence)!=(fact.Sequence==(q.Id==69972?4:6)?255:fact.Sequence+1)) return false;
            QuestRules.Advance(q,p);
            return true;
        });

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

    public sealed record SoloRoute(ChapterSoloFact Prompt,int Battle,int Cfc,int Arena,
        System.Numerics.Vector3? Contact=null);

    // Two adjacent blocked stages. The confirmed prompt and positive movie reply
    // authorize a visit only. The journal remains retryable until the host wins.
    public static SoloRoute? PairedSolo(int id) => id switch
    {
        67775 => new(new(id,2,155,1016587,6185317,13,true,true,false,
            ReplyScene:14,ReplyAccepted:true,ClipIds:"1150"),5001,167,533,new(-133.899f,304.154f,-300.809f)),
        67885 => new(new(id,2,146,1017764,6433903,5,true,true,false,
            ReplyScene:6,ReplyAccepted:true,ClipIds:"1263"),5003,194,592,new(4.227f,0.9f,-9.72f)),
        67999 => new(new(id,1,612,1020399,6842033,6,true,true,false,
            ReplyScene:7,ReplyAccepted:true,ClipIds:"1391,1392,1393"),155,464,659,new(-115.801f,40.834f,-37.766f)),
        68010 => new(new(id,4,628,1020475,6843851,13,true,true,false,
            ReplyScene:14,ReplyAccepted:true,ClipIds:"1404"),5005,237,665,new(-52.14f,16.761f,-6.699f)),
        68563 => new(new(id,3,614,1024986,7226586,8,true,true,false,
            ReplyScene:9,ReplyAccepted:true,ClipIds:"1683"),178,469,634,new(-348.907f,1.23f,-344.122f)),
        69155 => new(new(id,2,815,1029771,7935164,16,true,true,false,
            ReplyScene:17,ReplyAccepted:true,ClipIds:"2029"),5031,680,860,new(5.839f,45.619f,-591.552f)),
        69167 => new(new(id,1,814,1030179,7942275,14,true,true,false,
            ReplyScene:15,ReplyAccepted:true,ClipIds:"2040"),191,664,863,new(167.651f,40.013f,563.195f)),
        69301 => new(new(id,2,817,1032509,8259972,11,true,true,false,
            ReplyScene:12,ReplyAccepted:true,ClipIds:"2238,2239"),5038,724,914,new(843.273f,-65.314f,-387.088f)),
        69551 => new(new(id,2,180,1035401,8545779,11,true,true,false,
            ReplyScene:12,ReplyAccepted:true,ClipIds:"2437"),5042,764,954,new(142.724f,24.405f,-634.525f)),
        69975 => new(new(id,1,958,1039668,8954365,3,true,true,false,
            ReplyScene:4,ReplyAccepted:true,ClipIds:"2689,2688,2687"),5049,804,1012,new(-389.957f,22.0f,501.854f)),
        70130 => new(new(id,3,1089,1043808,9329965,13,true,true,false,
            ReplyScene:14,ReplyAccepted:true,ClipIds:"2891,2890"),5062,874,1091,new(-1.481f,-698.0f,-150.809f)),
        70209 => new(new(id,1,958,1044257,9553372,11,true,true,false,
            ReplyScene:12,ReplyAccepted:true,ClipIds:"2974,2975,2976,2973"),5065,910,1120,new(485.099f,10.8f,-427.755f)),
        70419 => new(new(id,2,1185,1046681,10270210,4,true,true,false,
            ReplyScene:5,ReplyAccepted:true,ClipIds:"3292"),5068,828,1210,new(-194.781f,120.795f,-359.243f)),
        70478 => new(new(id,2,1191,1048122,10415384,6,true,true,false,
            ReplyScene:7,ReplyAccepted:true,ClipIds:"3371,3505,3370"),5075,998,1213,new(647.628f,145.905f,679.157f)),
        _ => null
    };
    private static SoloRoute? SoloFor(int id) => id switch
    {
        67180 => new(new(id,2,401,5010000,5859634,10,true,true,false,22,true,true),107,401,461),
        68085 => new(new(id,1,621,1021705,6870612,7,true,true,false),158,467,686),
        69174 => new(new(id,1,814,1030239,7943557,3,true,true,false),192,665,864),
        67142 => new(new(id,1,397,1011905,5789885,5,true,true,false),108,397,457),
        _ => PairedSolo(id)
    };

    private sealed record PromptReceipt(ChapterSoloVisit? Visit);

    public ChapterSoloVisit? StartChapterSolo(Operation op,ChapterSoloFact fact,int instance) =>
        store.Mutate<PromptReceipt>(op,new {kind="chapter-solo-start",fact,instance},state=>
        {
            var c=Own(state,op);
            int id=fact.Quest;
            if(!ChapterSoloEnabled || SoloFor(id) is not {} route || fact!=route.Prompt || instance<=0 ||
                QRules().Catalog.Find(id) is not {} q || BatchProgressBlock(c,q,fact.Sequence)!=null ||
                (route.Contact!=null && q.NextSeq(fact.Sequence)!=fact.Sequence+1) ||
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
            if(route.Contact!=null) QuestRules.Advance(q,p);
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
