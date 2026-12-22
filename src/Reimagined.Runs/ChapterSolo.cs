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
    // Position is a test staging hint. It must never substitute for a host range observation.
    public sealed record EscortStop(int Zone,int Marker,int Actor,int First,int Second,int Next,
        System.Numerics.Vector3 Position,bool Area)
    {
        public ChapterEscortFact Expected(int quest,int seq) =>
            new(quest,seq,Zone,Marker,Actor,First,Second,true,true,true,false);
    }

    public static EscortStop? EscortStep(int quest,int seq) => (quest,seq) switch
    {
        (69894,1) => new(962,8927128,1038584,1038584,0,2,new(47.715f,-16.251f,147.021f),false),
        (69894,2) => new(962,8927121,1038578,1038584,1038578,3,new(49.728f,-16.247f,145.234f),false),
        (69894,3) => new(962,8946510,1038578,1038584,1038578,4,new(-56.842f,-19.999f,130.784f),true),
        (69894,4) => new(962,8946511,1038578,1038584,1038578,5,new(0.0f,-1.46f,-0.345f),true),
        (69894,5) => new(962,8946512,1038578,1038584,1038578,6,new(66.014f,0.816f,-63.259f),true),
        (69894,6) => new(962,8946513,1038578,1038584,1038578,7,new(0.0f,36.996f,-142.415f),true),
        (69894,7) => new(962,8946514,1038578,1038584,1038578,8,new(149.38f,14.429f,-142.152f),true),
        (69894,8) => new(962,8946515,1038578,1038584,1038578,255,new(-83.0f,-3.367f,30.0f),true),
        (69903,1) => new(962,8912332,1038745,1038745,0,2,new(1.677f,41.376f,-140.98f),false),
        (69903,2) => new(962,8912333,1038746,1038745,1038746,3,new(2.567f,41.376f,-142.15f),false),
        (69903,3) => new(962,8956815,1040284,1038745,1038746,4,new(219.226f,25.01f,-160.578f),false),
        (69906,1) => new(957,8929590,1038608,1038608,0,2,new(197.561f,1.77f,738.0f),false),
        (69906,2) => new(957,8865411,1037625,1038608,0,3,new(176.49f,1.874f,799.226f),false),
        (69906,3) => new(957,8865412,1037626,1038608,0,4,new(166.64f,4.764f,681.752f),false),
        (69906,4) => new(957,8865410,1037624,1038608,0,5,new(213.941f,15.137f,517.732f),false),
        (69906,5) => new(957,9008956,1038608,1038608,0,255,new(200.0f,-0.6f,738.0f),true),
        (69914,2) => new(963,8933558,1040255,1040255,0,3,new(57.27f,-27.0f,177.566f),false),
        (69914,3) => new(963,8933560,1040256,1040255,0,4,new(-4.107f,-2.0f,85.435f),false),
        (69914,4) => new(963,8933562,1040257,1040255,0,5,new(-99.345f,20.0f,110.523f),false),
        (69914,5) => new(963,8933563,1040258,1040255,0,6,new(-149.408f,28.0f,171.131f),false),
        (69914,6) => new(963,8933565,1040259,1040255,0,255,new(-341.91f,55.0f,-70.597f),false),
        (69980,1) => new(956,8953934,1040402,1040402,0,2,new(494.807f,65.061f,-37.677f),false),
        (69980,2) => new(956,9022480,1037985,1040402,0,3,new(481.831f,66.162f,-108.533f),false),
        (69980,3) => new(956,8953946,1040402,1040402,0,4,new(423.876f,60.162f,-124.243f),true),
        (69980,4) => new(956,8953954,1040402,1040402,0,5,new(405.079f,60.162f,-118.95f),true),
        (69980,5) => new(956,8953971,1040402,1040402,0,6,new(462.797f,60.162f,-66.262f),true),
        (69980,6) => new(956,8953985,1040402,1040402,0,7,new(485.278f,61.113f,-93.752f),true),
        (69980,7) => new(956,9022480,1037985,1040402,0,255,new(481.831f,66.162f,-108.533f),false),
        (70068,2) => new(962,9160746,1039614,1039614,0,3,new(-9.515f,2.8f,-15.222f),false),
        (70068,3) => new(962,9160751,1039615,1039614,0,4,new(-297.132f,20.8f,-189.572f),false),
        (70068,4) => new(962,9160809,1039616,1039614,0,5,new(227.077f,25.041f,-159.201f),false),
        (70068,5) => new(962,9160861,1039614,1039614,0,255,new(-90.345f,-1.239f,8.982f),true),
        (70397,1) => new(1185,10312555,1046504,1046504,0,2,new(112.391f,-16.587f,142.3f),false),
        (70397,2) => new(1185,10359383,1046504,1046504,1046507,3,new(22.171f,-20.588f,94.377f),true),
        (70397,3) => new(1185,10359384,1046504,1046504,1046507,4,new(-12.637f,-5.666f,21.69f),true),
        (70397,4) => new(1185,10359385,1046504,1046504,1046507,5,new(104.829f,36.961f,-341.874f),true),
        (70397,5) => new(1185,10359386,1046504,1046504,1046507,255,new(41.995f,41.205f,-413.019f),true),
        (70398,1) => new(1185,10312581,1046509,1046509,0,2,new(43.147f,47.0f,-413.004f),false),
        (70398,2) => new(1185,10359390,1046508,1046509,1046508,3,new(114.588f,39.657f,-125.959f),true),
        (70398,3) => new(1185,10359391,1046508,1046509,1046508,4,new(-181.821f,30.217f,16.045f),true),
        (70398,4) => new(1185,10359392,1046509,1046509,1046508,5,new(-321.808f,-2.709f,-12.645f),true),
        (70398,5) => new(1185,10359393,1046508,1046509,1046508,255,new(-273.014f,-5.475f,129.57f),true),
        (69972,1) => new(961,8962229,1040149,1040149,0,2,new(464.241f,142.322f,-381.432f),true),
        (69972,2) => new(961,8962231,1040149,1040149,0,3,new(489.914f,134.843f,-195.748f),true),
        (69972,3) => new(961,8962233,1040149,1040149,0,4,new(770.942f,143.87f,-197.128f),true),
        (69972,4) => new(961,8962235,1040149,1040149,0,255,new(761.258f,142.026f,-411.905f),true),
        (70470,4) => new(1186,10508706,1048065,1048065,1048066,5,new(-318.911f,6.629f,-0.88f),true),
        (70470,5) => new(1186,10554525,1048065,1048065,1048066,6,new(-366.023f,10.618f,126.647f),true),
        (70470,6) => new(1186,10508710,1048065,1048065,1048066,255,new(-396.113f,9.152f,266.114f),true),
        (70132,1) => new(1077,9330157,1043822,1043822,0,2,new(-30.026f,-0.51f,33.803f),false),
        (70132,3) => new(1077,9330406,1043822,1043822,0,4,new(28.819f,-3.228f,-12.632f),true),
        (70132,4) => new(1077,9330407,1043822,1043822,0,5,new(26.659f,-3.138f,-3.182f),true),
        (70132,5) => new(1077,9441798,1043822,1043822,0,6,new(97.323f,-7.006f,-5.64f),true),
        (70132,6) => new(1077,9330403,1043833,1043822,0,7,new(61.711f,-0.148f,46.474f),false),
        (70132,7) => new(1077,9330404,1043834,1043822,0,8,new(56.221f,16.517f,82.23f),false),
        (70132,8) => new(1077,9330405,1043835,1043822,0,255,new(134.432f,24.3f,60.513f),false),
        (70281,2) => new(820,9930690,1045639,1045639,0,3,new(21.958f,82.048f,18.479f),false),
        (70281,4) => new(820,9930672,1045636,1045639,1045640,255,new(27.97f,82.05f,-8.255f),false),
        (70900,2) => new(1186,11859350,1054509,1054509,0,3,new(291.456f,50.75f,153.798f),false),
        (70900,5) => new(1186,12086938,1056092,1054509,0,255,new(350.816f,60.0f,76.803f),false),
        _ => null
    };

    public sealed record EscortGroup(string Counter,EscortStop[] Members);
    public static EscortGroup? EscortContacts(int quest,int seq) => (quest,seq) switch
    {
        (70132,2) => new("UI8AL",[new(1077,9330261,1043829,1043822,0,3,new(-47.25f,-0.51f,-22.557f),false),new(1077,9330262,1043830,1043822,0,3,new(35.157f,-0.51f,-38.641f),false),new(1077,9330263,1043831,1043822,0,3,new(-12.696f,-0.51f,-49.425f),false)]),
        (70281,3) => new("UI8AL",[new(820,9930656,1045634,1045639,1045640,4,new(-93.395f,-0.82f,28.559f),false),new(820,9930655,1045633,1045639,1045640,4,new(14.782f,23.1f,11.527f),false),new(820,9930657,1045635,1045639,1045640,4,new(39.283f,83.001f,-61.358f),false)]),
        (70900,3) => new("UI8AH",[new(1186,11859348,1054508,1054509,0,4,new(377.319f,50.75f,115.129f),false),new(1186,12086936,1056090,1054509,0,4,new(341.298f,50.736f,146.685f),false),new(1186,12086937,1056091,1054509,0,4,new(349.172f,50.736f,198.413f),false)]),
        (70900,4) => new("UI8AH",[new(1186,11859342,1054506,1054509,0,5,new(465.458f,60.0f,196.598f),false),new(1186,11859347,1054507,1054509,0,5,new(465.3f,59.979f,149.801f),false)]),
        _ => null
    };

    public bool ChapterEscort(Operation op,ChapterEscortFact fact) =>
        store.Mutate(op,new {kind="chapter-escort",fact},state=>
        {
            var c=Own(state,op);
            var group=EscortContacts(fact.Quest,fact.Sequence);
            var stop=group==null ? EscortStep(fact.Quest,fact.Sequence) :
                group.Members.SingleOrDefault(m=>m.Actor==fact.Actor);
            if(Environment.GetEnvironmentVariable("OF_CHAPTER_ESCORT")!="1" || stop==null ||
                stop.Expected(fact.Quest,fact.Sequence)!=fact || QRules().Catalog.Find(fact.Quest) is not {} q ||
                BatchProgressBlock(c,q,fact.Sequence)!=null || BusyForExpansion(state,c) ||
                c.ClientQuests?.Active.GetValueOrDefault(q.Id) is not {ChapterSolo:null} p ||
                q.NextSeq(fact.Sequence)!=stop.Next) return false;
            if(group!=null)
            {
                int count=p.Credited?.Count??0;
                if(count>=group.Members.Length || p.Counters.GetValueOrDefault(group.Counter)!=count ||
                    p.Credited!=null && !p.Credited.IsSubsetOf(group.Members.Select(m=>((long)m.Actor<<32)|(uint)m.Marker)) ||
                    !(p.Credited??=[]).Add(((long)stop.Actor<<32)|(uint)stop.Marker)) return false;
                if(p.Credited.Count<group.Members.Length)
                {
                    p.Counters[group.Counter]=p.Credited.Count;
                    return true;
                }
                p.Counters.Remove(group.Counter);
            }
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
