namespace Reimagined.Runs;

// Pure preflight. The caller owns the ordered, persisted evidence and any payment.
public static class ClassAdvance
{
    public sealed record Goal(int Seq,string Kind,int[] Targets,int Count,int Action,int[] Items,bool Distinct);
    public sealed record Rule(int Id,string Job,int Level,int[] Prior,bool Any,int Sibling,Goal[] Goals,int[] Battles,
        int[] EntryScenes,int ChoiceCount,int Skill,int[] SystemRewards);
    public sealed record Evidence(long Attempt,int Quest,int Seq,string Kind,long Receipt,int Target,int Action,
        int[] Items,bool Success,bool Cancelled,bool ContextConfirmed,bool Entered=false,bool Won=false,bool Returned=false);
    public sealed record Result(bool Ready,string Reason,int Next,int Skill,int[] SystemRewards);
    public static Rule? Find(int id,bool enabled=false)=>!enabled?null:id switch {
        65792=>new(65792,"GLA",5,[65789,65822],true,0,[new(0,"accept",[1001739],1,0,[],false),new(1,"use-emote",[1003984,1003990,1003992,1003994],4,23,[],true),new(2,"use-emote",[1004222],1,23,[],true),new(3,"talk",[1001353],1,0,[],true),new(4,"talk",[1001739],1,0,[],true),new(5,"talk",[1003985],1,0,[],true),new(6,"event-death",[3968834,4148249],2,0,[],true),new(7,"deliver-item",[1003985],1,0,[2000524],false),new(255,"report",[1001739],1,0,[],false)],[],[],5,0,[]),
        65797=>new(65797,"GLA",10,[65792,65789],false,65824,[new(0,"accept",[1001739],1,0,[],false),new(1,"kill-UI8AL",[923],2,0,[],false),new(2,"talk",[1002296],1,0,[],true),new(3,"talk",[1001739],1,0,[],true),new(4,"wait-at-location",[2001426],1,10,[],false),new(5,"talk",[1003945],1,0,[],true),new(255,"report",[1001739],1,0,[],false)],[19],[5],5,0,[6]),
        65798=>new(65798,"GLA",15,[65797,65824],true,0,[new(0,"accept",[1001739],1,0,[],false),new(1,"kill-UI8AH",[1177],1,0,[],false),new(2,"talk",[1004224],1,0,[],true),new(3,"talk",[1001739],1,0,[],true),new(4,"talk",[1004091],1,0,[],true),new(255,"report",[1001739],1,0,[],false)],[20],[40],5,24,[]),
        65824=>new(65824,"GLA",10,[65822,65792],false,65797,[new(0,"accept",[1001739],1,0,[],false),new(1,"open-counter",[923],0,0,[],false),new(2,"talk",[1002296],1,0,[],true),new(3,"talk",[1001739],1,0,[],true),new(4,"wait-at-location",[2001756],1,12,[],false),new(5,"talk",[1003945],1,0,[],true),new(255,"report",[1001739],1,0,[],false)],[19],[7],5,0,[]),
        66090=>new(66090,"PGL",5,[66089,66069],true,0,[new(0,"accept",[1003817],1,0,[],false),new(1,"interact-eobj",[2001280,2001281,2001282,2001283,2001285],5,0,[],true),new(2,"deliver-item",[1003817],1,0,[2000423],false),new(3,"open-event",[4068746],0,0,[],false),new(255,"report",[1003817],1,0,[],false)],[],[],5,0,[]),
        66091=>new(66091,"PGL",10,[66090,66069],false,66234,[new(0,"accept",[1003817],1,0,[],false),new(1,"interact-eobj",[2001514,2001515,2001516,2001517,2001518,2001718,2001719,2001720,2001721,2001722],5,53,[],true),new(2,"talk",[1003817],1,0,[],true),new(3,"skill-hit-UI8BH",[266],3,56,[],false),new(255,"report",[1003817],1,0,[],false)],[],[],5,0,[6]),
        66094=>new(66094,"PGL",15,[66091,66234],true,0,[new(0,"accept",[1003817],1,0,[],false),new(1,"kill-UI8AL",[216],5,0,[],false),new(2,"deliver-item",[1003822],1,0,[2000408],false),new(3,"talk",[1001445,1001578,1004148],3,0,[],true),new(4,"talk",[1003822],1,0,[],true),new(5,"wait-at-location",[2001349],1,11,[],false),new(6,"talk",[1004149],1,0,[],true),new(255,"report",[1003827],1,0,[],false)],[30],[14],5,25761,[]),
        66234=>new(66234,"PGL",10,[66090,66089],false,66091,[new(0,"accept",[1003817],1,0,[],false),new(1,"interact-eobj",[2001790,2001791,2001792,2001793,2001794,2001795,2001798,2001799,2001800,2001801,2001802],5,53,[],true),new(2,"talk",[1003817],1,0,[],true),new(3,"skill-hit-UI8BH",[266],3,56,[],false),new(255,"report",[1003817],1,0,[],false)],[],[],5,0,[]),
        65849=>new(65849,"MRD",5,[65847,65848],true,0,[new(0,"accept",[1000927],1,0,[],false),new(1,"talk",[1002680],1,0,[],true),new(2,"talk",[1002108],1,0,[],true),new(3,"interact-eobj",[2001480,2001481,2001482,2001493],3,31,[],true),new(4,"talk",[1002108],1,0,[],true),new(5,"interact-eobj",[2001483,2001484,2001485],3,31,[],true),new(6,"talk",[1002108],1,0,[],true),new(7,"talk",[1000927],1,0,[],true),new(8,"talk",[1002679],1,0,[],true),new(9,"interact-eobj",[2000284],1,0,[],true),new(10,"enter-area",[4021393],1,0,[],false),new(255,"report",[1000927],1,0,[],false)],[25],[33],5,0,[]),
        65850=>new(65850,"MRD",10,[65847,65849],false,65851,[new(0,"accept",[1000927],1,0,[],false),new(1,"kill-UI8AL",[408],3,0,[],false),new(2,"talk",[1000927],1,0,[],true),new(3,"event-death",[3633023],1,0,[],true),new(255,"report",[1000927],1,0,[],false)],[],[],5,0,[6]),
        65852=>new(65852,"MRD",15,[65850,65851],true,0,[new(0,"accept",[1000927],1,0,[],false),new(1,"talk",[1002110],1,0,[],true),new(2,"event-death",[3633691],1,0,[],true),new(3,"talk",[1000927],1,0,[],true),new(4,"talk",[1002111],1,0,[],true),new(5,"interact-eobj",[2001486],1,0,[],true),new(6,"talk",[1002111],1,0,[],true),new(255,"report",[1000927],1,0,[],false)],[],[],5,46,[]),
        65851=>new(65851,"MRD",10,[65848,65849],false,65850,[new(0,"accept",[1000927],1,0,[],false),new(1,"kill-UI8AL",[408],3,0,[],false),new(2,"talk",[1000927],1,0,[],true),new(3,"event-death",[3633026],1,0,[],true),new(255,"report",[1000927],1,0,[],false)],[],[],5,0,[]),
        65583=>new(65583,"LNC",5,[65559,65754],true,0,[new(0,"accept",[1000254],1,0,[],false),new(1,"open-event",[3776272],0,0,[],false),new(2,"talk",[1000254],1,0,[],true),new(3,"open-event",[3777647,3777654],0,0,[],false),new(4,"talk",[1000251],1,0,[],true),new(255,"report",[1000254],1,0,[],false)],[],[],5,0,[]),
        65571=>new(65571,"LNC",10,[65583,65559],false,65679,[new(0,"accept",[1000254],1,0,[],false),new(1,"event-death",[3785539],1,0,[],true),new(2,"event-death",[3785703],1,0,[],true),new(255,"report",[1000254],1,0,[],false)],[],[],5,0,[6]),
        65591=>new(65591,"LNC",15,[65571,65679],true,0,[new(0,"accept",[1000254],1,0,[],false),new(1,"talk",[1001194],1,0,[],true),new(2,"event-death",[3790598],1,0,[],true),new(3,"talk",[1001194],1,0,[],true),new(4,"wait-at-location",[2000920],1,13,[],false),new(255,"report",[1000254],1,0,[],false)],[7],[98],5,90,[]),
        65679=>new(65679,"LNC",10,[65583,65668],false,65571,[new(0,"accept",[1000254],1,0,[],false),new(1,"event-death",[3785539],1,0,[],true),new(2,"event-death",[3785703],1,0,[],true),new(255,"report",[1000254],1,0,[],false)],[],[],5,0,[]),
        65582=>new(65582,"ARC",5,[65557,65755],true,0,[new(0,"accept",[1000200],1,0,[],false),new(1,"interact-eobj",[2000925,2000926,2000927,2000928,2000929,2000930,2000931,2000934],6,97,[],true),new(2,"talk",[1000200],1,0,[],true),new(3,"kill-UI8AL",[5],8,0,[],false),new(3,"kill-UI8BH",[32],8,0,[],false),new(255,"report",[1000200],1,0,[],false)],[],[],5,0,[]),
        65603=>new(65603,"ARC",10,[65582,65557],false,65670,[new(0,"accept",[1000200],1,0,[],false),new(1,"talk",[1000199],1,0,[],true),new(2,"interact-eobj",[2000936,2000937,2000938,2000939,2000940,2001171,2001173,2001174],6,97,[],true),new(3,"talk",[1000199],1,0,[],true),new(4,"kill-UI8AL",[39],8,0,[],false),new(4,"kill-UI8BH",[12],8,0,[],false),new(5,"talk",[1000199],1,0,[],true),new(255,"report",[1000200],1,0,[],false)],[],[],5,0,[6]),
        65604=>new(65604,"ARC",15,[65603,65670],true,0,[new(0,"accept",[1000200],1,0,[],false),new(1,"talk",[1000204],1,0,[],true),new(2,"interact-eobj",[2000941,2000942,2000943,2000944,2000945,2000946,2001179,2001180],6,97,[],true),new(3,"talk",[1000204],1,0,[],true),new(4,"wait-at-location",[2000962],1,12,[],false),new(5,"talk",[1000204],1,0,[],true),new(255,"report",[1000200],1,0,[],false)],[6],[28],5,112,[]),
        65670=>new(65670,"ARC",10,[65582,65667],false,65603,[new(0,"accept",[1000200],1,0,[],false),new(1,"talk",[1000199],1,0,[],true),new(2,"interact-eobj",[2000955,2000956,2000957,2000958,2000959,2001175,2001177,2001178],6,97,[],true),new(3,"talk",[1000199],1,0,[],true),new(4,"kill-UI8AL",[39],8,0,[],false),new(4,"kill-UI8BH",[12],8,0,[],false),new(5,"talk",[1000199],1,0,[],true),new(255,"report",[1000200],1,0,[],false)],[],[],5,0,[]),
        65584=>new(65584,"CNJ",5,[65558,65747],true,0,[new(0,"accept",[1000692],1,0,[],false),new(1,"talk",[1000764],1,0,[],true),new(2,"kill-UI8AL",[134],1,0,[],false),new(3,"talk",[1000764],1,0,[],true),new(255,"report",[1000692],1,0,[],false)],[],[],5,0,[]),
        65627=>new(65627,"CNJ",10,[65584,65558],false,65683,[new(0,"accept",[1000692],1,0,[],false),new(1,"talk",[1000767],1,0,[],true),new(2,"event-death",[3768148],1,0,[],true),new(3,"talk",[1000767],1,0,[],true),new(4,"interact-eobj",[2000887],1,0,[],true),new(5,"talk",[1000767],1,0,[],true),new(255,"report",[1000692],1,0,[],false)],[54],[8],5,0,[6]),
        65628=>new(65628,"CNJ",15,[65627,65683],true,0,[new(0,"accept",[1000692],1,0,[],false),new(1,"kill-UI8AL",[136],1,0,[],false),new(2,"talk",[1000561],1,0,[],true),new(3,"talk",[1000619],1,0,[],true),new(4,"talk",[1003001],1,0,[],true),new(5,"talk",[1003057],1,0,[],true),new(6,"talk",[1001213],1,0,[],true),new(7,"talk",[1003006],1,0,[],true),new(255,"report",[1000692],1,0,[],false)],[16],[17,34],5,0,[]),
        65683=>new(65683,"CNJ",10,[65584,65669],false,65627,[new(0,"accept",[1000692],1,0,[],false),new(1,"talk",[1000767],1,0,[],true),new(2,"event-death",[3768148],1,0,[],true),new(3,"talk",[1000767],1,0,[],true),new(4,"interact-eobj",[2001230],1,0,[],true),new(5,"talk",[1000767],1,0,[],true),new(255,"report",[1000692],1,0,[],false)],[54],[8],5,0,[]),
        65883=>new(65883,"THM",5,[65881,65882],true,0,[new(0,"accept",[1001708],1,0,[],false),new(1,"talk",[1001709],1,0,[],true),new(2,"interact-eobj",[2001468],1,0,[],true),new(3,"event-death",[4002289],1,0,[],true),new(4,"deliver-item",[1002027],1,0,[2000415],false),new(255,"report",[1001709],1,0,[],false)],[],[],5,0,[]),
        65884=>new(65884,"THM",10,[65881,65883],false,65885,[new(0,"accept",[1001708],1,0,[],false),new(1,"talk",[1001710],1,0,[],true),new(2,"kill-UI8AL",[289],8,0,[],false),new(3,"talk",[1001710],1,0,[],true),new(4,"open-event",[4074126,4184413],0,0,[],false),new(5,"interact-eobj",[2001498,2001759],1,0,[],true),new(6,"deliver-item",[1001710],1,0,[2000416,2000417],false),new(255,"report",[1001708],1,0,[],false)],[],[],5,0,[6]),
        65886=>new(65886,"THM",15,[65884,65885],true,0,[new(0,"accept",[1001708],1,0,[],false),new(1,"talk",[1001711],1,0,[],true),new(2,"cry",[1002300,1002301,1002302],3,0,[],true),new(3,"talk",[1001711],1,0,[],true),new(4,"wait-at-location",[2001470],1,11,[],false),new(255,"report",[1001711],1,0,[],false)],[40],[13],5,156,[]),
        65885=>new(65885,"THM",10,[65882,65883],false,65884,[new(0,"accept",[1001708],1,0,[],false),new(1,"talk",[1001710],1,0,[],true),new(2,"kill-UI8AL",[289],8,0,[],false),new(3,"talk",[1001710],1,0,[],true),new(4,"open-event",[4074136,4184412],0,0,[],false),new(5,"interact-eobj",[2001499,2001760],1,0,[],true),new(255,"report",[1001710],1,0,[],false)],[],[],5,0,[]),
        65991=>new(65991,"ACN",5,[65989,65990],true,0,[new(0,"accept",[1000909],1,0,[],false),new(1,"kill-UI8AL",[393],3,0,[],false),new(1,"kill-UI8BH",[405],3,0,[],false),new(2,"talk",[1000909],1,0,[],true),new(3,"event-death",[4260926],1,0,[],true),new(4,"interact-eobj",[2001889,2002476],1,0,[],true),new(255,"report",[1000909],1,0,[],false)],[],[],5,0,[]),
        65992=>new(65992,"ACN",10,[65989,65991],false,65993,[new(0,"accept",[1000909],1,0,[],false),new(1,"kill-UI8AL",[400],3,0,[],false),new(1,"kill-UI8BH",[399],3,0,[],false),new(2,"talk",[1000909],1,0,[],true),new(3,"talk",[1005199],1,0,[],true),new(4,"talk",[1005200],1,0,[],true),new(5,"talk",[1005201],1,0,[],true),new(255,"report",[1000909],1,0,[],false)],[50],[4],5,0,[6]),
        66639=>new(66639,"ACN",15,[65992,65993],true,0,[new(0,"accept",[1000909],1,0,[],false),new(1,"talk",[1005199],1,0,[],true),new(255,"report",[1000909],1,0,[],false)],[],[],0,25803,[466]),
        65994=>new(65994,"ACN",15,[66639],false,0,[new(0,"accept",[1000909],1,0,[],false),new(1,"talk",[1005208],1,0,[],true),new(2,"event-death",[4261265,4261272],2,0,[],true),new(3,"talk",[1005211],1,0,[],true),new(4,"wait-at-location",[2001896,2002009],1,12,[],false),new(255,"report",[1000909],1,0,[],false)],[51],[19],5,0,[]),
        65993=>new(65993,"ACN",10,[65990,65991],false,65992,[new(0,"accept",[1000909],1,0,[],false),new(1,"kill-UI8AL",[400],3,0,[],false),new(1,"kill-UI8BH",[399],3,0,[],false),new(2,"talk",[1000909],1,0,[],true),new(3,"talk",[1005199],1,0,[],true),new(4,"talk",[1005200],1,0,[],true),new(5,"talk",[1005201],1,0,[],true),new(255,"report",[1000909],1,0,[],false)],[50],[4],5,0,[]),
        _=>null
    };
    public static Result Evaluate(int quest,string job,int level,IReadOnlySet<int> done,long attempt,
        IReadOnlyList<Evidence> history,int choice=-1,bool enabled=false)
    {
        Result Deny(string why,int next=-1)=>new(false,why,next,0,[]);
        if(Find(quest,enabled) is not {} q || q.Job!=job || level<q.Level || attempt<=0 || done.Contains(quest) ||
           q.Sibling!=0 && done.Contains(q.Sibling) ||
           !(q.Any?q.Prior.Any(done.Contains):q.Prior.All(done.Contains)))return Deny("ineligible");
        var seen=new HashSet<long>();
        int i=0;
        bool Valid(Evidence e)=>e.Attempt==attempt && e.Quest==quest && e.Success && !e.Cancelled &&
            e.ContextConfirmed && e.Receipt>0 && seen.Add(e.Receipt);
        // Same-sequence hunt counters are independent. Only canonicalize a contiguous run.
        var ordered=history.ToArray();
        for(int start=0;start<ordered.Length;){
            int end=start+1;
            while(end<ordered.Length && ordered[end].Seq==ordered[start].Seq)end++;
            if(end-start>1)
                Array.Sort(ordered,start,end-start,Comparer<Evidence>.Create((a,b)=>string.CompareOrdinal(a.Kind,b.Kind)));
            start=end;
        }
        foreach(var g in q.Goals.OrderBy(x=>x.Seq).ThenBy(x=>x.Kind,StringComparer.Ordinal)){
            if(g.Seq==255){
                foreach(int battle in q.Battles){
                    if(i==history.Count)return Deny("battle-required",255);
                    var win=ordered[i++];
                    if(!Valid(win) || win.Seq!=-1 || win.Kind!="battle" || win.Target!=battle ||
                       !q.EntryScenes.Contains(win.Action) || win.Items is not {Length:0} ||
                       !(win.Entered && win.Won && win.Returned))return Deny("unconfirmed-battle",255);
                }
            }
            var unique=new HashSet<int>();
            if(g.Count<=0 || g.Targets.Length==0)return Deny("open",g.Seq);
            for(int j=0;j<g.Count;j++){
                if(i==history.Count)return Deny("pending",g.Seq);
                var e=ordered[i++];
                if(!Valid(e) || e.Seq!=g.Seq || e.Kind!=g.Kind || !g.Targets.Contains(e.Target) ||
                   e.Action!=g.Action || e.Items==null || !e.Items.Order().SequenceEqual(g.Items.Order()) ||
                   (g.Distinct && !unique.Add(e.Target)))return Deny("wrong-evidence",g.Seq);
            }
        }
        if(i!=history.Count)return Deny("surplus");
        if(q.ChoiceCount==0?choice!=-1:choice<0 || choice>=q.ChoiceCount)return Deny("choice");
        return new(true,"ready",255,q.Skill,q.SystemRewards);
    }
}
