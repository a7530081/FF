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
public sealed class TravelHost(RunService runs, Func<string, Operation> op, Action<string> say, Func<(int Territory, bool InCombat, bool Indoors)> ctxOf, Func<bool>? inDuty = null,
    Func<int, bool>? isOpening = null)
{
    /// <summary>E26-opening (OF_OPENING=1 host only; isOpening is null otherwise, so nothing changes): the ops that would take the character out of
    /// an opening territory (181 / 182 / 183). All city zone lines list the opening territory as a candidate and lead to places with no way back
    /// into it, so they are refused there together with teleport, Return and the aethernet (rule opening-no-exit-v1, implementation_choice). The
    /// character leaves by accepting the next main quest (OpeningRules.ExitCity).</summary>
    public static readonly IReadOnlySet<string> OpeningRefusedOps = new HashSet<string>(StringComparer.Ordinal) { "zone-line", "teleport-query", "teleport-commit", "return", "aethernet" };
    public const string OpeningRefusal = "opening-territory";

    internal Func<Operation,string,bool,TravelOutcome>? RubyWater { get; init; }
    internal Func<(string Id,string Movement)?>? WaterActor { get; init; }
    internal TravelCatalog? ChapterCatalog { get; init; }
    internal Func<System.Numerics.Vector3?>? ChapterFeet { get; init; }

    // Program checks this before routing aetheryte-op to QuestHost. A null result
    // delegates to the existing receipted operation and does not confer attunement.
    internal static object? ChapterAttuneRefusal(TravelHost? host, JsonObject message)
    {
        if (!TravelCatalog.ChapterTravelEnabled) return null;
        int id = message["id"] is JsonValue v && v.TryGetValue<int>(out int value) ? value : 0;
        if (TravelCatalog.IsOriginalAetheryte(id)) return null;
        long ctx = message["ctx"] is JsonValue tag && tag.TryGetValue<long>(out long c) ? c :
            message["ctx"] is JsonValue small && small.TryGetValue<int>(out int i) ? i : 0;
        object Refuse(string reason) => new
            { type = "aetheryte-result", ctx, accepted = false, reason, newlyAttuned = false, id };
        if (message["op"] is not JsonValue opName || !opName.TryGetValue<string>(out var name) ||
            name != "attune" || host?.ChapterCatalog is not { } catalog ||
            !catalog.ChapterCrystals.TryGetValue(id, out var crystal) ||
            !catalog.Aetherytes.TryGetValue(id, out var stop) || stop.RequiredQuest != null ||
            stop.Invisible || stop.Territory != crystal.Territory || stop.Arrival == null)
            return Refuse("chapter-crystal-unavailable");
        if (message["instance"] is not JsonValue marker ||
            !(marker.TryGetValue<long>(out long instance) && instance == crystal.InstanceId ||
              marker.TryGetValue<int>(out int instance32) && instance32 == crystal.InstanceId))
            return Refuse("chapter-crystal-instance");
        return host.AtChapterCrystal(crystal, stop.TeleportListed) ? null : Refuse("chapter-crystal-location");
    }

    private bool AtChapterCrystal(TravelCatalog.ChapterCrystal crystal, bool primary)
    {
        var c = Ctx();
        if (c.Territory != crystal.Territory || c.InCombat || inDuty?.Invoke() == true ||
            ChapterFeet?.Invoke() is not { } feet) return false;
        // Use the same planar reach and separate height bound as NpcInteraction.
        double reach = primary ? Reimagined.Server.TerritoryNpcs.AetheryteRange : Reimagined.Server.TerritoryNpcs.ShardRange;
        double dx = feet.X - crystal.X, dz = feet.Z - crystal.Z;
        return dx * dx + dz * dz <= reach * reach && Math.Abs(feet.Y - crystal.Y) <= StoryBook.VerticalTolerance;
    }

    private static string Code(Exception e) => e is RuleException r ? r.Code : "internal-error";
    private TravelCtx Ctx() { var (t, c, i) = ctxOf(); return new TravelCtx(t, c, i); }

    public object Sync()
    {
        try
        {
            var request=op("travel-sync");
            var s = runs.TravelSync(request);
            var frame=new { type = "travel-state", territory = s.Territory, x = s.X, y = s.Y, z = s.Z, rot = s.Facing, home = s.Home, attuned = s.Attuned, mounts = s.Mounts,
                mountOrders = s.MountOrders, favourites = s.Favourites, flightZones = s.FlightZones, gil = s.Gil };
            if (Environment.GetEnvironmentVariable("OF_DIVE")!="1" || !MsqBatchCatalog.Enabled) return frame;
            var state=System.Text.Json.JsonSerializer.SerializeToNode(frame)!.AsObject();
            state["diveUnlocked"]=Reimagined.Server.FieldWorlds.HasRubyDive(
                runs.GetCharacter(request.OwnerId,request.CharacterId).Career);
            return state;
        }
        catch (Exception e) { say("travel: sync failed: " + Code(e)); return new { type = "travel-state", error = Code(e), territory = 0, x = 0.0, y = 0.0, z = 0.0, rot = 0.0, home = 0,
            attuned = Array.Empty<int>(), mounts = Array.Empty<int>(), mountOrders = Array.Empty<int>(), favourites = Array.Empty<int>(), flightZones = Array.Empty<int>(), gil = 0L }; }
    }

    /// <summary>E19 world task 2: <paramref name="unlockedMount"/> = the Mount row of an accepted unlock-mount (the outcome's `mounted` is the ridden mount,
    /// `order` its Mount.Order); the front sends ACS 903 {order, 1, unlockedMount}. 0 for every other op.</summary>
    public static object Result(long ctx, TravelOutcome o, int unlockedMount = 0) => new
    {
        type = "travel-result", ctx, op = o.Op, accepted = o.Accepted, reason = o.Reason, code = o.Code, fee = o.Fee, territory = o.Territory, x = o.X, y = o.Y, z = o.Z, rot = o.Facing,
        mounted = o.Mounted, seats = o.Seats, order = o.Order, flying = o.Flying, diving = o.Diving, passengers = o.Passengers, companionMounts = o.CompanionMounts ?? [], released = o.Released, gil = o.GilAfter, notes = o.Notes,
        unlockedMount
    };

    // The front needs an explicit marker: older hosts returned town coordinates
    // for water. Keep the common result and other territories byte-compatible.
    internal static JsonObject WaterFrame(object frame,string actor,string mode,string movement)
    {
        var tagged=System.Text.Json.JsonSerializer.SerializeToNode(frame)!.AsObject();
        tagged["characterId"]=actor;
        tagged["waterMode"]=mode;
        tagged["waterState"]=movement;
        return tagged;
    }

    // Only travel-sync opts into correlation. Keep legacy replies unchanged, including missing fields.
    private static object SyncReply(JsonObject request, object reply)
    {
        if (request["type"] is not JsonValue kind || !kind.TryGetValue<string>(out var type) || type != "travel-sync" ||
            request["requestId"] is not JsonValue id || !id.TryGetValue<int>(out var requestId) || requestId <= 0)
            return reply;

        var tagged = System.Text.Json.JsonSerializer.SerializeToNode(reply)!.AsObject();
        tagged["requestId"] = requestId;
        return tagged;
    }

    public static object NotAttached(JsonObject m) => SyncReply(m, new { type = "travel-result", ctx = (long?)m["ctx"] ?? 0, op = (string?)m["op"] ?? "", accepted = false, reason = "travel-not-attached", code = 4 });

    /// <summary>E17 (OF_FLIGHT=1 front only): {"type":"flight-sync"} -> {"type":"flight-state", territory, open, inDuty, zones[], sets[], flyQuests[], added[]}.
    /// Never throws; without flight data the answer is closed with an error.</summary>
    public object FlightSync()
    {
        var (t, _, _) = ctxOf();
        var duty = inDuty?.Invoke() ?? false;
        try
        {
            var s = runs.FlightSync(op("flight-sync"), t, duty);
            return new { type = "flight-state", territory = s.Territory, open = s.Open, inDuty = s.InDuty, zones = s.Zones, sets = s.Sets, flyQuests = s.FlyQuests, added = s.Added };
        }
        catch (Exception e)
        {
            say("travel: flight sync failed: " + Code(e));
            return new { type = "flight-state", error = Code(e), territory = t, open = false, inDuty = duty, zones = Array.Empty<int>(), sets = Array.Empty<int>(), flyQuests = Array.Empty<int>(), added = Array.Empty<int>() };
        }
    }

    /// <summary>E21: Return (Action 6) Recast100ms 9000 = 900 s (T1 sheet, T3 wiki). Started by an accepted committed Return; the KO
    /// return (CT 200 arg 8) is a different path and is not limited. OF_RETURN_RECAST=0 switches it off (test runs).</summary>
    public const double ReturnRecastSeconds = 900;
    private static readonly bool ReturnRecastOn = Environment.GetEnvironmentVariable("OF_RETURN_RECAST") != "0";
    private DateTime returnReadyAt = DateTime.MinValue;
    private TravelOutcome Recast(TravelOutcome o, bool commit)
    {
        if (commit && o.Accepted) returnReadyAt = DateTime.UtcNow.AddSeconds(ReturnRecastSeconds);
        return o;
    }

    /// <summary>Handles travel-op and the legacy teleport message. Null for another type. Never throws: every request gets a result.</summary>
    public object? Handle(JsonObject m)
    {
        var type = (string?)m["type"] ?? "";
        if (type == "travel-sync") return SyncReply(m, Sync());
        if (type == "flight-sync") return FlightSync();
        if (type != "travel-op" && type != "teleport") return null;
        var ctxId = (long?)m["ctx"] ?? 0;
        var what = type == "teleport" ? "teleport-query" : (string?)m["op"] ?? "";
        try
        {
            var c = Ctx();
            if (isOpening is not null && OpeningRefusedOps.Contains(what) && isOpening(c.Territory))
            {
                say($"travel: {what} refused in the opening territory {c.Territory}: you cannot leave yet; the next main quest takes you to the city");
                return Result(ctxId, TravelOutcome.No(what, OpeningRefusal, 4));
            }
            long L(string k) => (long?)m[k] ?? 0;
            int I(string k) => (int?)m[k] ?? 0;
            if (what == "aethernet" && ChapterCatalog is { } chapter &&
                chapter.ChapterCrystals.TryGetValue(I("from"),out var origin) &&
                !AtChapterCrystal(origin,chapter.Aetherytes[origin.Id].TeleportListed))
                return Result(ctxId,TravelOutcome.No(what,"chapter-crystal-location",4));
            var o = what switch
            {
                "teleport-query" => runs.TeleportQuery(op(what), (int?)(m["aetheryte"] ?? m["aetheryteId"]) ?? 0, c),
                "teleport-commit" => runs.TeleportCommit(op(what), c),
                "teleport-cancel" => runs.TeleportCancel(op(what)),
                "return" when ((bool?)m["commit"] ?? true) && (bool?)m["ko"] != true && ReturnRecastOn && DateTime.UtcNow < returnReadyAt => TravelOutcome.No("return", "recast"),
                "return" => Recast(runs.TravelReturn(op(what), c, (bool?)m["commit"] ?? true), ((bool?)m["commit"] ?? true) && (bool?)m["ko"] != true),
                "set-home" => runs.SetHome(op(what), I("aetheryte")),
                "aethernet" => runs.Aethernet(op(what), I("from"), I("to"), c, validateSource: Environment.GetEnvironmentVariable("OF_E27_TELEPORT") == "1"),
                "zone-line" => runs.TravelZoneLine(op(what), L("exitId"), c),
                "mount" => runs.Mount(op(what), I("mount"), c),
                "dismount" => runs.Dismount(op(what), (bool?)m["onGround"] ?? true),
                "seat" => runs.SeatCompanions(op(what), (m["companions"] as JsonArray)?.Select(x => (string?)x ?? "").ToArray() ?? [], c),
                "alight" => runs.Alight(op(what), (string?)m["companion"] ?? ""),
                "fly" when inDuty?.Invoke() == true => TravelOutcome.No("fly", "in-duty"),   // E17: never inside a duty (the host's territory is the frozen field one)
                "fly" => runs.Takeoff(op(what), c),
                "land" => runs.Land(op(what)),
                "water" when c.Territory is 613 or 813 or 957 && Environment.GetEnvironmentVariable("OF_DIVE")=="1" =>
                    inDuty?.Invoke()==true ? TravelOutcome.No(what,"in-duty") :
                    RubyWater?.Invoke(op(what),(string?)m["mode"]??"",Environment.GetEnvironmentVariable("OF_E27_MOUNTS_MINIONS")=="1")
                        ?? TravelOutcome.No(what,"ruby-water-unavailable"),
                "water" => runs.Water(op(what), (string?)m["mode"] ?? "", (bool?)m["diveAllowed"] ?? false, (bool?)m["fromFlight"] ?? false, releasePartyMounts: Environment.GetEnvironmentVariable("OF_E27_MOUNTS_MINIONS") == "1"),   // E17: fromFlight only from an OF_DIVE=1 front
                "unlock-mount" => runs.UnlockMount(op(what), I("mount")),
                "unlock-flight" => runs.UnlockFlight(op(what), I("territory")),
                "move" => runs.TravelMove(op(what), (double?)m["x"] ?? 0, (double?)m["y"] ?? 0, (double?)m["z"] ?? 0, (double?)m["rot"] ?? 0),
                _ => TravelOutcome.No(what, "unknown-op")
            };
            var result=Result(ctxId, o, what == "unlock-mount" && o.Accepted ? I("mount") : 0);
            if (what=="water" && o.Accepted && c.Territory is 813 or 957 && o.Territory==c.Territory &&
                Environment.GetEnvironmentVariable("OF_DIVE")=="1" && WaterActor?.Invoke() is {} actor)
                return WaterFrame(result,actor.Id,(string?)m["mode"]??"",actor.Movement);
            return result;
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
