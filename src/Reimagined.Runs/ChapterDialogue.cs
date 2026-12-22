using System.Numerics;

namespace Reimagined.Runs;

// Off by default. Only the in-process scene controller may attest to completion.
// Data alignment is provisional. No client request handler grants this transition.
public sealed record DialogueContact(int Quest,int Seq,int Next,int Zone,int Actor,int Site,
    int Scene,string Clips,bool Choice,bool Motion,Vector3 Point);
public sealed record DialogueObservation(int Quest,int Seq,int Zone,int Actor,int Site,int Scene,
    string Clips,bool ChoiceResolved,bool MotionFinished,bool Finished,bool Cancelled);

public sealed partial class RunService
{
    private static readonly DialogueContact[] Contacts =
    [
        new(67783,1,2,418,1016823,6273303,2,"",true,false,new(124.846f,24.459f,0.644f)),
        new(67783,2,255,419,1016828,6211158,7,"",false,true,new(169.271f,-14.529f,36.71f)),
        new(68503,1,2,131,1001821,2621121,5,"1624",false,false,new(-24.123f,38.001f,85.313f)),
        new(68503,2,3,130,1024122,7075135,6,"",false,false,new(57.969f,3.983f,-121.538f)),
        new(69299,2,3,813,1032648,8259157,13,"",false,true,new(768.662f,21.381f,-8.457f)),
        new(69299,3,255,813,1032498,8259159,19,"2234",false,false,new(628.713f,94.386f,-645.906f)),
        new(69548,1,2,129,1001029,4054953,6,"2434",false,false,new(9.193f,20.981f,-15.184f)),
        new(69548,3,255,128,1000915,4055708,17,"",false,false,new(18.387f,47.593f,-162.097f)),
        new(69548,3,255,128,1000918,1904987,18,"",false,false,new(84.114f,44.428f,132.36f)),
        new(69954,1,2,963,1040373,8953470,8,"",false,false,new(-0.307f,0.0f,-2.099f)),
        new(69954,2,3,963,1040374,8953472,9,"",false,false,new(-145.793f,4.0f,-83.954f)),
        new(69954,3,4,963,1040375,8953473,10,"",true,true,new(-172.159f,4.061f,-87.889f)),
        new(69954,5,6,963,1037318,8861124,20,"",true,false,new(-4.091f,3.0f,-203.854f)),
        new(69954,6,255,963,1040379,8953477,31,"2664",false,false,new(8.03f,3.02f,-198.184f)),
        new(70131,1,2,1089,1043790,9328482,8,"",false,false,new(-10.331f,359.199f,-106.678f)),
        new(70131,1,2,1089,1043791,9328486,9,"",false,false,new(-9.85f,350.607f,-61.529f)),
        new(70131,1,2,1089,1043792,9328498,10,"",false,false,new(4.074f,350.63f,-49.452f)),
        new(70131,2,3,1089,1043814,9329984,15,"",true,false,new(0.695f,-698.054f,-139.728f)),
        new(70131,3,255,1089,1043816,9330004,22,"",true,false,new(13.612f,359.199f,-110.116f)),
        new(70280,2,3,819,1033908,8443146,6,"",false,false,new(-63.599f,-17.722f,-264.729f)),
        new(70280,3,255,819,1045690,9929001,7,"3159",false,false,new(-168.898f,-45.721f,-167.815f)),
        new(70418,1,2,1188,1046676,10269018,5,"3291",false,false,new(-529.008f,122.122f,341.768f)),
        new(70418,3,4,1185,1047095,10276848,13,"",true,true,new(139.569f,-13.98f,10.626f)),
        new(70418,4,255,1185,1046624,10269434,19,"",false,false,new(-32.435f,-17.973f,184.627f)),
        new(70440,1,2,1189,1047592,10310819,6,"",false,false,new(561.504f,-142.512f,502.468f)),
        new(70440,1,2,1189,1047593,10310820,7,"",false,false,new(535.996f,-142.492f,497.974f)),
        new(70440,3,4,1189,1047595,10310822,10,"",false,true,new(626.973f,-137.126f,510.329f)),
        new(70440,4,255,1189,1047596,10310826,12,"",false,false,new(360.075f,-113.975f,595.026f)),
        new(68610,1,2,614,1025523,7343497,6,"",false,false,new(239.131f,0.931f,754.134f)),
        new(69179,1,2,814,1030294,7935271,4,"",true,false,new(-142.123f,352.346f,-189.463f)),
        new(69313,2,3,820,1033830,8371070,11,"2323",false,false,new(23.819f,82.048f,16.342f)),
        new(69934,1,2,959,1039987,8951784,4,"2642,2643",false,false,new(189.258f,63.31f,467.46f)),
        new(70128,1,2,957,1039655,9327981,2,"",false,true,new(-478.294f,4.851f,22.507f)),
        new(70128,2,3,957,1039627,9160609,7,"",true,false,new(-270.225f,0.079f,605.933f)),
        new(70128,3,4,1056,1039663,9328217,13,"",false,false,new(110.829f,-350.0f,-81.946f)),
        new(70415,1,2,1185,1046764,10314350,3,"",false,false,new(139.97f,-14.0f,12.428f)),
        new(70415,2,3,1185,1046766,10314674,6,"3285",false,false,new(55.256f,-14.0f,88.017f)),
        new(70481,1,2,1191,1048140,10416110,6,"",false,false,new(-609.872f,-13.388f,-565.461f)),
        new(70495,1,2,1192,1048014,10406987,5,"",true,false,new(-0.115f,50.125f,363.082f)),
        new(70840,1,2,1186,1053865,11555152,7,"",false,false,new(-70.709f,42.807f,-546.938f)),
        new(70907,1,2,1192,1054576,11860618,8,"",true,false,new(-0.168f,50.125f,364.858f)),
    ];

