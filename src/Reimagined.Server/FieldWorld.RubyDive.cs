using System.Numerics;
using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    private sealed record RubyVisit(Vector3 Position, long Tick, bool Diving, bool Loan=false);
    private static bool RubyPilot => Environment.GetEnvironmentVariable("OF_DIVE")=="1";

    // StmBda308_02484, REWARD0=340 and SYSTEM_000_040..042: Soroban
    // grants the skill during scene 5 before the trip to Lyse.
    // An old report-stage entry without a successful landing is insufficient.
    internal static bool HasRubyDive(Career character) =>
        character.ClientQuests?.Completed.Contains(MsqRide.Lesson)==true ||
        MsqRide.WaterEnabled && MsqRide.HasLesson(character);

    private static bool RubyBody(Session s) =>
        RubyDiveVolume.Map(s.Territory.Map) && !s.InCombat && s.Battle==null && s.Mount==0 &&
        s.MountCall==null && s.Altitude==0 && s.FullDutyParty==null &&
        s.World.TryGetActor(s.Id,out var live,out var health,out _) && health>0 &&
        Vector3.DistanceSquared(s.Feet,ToWorld(live))<=.000001f;

    // Only a host-held swimming session can request this unmounted dive.
    // The client may request a mode, but cannot select the water geometry,
    // player identity, origin, speed or resulting position.
    internal TravelOutcome RubyWater(Operation op,string mode,bool releasePartyMounts)
    {
        static TravelOutcome No(string reason) => TravelOutcome.No("water",reason);
        if (!RubyPilot || !sessions.TryGetValue(op.CharacterId,out var s) || s.Owner!=op.OwnerId ||
            !RubyBody(s))
            return No("ruby-water-unavailable");
        var character=runs.GetCharacter(s.Owner,s.Id).Career;
        var travel=character.ClientTravel;
        if (travel is {Flying:true} or {Mounted:not 0}) return No("ruby-on-foot-only");
        if (s.Territory.Map.TerritoryId!=RubyDiveVolume.Territory)
            return ColumnWater(op,mode,s,character,releasePartyMounts);
        if (!RubyDiveVolume.Clearance(s.Territory.Map,s.Feet,s.Feet)) return No("ruby-water-unavailable");
        bool grounded=s.Territory.Map.Collision.Mover.CanStandAt(s.Feet);
        switch(mode)
        {
            case "swim" when grounded && s.Ruby==null && travel is not {Diving:true}: break;
            case "dive":
                if (!HasRubyDive(character)) return No("ruby-dive-locked");
                if (s.Ruby is not {Diving:false} wait || !SameRubyPoint(s,wait) ||
                    travel is not {Swimming:true,Diving:false}) return No("not-swimming");
                break;
            case "shore" when grounded && s.Ruby is {Diving:false}: break;
            default: return No("ruby-water-transition");
        }
        var result=runs.Water(op,mode,diveAllowed:true,fromFlight:false,releasePartyMounts:releasePartyMounts);
        if (result.Accepted) s.Ruby=mode=="shore" ? null : new RubyVisit(s.Feet,s.World.Tick,result.Diving);
        return result;
    }

    // A scripted entry has no standable floor. Only a reviewed PopRange in
    // the same loaded field may create a water session, after its quest
    // event and the diving skill have both been checked by the host.
    internal static bool StoryDive(MsqBatchLanding target) =>
        LessonLanding(target) || target is { Territory:957, Pop:8952282 } &&
        Vector3.DistanceSquared(target.Position,new Vector3(188.159f,-24.995f,140.678f))<.000001f;

    internal bool CanEnterStoryDive(Career character, MsqBatchLanding target) =>
        RubyPilot && StoryDive(target) &&
        character.ClientTravel is not ({Flying:true} or {Mounted:not 0} or {Diving:true} or {Swimming:true}) &&
        sessions.TryGetValue(character.CharacterId,out var s) && character.OwnerId==s.Owner &&
        s.Territory.Map.TerritoryId==target.Territory && s.Ruby==null && RubyBody(s) &&
        (LessonLanding(target)
            ? MsqRide.WaterEnabled && character.ClientQuests?.Active.GetValueOrDefault(MsqRide.Lesson) is
                {BatchVersion:1, Seq:1, BatchRideLeg:0} or {BatchVersion:1, Seq:255, BatchRideLeg:-1} &&
                RubyDiveVolume.LoanClearance(s.Territory.Map,target.Position,target.Position)
            : HasRubyDive(character) && RubyDiveVolume.HasOpenColumn(s.Territory.Map,target.Position));

    internal bool EnterStoryDive(Operation op, MsqBatchLanding target)
    {
        var character=runs.GetCharacter(op.OwnerId,op.CharacterId).Career;
        if (!CanEnterStoryDive(character,target) || !sessions.TryGetValue(op.CharacterId,out var s) ||
            !(LessonLanding(target) ? runs.BeginRubyRide(op) : runs.BeginStoryDive(op))) return false;
        PlaceInWater(s,target.Position,"dive",target.Yaw,LessonLanding(target));
        return true;
    }

    private static void PlaceInWater(Session s, Vector3 point, string mode, double facing, bool loan=false)
    {
        var to=ToCombat(point);
        s.World.ApplyRubyDiveStep(s.Id,to,0);
        s.Feet=ToWorld(to);
        s.Facing=facing;
        s.Dx=s.Dz=s.Dy=0;
        s.Ruby=mode=="shore" ? null : new RubyVisit(s.Feet,s.World.Tick,mode=="dive",loan);
    }

    private bool ValidSurface(Session s,Career? snapshot=null) =>
        s.Ruby is {Diving:false} visit && RubyPilot && s.Territory.Map.TerritoryId!=RubyDiveVolume.Territory &&
        RubyBody(s) && SameRubyPoint(s,visit) &&
        (snapshot ?? runs.GetCharacter(s.Owner,s.Id).Career) is
            {ClientTravel:{Swimming:true,Diving:false,Flying:false,Mounted:0}} career &&
        career.CharacterId==s.Id && career.OwnerId==s.Owner;

    // A mode request carries no coordinates. The field picks the verified
    // projection or rejects the transition without touching travel state.
    private TravelOutcome ColumnWater(Operation op,string mode,Session s,Career character,bool release)
    {
        static TravelOutcome No(string reason)=>TravelOutcome.No("water",reason);
        var map=s.Territory.Map;
        var destination=s.Feet;
        switch(mode)
        {
            case "swim" when s.Ruby==null && character.ClientTravel is not {Diving:true}:
                if (!RubyDiveVolume.TrySwim(map,s.Feet,out destination)) return No("water-no-shore");
                break;
            case "dive" when ValidSurface(s,character):
                if (!HasRubyDive(character)) return No("ruby-dive-locked");
                destination.Y=map.TerritoryId==813 ? -26f : -25f;
                if (!RubyDiveVolume.HasOpenColumn(map,destination)) return No("water-no-column");
                break;
            case "surface" when ValidDive(s,character):
                if (!RubyDiveVolume.HasOpenColumn(map,s.Feet)) return No("water-no-column");
                destination.Y=RubyDiveVolume.GetSurface(map.TerritoryId);
                if (!float.IsFinite(destination.Y) ||
                    !RubyDiveVolume.SurfaceClearance(map,destination,destination)) return No("water-no-surface");
                break;
            case "shore" when ValidSurface(s,character):
                if (!RubyDiveVolume.TryShore(map,s.Feet,out destination)) return No("water-no-shore");
                break;
            default: return No("ruby-water-transition");
        }
        var result=runs.Water(op,mode,diveAllowed:true,fromFlight:false,releasePartyMounts:release);
        if (!result.Accepted) return result;
        PlaceInWater(s,destination,mode,s.Facing);
        // Water() fills its reply from TownLocation before this field step.
        // Report the applied projection, including the combat coordinate conversion.
        return result with { Territory=map.TerritoryId, X=s.Feet.X, Y=s.Feet.Y, Z=s.Feet.Z, Facing=s.Facing };
    }

    private static bool SameRubyPoint(Session s,RubyVisit visit) =>
        visit.Tick<=s.World.Tick && Vector3.DistanceSquared(s.Feet,visit.Position)<=.000001f;

    private bool ValidDive(Session s,Career? snapshot=null) => s.Ruby is {Diving:true} visit && RubyPilot &&
        RubyBody(s) && SameRubyPoint(s,visit) &&
        (snapshot ?? runs.GetCharacter(s.Owner,s.Id).Career) is {ClientTravel:{Swimming:true,Diving:true,Flying:false} travel} career &&
        (visit.Loan ? (travel.Mounted is 0 or MsqRide.Ray) && MsqRide.WaterEnabled && MsqRide.HasLesson(career)
                    : travel.Mounted==0) &&
        career.CharacterId==s.Id && career.OwnerId==s.Owner && HasRubyDive(career);

    public bool IsRubyDiving(string characterId) =>
        sessions.TryGetValue(characterId,out var s) && ValidDive(s);

    // Used by the MSQ bridge in addition to its unchanged six-metre check.
    // A speculatively placed, stale or dead avatar cannot answer here.
    internal bool RubySiteReady(string characterId) =>
        !RubyPilot || !sessions.TryGetValue(characterId,out var s) || !RubyDiveVolume.Map(s.Territory.Map) ||
        !RubyDiveVolume.InScope(s.Territory.Map.TerritoryId,s.Feet) || ValidDive(s);

    // null means the ordinary ground mover owns this position. A rejected
    // underwater report NEVER falls through to the ordinary client setter.
    private bool? RubyPosition(Session s, Vector3 feet,double facing,double? holdSeconds)
    {
        if (!RubyPilot || !RubyDiveVolume.Map(s.Territory.Map)) return null;
        if (!float.IsFinite(feet.X) || !float.IsFinite(feet.Y) || !float.IsFinite(feet.Z) ||
            !double.IsFinite(facing) || holdSeconds is {} h && (!double.IsFinite(h) || h<0 || h>5)) return false;
        if (s.Ruby==null)
        {
            if (!RubyDiveVolume.InScope(s.Territory.Map.TerritoryId,feet)) return null;
            // This old path accepts unsnapped client positions for a tick.
            // Do not let it place a player at the suspended NPC or reset a
            // diving attempt by overwriting the verified water position.
            if (!s.Territory.Map.Collision.Mover.CanStandAt(feet) ||
                !RubyDiveVolume.InScope(s.Territory.Map.TerritoryId,s.Feet) || Vector3.DistanceSquared(s.Feet,feet)>.000001f) return false;
            s.Facing=facing;
            return holdSeconds==null;
        }
        var career=runs.GetCharacter(s.Owner,s.Id).Career;
        bool surface=ValidSurface(s,career);
        if (!surface && !ValidDive(s,career)) return false;
        var point=ToCombat(feet);
        feet=ToWorld(point);
        float distance=Vector3.Distance(s.Feet,feet);
        if (distance<=.0001f) { s.Facing=facing; return holdSeconds==null; }
        long elapsed=Math.Min(s.World.Tick-s.Ruby.Tick, CombatWorld.TicksPerSecond/2);
        // No banked travel beyond half a second, no per-report speed credit.
        double speed=surface ? TravelCatalog.SwimSpeed : DiveSpeed(career);
        if (elapsed<=0 || distance>speed*elapsed/CombatWorld.TicksPerSecond ||
            !(surface ? RubyDiveVolume.SurfaceClearance(s.Territory.Map,s.Feet,feet)
                      : s.Ruby.Loan ? RubyDiveVolume.LoanClearance(s.Territory.Map,s.Feet,feet)
                      : RubyDiveVolume.Clearance(s.Territory.Map,s.Feet,feet))) return false;
        s.World.ApplyRubyDiveStep(s.Id,point,holdSeconds??0);
        s.Feet=feet;
        s.Facing=facing;
        s.Dx=s.Dz=s.Dy=0;
        s.Ruby=new RubyVisit(s.Feet,s.World.Tick,!surface,s.Ruby.Loan);
        return true;
    }
}
