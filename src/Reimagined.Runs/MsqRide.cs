using System.Numerics;

namespace Reimagined.Runs;

// The map marker and the replacement lender are two different interactions.
// Neither the mount nor its delivery state is taken from a client field.
internal sealed record MsqRide(int Mount, int Previous, bool Return, MsqBatchSite? Lender)
{
    internal const int Amaro = 198;
    internal const int Delivery = 68840;

    internal static void Attach(int quest, MsqBatchStage[] stages)
    {
        if (quest != Delivery)
        {
            if (stages.Any(s => s.Sites.Any(t => t.Signal is {HalfHeight:>0} && t.Move==null)))
                throw new InvalidDataException("unregistered riding range");
            return;
        }

        static bool Range(MsqBatchStage stage, int instance, Vector3 position, float radius, float height, int scene) =>
            stage is {Op:"arrival", Counter:null, Departure:null, Sites:[{Kind:"arrival", Actor:5000000,
                Territory:813, Move:null, Clips:[], Fade:false, Scenes:[var n], Signal:{ } cylinder} target]} &&
            n==scene && target.Instance==instance && target.Position==position &&
            cylinder.Radius==radius && cylinder.HalfHeight==height;

        // LucKmb103. A missing trigger or a substituted contact cannot produce a loan.
        if (stages.Length!=6 || stages[1] is not {Op:"talk", Counter:null, Sites:[{Kind:"npc",
                Actor:1028945, Instance:7921382, Territory:813, Scenes:[2], Clips:[], Move:null, Fade:false} lender]} ||
            lender.Position!=new Vector3(588.581f,9.167f,342.758f) ||
            !Range(stages[2],7943934,new(-163.4014f,7.447375f,-84.8719f),7.284936f,2.206862f,4) ||
            !Range(stages[3],7943955,new(-621.7007f,58.40327f,-151.4481f),6.215533f,2.449314f,11) ||
            stages[4] is not {Op:"talk", Sites:[{Actor:1027395, Instance:7791282, Territory:813, Scenes:[22]}]} ||
            stages[5] is not {Op:"complete", Sites:[{Actor:1028947, Instance:7921385, Territory:813, Scenes:[28]}]})
            throw new InvalidDataException("inconsistent amaro delivery");

        var sentry=new MsqBatchSite("npc",1028946,7921384,813,new(-165.09f,5.762f,-80.53f),[12],[],false);
        stages[1]=stages[1] with {Ride=new(Amaro,0,false,null)};
        stages[2]=stages[2] with {Ride=new(Amaro,1,false,lender with {Scenes=[5]})};
        stages[3]=stages[3] with {Ride=new(Amaro,2,true,sentry)};
    }
}

public sealed partial class RunService
{
    // Execute inside the quest's journal transaction. No permanent mount unlock,
    // inventory item, passenger or flight permission is awarded by a loan.
    private string? ApplyRide(Career career,QuestProgress p,MsqRide ride,bool retry)
    {
        if (travelCatalog==null || !travelCatalog.Mounts.TryGetValue(ride.Mount,out var mount) ||
            mount is not {Eligible:false, Order:-1, Seats:1}) return "batch-ride-unavailable";
        var state=career.ClientTravel;
        if (state is {Flying:true} or {Swimming:true} or {Diving:true} or {Passengers.Count:>0} or
            {CompanionMounts.Count:>0} || state?.Mounts.Contains(ride.Mount)==true)
            return "batch-ride-unavailable";

        // A character from the earlier blocked build can be at the first lender
        // without a receipt. Only a real second visit can give that rider a loan.
        if (p.BatchRideLeg!=ride.Previous && !(retry && ride.Previous==1 && p.BatchRideLeg==0))
            return "batch-ride-history";
        if (retry || ride.Previous==0)
        {
            if (state is {Mounted:not 0}) return "batch-already-mounted";
            TravelOf(career).Mounted=ride.Mount;
        }
        else
        {
            if (state==null || state.Mounted!=ride.Mount) return "batch-ride-required";
            if (ride.Return) state.Mounted=0;
        }
        p.BatchRideLeg=retry ? ride.Previous : ride.Previous+1;
        return null;
    }

    public TravelOutcome? QuestRideSnapshot(Operation op) => store.Read(state =>
    {
        var career=Own(state,op);
        return career.ClientTravel is {Mounted:MsqRide.Amaro} travel &&
            career.ClientQuests?.Active.GetValueOrDefault(MsqRide.Delivery) is {BatchVersion:1, Seq:2 or 3}
            ? Fill("mount",career,travel,TCat()) : null;
    });
}
