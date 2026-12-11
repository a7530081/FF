using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// Rules-side adapter between the Python front (work/original-client-run/travel_flow.py) and the travel operations of RunService.Travel.cs.
/// JSON-line messages only, no sockets. Contract (work/lane-travel/PATCH.md):
///
///   front -> rules  {"type":"travel-sync"}                      -> {"type":"travel-state", territory,x,y,z,rot, home, attuned[], mounts[], mountOrders[], favourites[], flightZones[], gil}
///   front -> rules  {"type":"travel-op","ctx","op":..., args}   -> {"type":"travel-result","ctx","op","accepted","reason","code","fee",...}
///   front -> rules  {"type":"teleport","aetheryte","ticket"}    -> a travel-result for op teleport-query (the old message, now answered)
///   rules -> front  {"type":"travel-update","reason","mounted":0,"released":[..]}   unsolicited (combat started while mounted)
///
/// ops: teleport-query, teleport-commit, teleport-cancel, return (commit:false then true), set-home, aethernet {from,to}, zone-line {exitId},
///      mount {mount}, dismount {onGround}, seat {companions[]}, alight {companion}, fly, land, swim|dive|surface|shore (op "water" with mode, diveAllowed),
///      unlock-mount {mount}, unlock-flight {territory}, move {x,y,z,rot}.
/// The delegates give the facts the save store does not know: the territory the host believes the character is in, combat, indoors.
/// </summary>
public sealed class TravelHost(RunService runs, Func<string, Operation> op, Action<string> say, Func<(int Territory, bool InCombat, bool Indoors)> ctxOf)
{
    private static string Code(Exception e) => e is RuleException r ? r.Code : "internal-error";
    private TravelCtx Ctx() { var (t, c, i) = ctxOf(); return new TravelCtx(t, c, i); }

    public object Sync()
    {
        try
        {
            var s = runs.TravelSync(op("travel-sync"));
            return new { type = "travel-state", territory = s.Territory, x = s.X, y = s.Y, z = s.Z, rot = s.Facing, home = s.Home, attuned = s.Attuned, mounts = s.Mounts,
                mountOrders = s.MountOrders, favourites = s.Favourites, flightZones = s.FlightZones, gil = s.Gil };
        }
        catch (Exception e) { say("travel: sync failed: " + Code(e)); return new { type = "travel-state", error = Code(e), territory = 0, x = 0.0, y = 0.0, z = 0.0, rot = 0.0, home = 0,
            attuned = Array.Empty<int>(), mounts = Array.Empty<int>(), mountOrders = Array.Empty<int>(), favourites = Array.Empty<int>(), flightZones = Array.Empty<int>(), gil = 0L }; }
    }

    public static object Result(long ctx, TravelOutcome o) => new
    {
        type = "travel-result", ctx, op = o.Op, accepted = o.Accepted, reason = o.Reason, code = o.Code, fee = o.Fee, territory = o.Territory, x = o.X, y = o.Y, z = o.Z, rot = o.Facing,
        mounted = o.Mounted, seats = o.Seats, order = o.Order, flying = o.Flying, diving = o.Diving, passengers = o.Passengers, companionMounts = o.CompanionMounts ?? [], released = o.Released, gil = o.GilAfter, notes = o.Notes
    };

    public static object NotAttached(JsonObject m) => new { type = "travel-result", ctx = (long?)m["ctx"] ?? 0, op = (string?)m["op"] ?? "", accepted = false, reason = "travel-not-attached", code = 4 };

    /// <summary>Handles travel-op and the legacy teleport message. Null for another type. Never throws: every request gets a result.</summary>
    public object? Handle(JsonObject m)
    {
        var type = (string?)m["type"] ?? "";
        if (type == "travel-sync") return Sync();
        if (type != "travel-op" && type != "teleport") return null;
        var ctxId = (long?)m["ctx"] ?? 0;
        var what = type == "teleport" ? "teleport-query" : (string?)m["op"] ?? "";
        try
        {
            var c = Ctx();
            long L(string k) => (long?)m[k] ?? 0;
            int I(string k) => (int?)m[k] ?? 0;
            var o = what switch
            {
                "teleport-query" => runs.TeleportQuery(op(what), (int?)(m["aetheryte"] ?? m["aetheryteId"]) ?? 0, c),
                "teleport-commit" => runs.TeleportCommit(op(what), c),
                "teleport-cancel" => runs.TeleportCancel(op(what)),
                "return" => runs.TravelReturn(op(what), c, (bool?)m["commit"] ?? true),
                "set-home" => runs.SetHome(op(what), I("aetheryte")),
                "aethernet" => runs.Aethernet(op(what), I("from"), I("to"), c),
                "zone-line" => runs.TravelZoneLine(op(what), L("exitId"), c),
                "mount" => runs.Mount(op(what), I("mount"), c),
                "dismount" => runs.Dismount(op(what), (bool?)m["onGround"] ?? true),
                "seat" => runs.SeatCompanions(op(what), (m["companions"] as JsonArray)?.Select(x => (string?)x ?? "").ToArray() ?? [], c),
                "alight" => runs.Alight(op(what), (string?)m["companion"] ?? ""),
                "fly" => runs.Takeoff(op(what), c),
                "land" => runs.Land(op(what)),
                "water" => runs.Water(op(what), (string?)m["mode"] ?? "", (bool?)m["diveAllowed"] ?? false),
                "unlock-mount" => runs.UnlockMount(op(what), I("mount")),
                "unlock-flight" => runs.UnlockFlight(op(what), I("territory")),
                "move" => runs.TravelMove(op(what), (double?)m["x"] ?? 0, (double?)m["y"] ?? 0, (double?)m["z"] ?? 0, (double?)m["rot"] ?? 0),
                _ => TravelOutcome.No(what, "unknown-op")
            };
            return Result(ctxId, o);
        }
        catch (Exception e)
        {
            say($"travel: {what} failed: {Code(e)}");
            return Result(ctxId, TravelOutcome.No(what, Code(e), 4));
        }
    }

    /// <summary>Combat started: a mounted character is dismounted (the client dismounts itself on entering combat; the rules state must follow). Null when nothing changed.</summary>
    public object? OnCombatStarted()
    {
        try
        {
            var o = runs.ForceDismount(op("travel-combat"), "combat started");
            return o.Code == 0 ? null : new { type = "travel-update", reason = "combat", mounted = 0, released = o.Released };
        }
        catch (Exception e) { say("travel: force dismount failed: " + Code(e)); return null; }
    }
}