    public static IEnumerable<DialogueContact> ChapterContacts(int quest,int seq) =>
        Contacts.Where(x=>x.Quest==quest && x.Seq==seq);

    public bool ChapterDialogue(Operation op,DialogueObservation f) =>
        store.Mutate(op,new {kind="chapter-dialogue",f},state=>
        {
            if(Environment.GetEnvironmentVariable("OF_CHAPTER_DIALOGUE")!="1" ||
                f.Cancelled || !f.Finished) return false;
            var targets=ChapterContacts(f.Quest,f.Seq).ToArray();
            var t=targets.SingleOrDefault(x=>x.Actor==f.Actor && x.Site==f.Site);
            if(t==null || t.Zone!=f.Zone || t.Scene!=f.Scene || t.Clips!=f.Clips ||
                t.Choice!=f.ChoiceResolved || t.Motion!=f.MotionFinished) return false;
            var c=Own(state,op);
            if(QRules().Catalog.Find(f.Quest) is not {} q || q.NextSeq(f.Seq)!=t.Next ||
                BatchProgressBlock(c,q,f.Seq)!=null || BusyForExpansion(state,c) ||
                c.ClientQuests?.Active.GetValueOrDefault(q.Id) is not {} p) return false;
            int count=p.Credited?.Count??0;
            if(count>=targets.Length || p.Counters.GetValueOrDefault("UI8AL")!=count ||
                p.Credited!=null && !p.Credited.IsSubsetOf(targets.Select(x=>((long)x.Actor<<32)|(uint)x.Site)) ||
                !(p.Credited??=[]).Add(((long)t.Actor<<32)|(uint)t.Site)) return false;
            if(p.Credited.Count<targets.Length) p.Counters["UI8AL"]=p.Credited.Count;
            else
            {
                p.Counters.Remove("UI8AL");
                QuestRules.Advance(q,p);
            }
            return true;
        });
}
