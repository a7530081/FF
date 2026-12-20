using System.Numerics;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    private static bool LessonLanding(MsqBatchLanding target) =>
        target is {Territory:613,Pop:6841288} &&
        Vector3.DistanceSquared(target.Position,DiveRegion.Lesson)<.000001f;

    private static double DiveSpeed(Career c) =>
        c.ClientTravel?.Mounted==MsqRide.Ray ? TravelCatalog.MountedSpeed : TravelCatalog.DiveSpeed;

    // Position is already accepted by the ground or underwater mover. Resolve
    // a nearby paired exit first, before asking the store for a fresh snapshot.
    internal (Vector3 Point,double Facing,int Mounted,bool Diving)? RubyPassage(Operation op)
    {
        if (!MsqRide.WaterEnabled || !sessions.TryGetValue(op.CharacterId,out var s) || s.Owner!=op.OwnerId ||
            s.Territory.Map.TerritoryId!=RubyDiveVolume.Territory || s.Ruby is {Loan:false}) return null;
        bool entering=s.Ruby!=null;
        if (!RubyDiveVolume.LoanGate(s.Territory.Map,s.Feet,entering,out var dest,out var landing)) return null;
        var c=runs.GetCharacter(op.OwnerId,op.CharacterId).Career;
        if (!MsqRide.HasLesson(c) || (entering ? !ValidDive(s,c) : !RubyBody(s)) ||
            c.ClientTravel is not {Mounted:var mount}) return null;
        if (!runs.TransferRubyGate(op,entering,landing==6904136)) return null;
        PlaceInWater(s,dest,entering ? "shore":"dive",s.Facing,loan:true);
        s.Unsaved=true;
        return (s.Feet,s.Facing,mount,!entering);
    }
}
