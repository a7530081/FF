using System.Numerics;
using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    private sealed record RubyVisit(Vector3 Position, long Tick, bool Diving);
    private static bool RubyPilot => Environment.GetEnvironmentVariable("OF_DIVE")=="1";

    // StmBda308_02484, REWARD0=340 and SYSTEM_000_040..042: Soroban
    // grants the skill during scene 5 before the trip to Lyse. The current
    // batch does not bind that clip. Seq 255 alone is NOT a receipt.
    internal static bool HasRubyDive(Career character) =>
        character.ClientQuests?.Completed.Contains(68020)==true;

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
            !RubyBody(s) || !RubyDiveVolume.Clearance(s.Territory.Map.Collision,s.Feet,s.Feet))
            return No("ruby-water-unavailable");
        var character=runs.GetCharacter(s.Owner,s.Id).Career;
        var travel=character.ClientTravel;
        if (travel is {Flying:true} or {Mounted:not 0}) return No("ruby-on-foot-only");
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

    private static bool SameRubyPoint(Session s,RubyVisit visit) =>
        visit.Tick<=s.World.Tick && Vector3.DistanceSquared(s.Feet,visit.Position)<=.000001f;

    private bool ValidDive(Session s,Career? snapshot=null) => s.Ruby is {Diving:true} visit && RubyPilot &&
        RubyBody(s) && SameRubyPoint(s,visit) &&
        (snapshot ?? runs.GetCharacter(s.Owner,s.Id).Career) is {ClientTravel:{Swimming:true,Diving:true,Flying:false,Mounted:0}} career &&
        career.CharacterId==s.Id && career.OwnerId==s.Owner && HasRubyDive(career);

    public bool IsRubyDiving(string characterId) =>
        sessions.TryGetValue(characterId,out var s) && ValidDive(s);

    // Used by the MSQ bridge in addition to its unchanged six-metre check.
    // A speculatively placed, stale or dead avatar cannot answer here.
    internal bool RubySiteReady(string characterId) =>
        !RubyPilot || !sessions.TryGetValue(characterId,out var s) || !RubyDiveVolume.Map(s.Territory.Map) ||
        !RubyDiveVolume.InScope(s.Feet) || ValidDive(s);

    // null means the ordinary ground mover owns this position. A rejected
    // underwater report NEVER falls through to the ordinary client setter.
    private bool? RubyPosition(Session s, Vector3 feet,double facing,double? holdSeconds)
    {
        if (s.Territory.Map.TerritoryId!=RubyDiveVolume.Territory || !RubyPilot) return null;
        if (!float.IsFinite(feet.X) || !float.IsFinite(feet.Y) || !float.IsFinite(feet.Z) ||
            !double.IsFinite(facing) || holdSeconds is {} h && (!double.IsFinite(h) || h<0 || h>5)) return false;
        if (s.Ruby==null)
        {
            if (!RubyDiveVolume.InScope(feet)) return null;
            // This old path accepts unsnapped client positions for a tick.
            // Do not let it place a player at the suspended NPC or reset a
            // diving attempt by overwriting the verified water position.
            if (!s.Territory.Map.Collision.Mover.CanStandAt(feet) ||
                !RubyDiveVolume.InScope(s.Feet) || Vector3.DistanceSquared(s.Feet,feet)>.000001f) return false;
            s.Facing=facing;
            return holdSeconds==null;
        }
        if (!ValidDive(s)) return false;
        var point=ToCombat(feet);
        feet=ToWorld(point);
        float distance=Vector3.Distance(s.Feet,feet);
        if (distance<=.0001f) { s.Facing=facing; return holdSeconds==null; }
        long elapsed=Math.Min(s.World.Tick-s.Ruby.Tick, CombatWorld.TicksPerSecond/2);
        // No banked travel beyond half a second, no per-report speed credit.
        if (elapsed<=0 || distance>TravelCatalog.DiveSpeed*elapsed/CombatWorld.TicksPerSecond ||
            !RubyDiveVolume.Clearance(s.Territory.Map.Collision,s.Feet,feet)) return false;
        s.World.ApplyRubyDiveStep(s.Id,point,holdSeconds??0);
        s.Feet=feet;
        s.Facing=facing;
        s.Dx=s.Dz=s.Dy=0;
        s.Ruby=new RubyVisit(s.Feet,s.World.Tick,true);
        return true;
    }
}
