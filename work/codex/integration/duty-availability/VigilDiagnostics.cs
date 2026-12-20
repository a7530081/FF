using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Server;

internal static partial class Survey
{
    static void DiagnoseVigil(Bridge h, int ticks)
    {
        if (ticks is not (30 or 240 or 900 or 3600) || !h.InDutyWorld) return;
        var fields = Field<FieldWorlds>(h,"fields");
        var world = (CombatWorld)typeof(FieldWorlds).GetMethod("WorldOf", Private)!.Invoke(fields,[h.CharacterId])!;
        var geo = Field<ICombatGeometry>(world,"geometry");
        var snap = world.Snapshot();
        foreach (var boss in snap.Enemies.Where(e=>e.Id=="m1042.4001014"))
        {
            Console.WriteLine($"VIGIL tick={ticks} boss={boss.Position} hp={boss.Health} targetable={boss.Targetable} multiplier={boss.DamageTakenMultiplier} leader={boss.EnmityTargetId}");
            foreach (var a in snap.Actors)
                Console.WriteLine($"VIGIL {a.JobId} pos={a.Position} hp={a.Health} auto={a.AutoCast} weapon={a.JobWeaponReady} target={a.TargetId} cast={a.Cast?.AbilityId} skills={a.Abilities.Count} reach={a.Position.Distance(boss.Position):F2} sight={geo.HasLineOfSight(a.Position,boss.Position)}");
        }
        foreach(var e in snap.Events.TakeLast(10))
            Console.WriteLine($"VIGIL event {e.Tick} {e.Kind} {e.AbilityId} {e.Detail}");
    }
}
