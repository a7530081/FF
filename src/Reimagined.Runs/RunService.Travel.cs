namespace Reimagined.Runs;

/// <summary>
/// Travel operations of the original-client route (work/lane-travel/PATCH.md). New file (partial class RunService). Persistence is Career.ClientTravel
/// plus Career.TownLocation (the location store every other path already uses). Gil goes through the items-lane inventory (ShopBuy pattern: a clone,
/// then ClientInventory and Gil together). Attunement is Career.ClientQuests.Attuned (events lane). Refusals are results, never exceptions.
/// The caller passes combat / indoor facts as TravelCtx (the rules host knows them, the save store does not).
/// </summary>
public sealed partial class RunService
{
    private TravelCatalog? travelCatalog;
    private readonly Dictionary<string, int> pendingTeleports = [];   // character -> aetheryte, between the query (ACS 203) and the commit (after the 5 s cast)

    public void AttachTravel(TravelCatalog catalog) => travelCatalog = catalog;
    public Func<TravelAether,bool>? ChapterLandingReady { get; set; }
    private bool HasLanding(TravelCatalog cat, TravelAether a) => a.Arrival is not null &&
        (!cat.ChapterCrystals.ContainsKey(a.Id) || ChapterLandingReady?.Invoke(a) == true);

    // Check the origin before Place updates TownLocation. A saved gathering location may be resumed
    // with the feature off. It cannot serve as proof of a new destination or a paid teleport.
    public Func<Career, int, bool>? CanVisitAsArtisan { get; set; }
    private bool JobRefusesTravel(Career who, int destination) =>
        ArtisanCatalog.IsClass(who.SelectedJobId) && CanVisitAsArtisan?.Invoke(who, destination) != true;
    private TravelCatalog TCat() => travelCatalog ?? throw Error("travel-unavailable");
    private static ClientTravelState TravelOf(Career c) => c.ClientTravel ??= new ClientTravelState();
    private static SortedSet<int> AttunedOf(Career c) => (c.ClientQuests ??= new ClientQuestLog()).Attuned;

    private static TravelOutcome Fill(string op, Career c, ClientTravelState st, TravelCatalog cat, long fee = 0, int code = 0, List<string>? released = null, List<string>? notes = null)
    {
        var at = c.TownLocation;
        var seats = st.Mounted != 0 && cat.Mounts.TryGetValue(st.Mounted, out var m) ? m.Seats : 0;
        var order = st.Mounted != 0 && cat.Mounts.TryGetValue(st.Mounted, out var mm) ? mm.Order : -1;
        return new TravelOutcome(op, true, null, code, fee, at?.TerritoryId ?? 0, at?.X ?? 0, at?.Y ?? 0, at?.Z ?? 0, at?.Facing ?? 0, st.Mounted, seats, st.Flying, st.Diving,
            new Dictionary<string, int>(st.Passengers), released ?? [], c.Gil, order, notes ?? [], new Dictionary<string, int>(st.CompanionMounts));
    }

    private static string? RunBlock(SaveState state, Career career)
    {
        try { RequireOutsideRunOrField(state, career); return null; } catch (RuleException e) { return e.Code; }
    }

    /// <summary>The login/zone state for the front: location, home, attuned bits, mount rows with Order (PlayerSetup 0x2cc bit = Order), flight zones. Clears the session state.</summary>
    public TravelSnapshot TravelSync(Operation operation) => store.Mutate(operation, new { kind = "travel-sync", operation.CharacterId }, state =>
    {
        var career = Own(state, operation);
        var cat = TCat(); var st = TravelOf(career);
        st.ClearSession(); pendingTeleports.Remove(career.CharacterId);
        DefaultHome(career, st, cat);
        var at = career.TownLocation;
        return new TravelSnapshot(at?.TerritoryId ?? 0, at?.X ?? 0, at?.Y ?? 0, at?.Z ?? 0, at?.Facing ?? 0, st.Home, AttunedOf(career).ToList(), st.Mounts.ToList(),
            st.Mounts.Where(cat.Mounts.ContainsKey).Select(i => cat.Mounts[i].Order).ToList(), st.Favourites.ToList(), st.FlightZones.ToList(), career.Gil);
    });

    /// <summary>Keep the walked position (the front reports it; the host throttles). Does not change the territory.</summary>
    public TravelOutcome TravelMove(Operation operation, double x, double y, double z, double facing)
    {
        if (!FinitePosition(x, y, z, facing)) return TravelOutcome.No("move", "invalid-location");
        return store.MutateCompatible(operation, new { kind = "travel-move", operation.CharacterId, x, y, z, facing }, state =>
        {
            var career = Own(state, operation);
            var at = career.TownLocation;
            if (at is null) return TravelOutcome.No("move", "no-location");
            career.TownLocation = at with { X = Math.Round(x, 3), Y = Math.Round(y, 3), Z = Math.Round(z, 3), Facing = Math.Round(facing, 4) };
            return Fill("move", career, TravelOf(career), TCat());
        }, legacyReplayPayload: new { kind = "travel-move", operation.CharacterId, x, y, z });
    }

    private static void Place(Career c, int territory, double[] pos, double facing) =>
        c.TownLocation = new TownLocation(territory, Math.Round(pos[0], 3), Math.Round(pos[1], 3), Math.Round(pos[2], 3), Math.Round(facing, 4));

    /// <summary>Leaving by mounting rules: when the destination forbids mounts the character is dismounted (and passengers released) on arrival.</summary>
    private static List<string> ArriveRules(TravelCatalog cat, ClientTravelState st, int dest, List<string> notes)
    {
        var released = new List<string>();
        st.Swimming = st.Diving = false;
        if (st.Mounted != 0 && (st.Mounted is 14 or MsqRide.Amaro or MsqRide.Ray || !cat.Territories.TryGetValue(dest, out var t) || !t.MountAllowed))
        {
            released.AddRange(st.Passengers.Keys); st.Passengers.Clear(); st.CompanionMounts.Clear(); st.Mounted = 0; st.Flying = false;
            notes.Add("dismounted: mount unavailable at destination");
        }
        else if (st.Mounted != 0 && !cat.Territories[dest].Pillion && st.Passengers.Count > 0)
        { released.AddRange(st.Passengers.Keys); st.Passengers.Clear(); notes.Add("passengers released: destination does not enable ride-pillion"); }
        if (st.Flying && !st.FlightZones.Contains(dest)) { st.Flying = false; notes.Add("landed: flight is not unlocked at the destination"); }
        return released;
    }

    // ------------------------------------------------------------------------------------------------ zone line
    /// <summary>Walked into an exit range (client 527). exitId = ExitRange layout instance id (INFERRED equal to the 527 value).</summary>
    public TravelOutcome TravelZoneLine(Operation operation, long exitId, TravelCtx ctx) => store.Mutate(operation, new { kind = "travel-zone-line", operation.CharacterId, exitId, ctx }, state =>
    {
        var career = Own(state, operation);
        if (RunBlock(state, career) is { } rb) return TravelOutcome.No("zone-line", rb);
        var cat = TCat(); var st = TravelOf(career);
        // E14 merge: the host's territory wins (in a field run Career.TownLocation still holds the last town until the field session is left)
        var here = ctx.Territory != 0 ? ctx.Territory : career.TownLocation?.TerritoryId ?? 0;
        var line = cat.ZoneLines.FirstOrDefault(l => l.ExitId == exitId && (l.Candidates.Contains(here) || l.Territory == here));
        if (line is null) return TravelOutcome.No("zone-line", "unknown-exit");
        if (line.DestPos is null) return TravelOutcome.No("zone-line", "destination-not-resolved");
        if (JobRefusesTravel(career, line.Dest)) return TravelOutcome.No("zone-line", "artisan-field-unavailable");
        pendingTeleports.Remove(career.CharacterId);
        var notes = new List<string>();
        Place(career, line.Dest, line.DestPos, line.DestFacing);
        var released = ArriveRules(cat, st, line.Dest, notes);
        return Fill("zone-line", career, st, cat, released: released, notes: notes) with { Code = line.ExitType };
    });

    // ------------------------------------------------------------------------------------------------ teleport (two phases)
    // ACS 203 codes (MEASURED client handler 0xa1cb50): 0 ok, 2 not enough gil (LogMessage 1669), 4 other (1661), 5 not attuned (1663), 6 teleport in progress (1665).
    private TravelOutcome? TeleportRefusal(Career career, SaveState state, TravelCatalog cat, TravelAether? a, TravelCtx ctx, out long fee)
    {
        fee = 0;
        if (a is null || !a.TeleportListed) return TravelOutcome.No("teleport", "unknown-aetheryte", 4);
        if (RunBlock(state, career) is { } rb) return TravelOutcome.No("teleport", rb, 4);
        if (ctx.InCombat) return TravelOutcome.No("teleport", "in-combat", 4);
        if (!AttunedOf(career).Contains(a.Id)) return TravelOutcome.No("teleport", "not-attuned", 5);
        if (!HasLanding(cat,a)) return TravelOutcome.No("teleport", "arrival-unresolved", 4);
        if (JobRefusesTravel(career, a.Territory)) return TravelOutcome.No("teleport", "artisan-field-unavailable", 4);
        var from = ctx.Territory != 0 ? ctx.Territory : career.TownLocation?.TerritoryId ?? 0;
        if (cat.ChapterCrystals.ContainsKey(a.Id) && (!cat.Telepo.ContainsKey(from) || !cat.Telepo.ContainsKey(a.Territory)))
            return TravelOutcome.No("teleport", "origin-fee-unresolved", 4);
        fee = cat.Fee(from, a.Territory);
        if (career.Gil < fee) return TravelOutcome.No("teleport", "not-enough-gil", 2, career.Gil) with { Fee = fee };
        return null;
    }

    /// <summary>Client CT 202: validate and remember. Nothing is charged or moved; the front answers ACS 203 with Code.</summary>
    public TravelOutcome TeleportQuery(Operation operation, int aetheryteId, TravelCtx ctx) => store.Mutate(operation, new { kind = "teleport-query", operation.CharacterId, aetheryteId, ctx }, state =>
    {
        var career = Own(state, operation); var cat = TCat();
        if (pendingTeleports.ContainsKey(career.CharacterId)) return TravelOutcome.No("teleport-query", "teleport-in-progress", 6);
        cat.Aetherytes.TryGetValue(aetheryteId, out var a);
        if (TeleportRefusal(career, state, cat, a, ctx, out var fee) is { } no) return no with { Op = "teleport-query" };
        pendingTeleports[career.CharacterId] = aetheryteId;
        return Fill("teleport-query", career, TravelOf(career), cat, fee, 0);
    });

    /// <summary>After the cast (CT 204 cancels instead): re-validate, charge through the inventory, move. A mounted character is dismounted first.</summary>
    public TravelOutcome TeleportCommit(Operation operation, TravelCtx ctx) => store.Mutate(operation, new { kind = "teleport-commit", operation.CharacterId, ctx }, state =>
    {
        var career = Own(state, operation); var cat = TCat(); var st = TravelOf(career);
        if (!pendingTeleports.TryGetValue(career.CharacterId, out var id)) return TravelOutcome.No("teleport-commit", "no-pending-teleport", 4);
        var a = cat.Aetherytes[id];
        if (TeleportRefusal(career, state, cat, a, ctx, out var fee) is { } no) { pendingTeleports.Remove(career.CharacterId); return no with { Op = "teleport-commit" }; }
        var notes = new List<string>();
        if (fee > 0)
        {
            var rules = ItemRules(); var inv = InventoryOf(career, rules, notes).Clone();
            var g = rules.ChangeGil(inv, -fee);
            if (!g.Accepted) { pendingTeleports.Remove(career.CharacterId); return TravelOutcome.No("teleport-commit", g.Reason ?? "not-enough-gil", 2, career.Gil); }
            career.ClientInventory = inv; career.Gil = inv.Gil;
        }
        pendingTeleports.Remove(career.CharacterId);
        var released = new List<string>();
        if (st.Mounted != 0) { released.AddRange(st.Passengers.Keys); st.Passengers.Clear(); st.CompanionMounts.Clear(); st.Mounted = 0; st.Flying = false; notes.Add("dismounted by teleport"); }
        Place(career, a.Territory, a.Arrival!, a.ArrivalFacing);
        released.AddRange(ArriveRules(cat, st, a.Territory, notes));
        return Fill("teleport-commit", career, st, cat, fee, 0, released, notes);
    });

    /// <summary>
    /// E16: undo an accepted move whose arrival the host then refused (e15-a2: teleport-commit charged 218 gil, then "field-unavailable"):
    /// the fee goes back through the same TC inventory the commit charged (career gil and ClientInventory gil stay one value), and the stored
    /// location returns to <paramref name="previous"/> (Place had already written the destination). Its own receipted operation, so a replayed
    /// refund never pays twice. fee 0 (return, aethernet, zone line) only restores the location.
    /// </summary>
    public TravelOutcome TravelRefund(Operation operation, long fee, TownLocation? previous, string purpose) => store.Mutate(operation,
        new { kind = "travel-refund-arrival", operation.CharacterId, fee, purpose }, state =>
    {
        var career = Own(state, operation); var cat = TCat();
        if (fee < 0) return TravelOutcome.No("travel-refund", "invalid-fee");
        var notes = new List<string>();
        if (fee > 0)
        {
            var rules = ItemRules(); var inv = InventoryOf(career, rules, notes).Clone();
            var g = rules.ChangeGil(inv, fee);
            if (!g.Accepted) return TravelOutcome.No("travel-refund", g.Reason ?? "refund-refused");
            career.ClientInventory = inv; career.Gil = inv.Gil;
        }
        career.TownLocation = previous;
        notes.Add($"refunded {fee} gil after a refused arrival ({purpose})");
        return Fill("travel-refund", career, TravelOf(career), cat, fee, 0, null, notes);
    });

    // The host supplies current feet, never coordinates or prices from the request.
    public TravelOutcome CityFlight(Operation operation, int row, int instance, TownLocation here, bool commit) =>
        store.Mutate(operation, new { kind="city-flight", operation.CharacterId, row, instance, here, commit }, state =>
    {
        var name=commit?"city-flight":"city-fare";
        var c=Own(state,operation); var cat=TCat();
        TravelOutcome Reject(string why)=>TravelOutcome.No(name,why,2,c.Gil);
        if (!cat.CityFlights.TryGetValue(row,out var f) || instance!=f.Instance || here.TerritoryId!=f.Territory)
            return Reject("wrong-desk");
        double dx=here.X-f.Feet[0],dy=here.Y-f.Feet[1],dz=here.Z-f.Feet[2];
        // Four metres is an interaction tolerance, not a measured client limit.
        if (!(dx*dx+dy*dy+dz*dz<=16)) return Reject("out-of-range");
        if (RunBlock(state,c) is { } block) return Reject(block);
        if (f.Saucer)
        {
            // Entry requires a settled unlock. Never lock a character out of the free exit.
            if ((f.Required.Length != 0 || f.Destination == 388) && !SaucerUnlocked(c))
                return Reject("saucer-locked");
        }
        else if (c.ClientQuests is not { } log || !f.Required.Any(log.Completed.Contains))
            return Reject("no-airship-pass");
        var st=TravelOf(c);
        if (st.Mounted!=0 || st.Diving || st.Swimming || st.Flying) return Reject("not-on-foot");
        if (JobRefusesTravel(c, f.Destination)) return Reject("artisan-field-unavailable");
        if (c.Gil<f.Fee) return Reject("not-enough-gil");
        if (!commit) return Fill(name,c,st,cat,f.Fee);
        var notes=new List<string>();
        if (f.Fee > 0)
        {
            var rules=ItemRules(); var inv=InventoryOf(c,rules,notes).Clone();
            var paid=rules.ChangeGil(inv,-f.Fee);
            if (!paid.Accepted) return Reject(paid.Reason??"not-enough-gil");
            c.ClientInventory=inv; c.Gil=inv.Gil;
        }
        pendingTeleports.Remove(c.CharacterId);
        Place(c,f.Destination,f.Arrival,f.Facing);
        var released=ArriveRules(cat,st,f.Destination,notes);
        return Fill(name,c,st,cat,f.Fee,0,released,notes);
    });

    public TravelOutcome TeleportCancel(Operation operation) => store.Mutate(operation, new { kind = "teleport-cancel", operation.CharacterId }, state =>
    {
        var career = Own(state, operation);
        pendingTeleports.Remove(career.CharacterId);
        return Fill("teleport-cancel", career, TravelOf(career), TCat());
    });

    /// <summary>Return (GeneralAction 8): to the home aetheryte, no gil (implementation_choice: the sheet holds no cost; the client UI shows none). Phase 1 + 2 in one call; the front waits the 5 s cast.</summary>
    public TravelOutcome TravelReturn(Operation operation, TravelCtx ctx, bool commit) => store.Mutate(operation, new { kind = "travel-return", operation.CharacterId, ctx, commit }, state =>
    {
        var career = Own(state, operation); var cat = TCat(); var st = TravelOf(career);
        if (RunBlock(state, career) is { } rb) return TravelOutcome.No("return", rb);
        if (ctx.InCombat) return TravelOutcome.No("return", "in-combat");
        DefaultHome(career, st, cat);
        if (st.Home == 0 || !cat.Aetherytes.TryGetValue(st.Home, out var a) || a.Arrival is null || !HasLanding(cat,a)) return TravelOutcome.No("return", "no-home-point");
        if (JobRefusesTravel(career, a.Territory)) return TravelOutcome.No("return", "artisan-field-unavailable");
        if (cat.Territories.TryGetValue(ctx.Territory, out var t) && !t.ReturnAllowed) return TravelOutcome.No("return", "return-not-enabled-here");
        if (!commit) return Fill("return", career, st, cat);
        var notes = new List<string>();
        var released = new List<string>();
        if (st.Mounted != 0) { released.AddRange(st.Passengers.Keys); st.Passengers.Clear(); st.CompanionMounts.Clear(); st.Mounted = 0; st.Flying = false; notes.Add("dismounted by return"); }
        Place(career, a.Territory, a.Arrival, a.ArrivalFacing);
        released.AddRange(ArriveRules(cat, st, a.Territory, notes));
        return Fill("return", career, st, cat, released: released, notes: notes);
    });

    /// <summary>E21 (rule original-front-default-home-v1): a character with no home point gets its starting city's main aetheryte
    /// (OriginTownId: gridania 2 新米拉德, limsa 8 利姆薩·羅敏薩下層甲板, uldah 9 烏爾達哈現世回廊; REFERENCE Kawari new-character
    /// home_aetheryte by city; the original client's KO dialog shows a home point on a fresh character). Persisted on first use.</summary>
    public const string DefaultHomeRule = "original-front-default-home-v1";
    private static void DefaultHome(Career career, ClientTravelState st, TravelCatalog cat)
    {
        if (st.Home != 0) return;
        var id = career.OriginTownId switch { "gridania" => 2, "limsa" => 8, "uldah" => 9, _ => 0 };
        if (id != 0 && cat.Aetherytes.TryGetValue(id, out var a) && a.Arrival is not null) st.Home = id;
    }

    public TravelOutcome SetHome(Operation operation, int aetheryteId) => store.Mutate(operation, new { kind = "travel-set-home", operation.CharacterId, aetheryteId }, state =>
    {
        var career = Own(state, operation); var cat = TCat();
        if (!cat.Aetherytes.TryGetValue(aetheryteId, out var a) || !a.TeleportListed) return TravelOutcome.No("set-home", "unknown-aetheryte");
        if (!HasLanding(cat,a) && cat.ChapterCrystals.ContainsKey(a.Id)) return TravelOutcome.No("set-home", "arrival-unresolved");
        if (!AttunedOf(career).Contains(aetheryteId)) return TravelOutcome.No("set-home", "not-attuned");
        TravelOf(career).Home = aetheryteId;
        return Fill("set-home", career, TravelOf(career), cat);
    });

    /// <summary>Aethernet: free (implementation_choice; no fee in any sheet), same AethernetGroup as the shard/aetheryte the player stands at, destination attuned.</summary>
    public TravelOutcome Aethernet(Operation operation, int fromId, int toId, TravelCtx ctx) => Aethernet(operation, fromId, toId, ctx, validateSource: false);

    public TravelOutcome Aethernet(Operation operation, int fromId, int toId, TravelCtx ctx, bool validateSource) => store.Mutate(operation, new { kind = validateSource ? "travel-aethernet-validated" : "travel-aethernet", operation.CharacterId, fromId, toId, ctx }, state =>
    {
        var career = Own(state, operation); var cat = TCat(); var st = TravelOf(career);
        if (RunBlock(state, career) is { } rb) return TravelOutcome.No("aethernet", rb);
        if (ctx.InCombat) return TravelOutcome.No("aethernet", "in-combat");
        if (!cat.Aetherytes.TryGetValue(fromId, out var from) || !cat.Aetherytes.TryGetValue(toId, out var to)) return TravelOutcome.No("aethernet", "unknown-aetheryte");
        if ((validateSource || cat.ChapterCrystals.ContainsKey(fromId)) && (ctx.Territory != 0 ? ctx.Territory : career.TownLocation?.TerritoryId) != from.Territory)
            return TravelOutcome.No("aethernet", "wrong-source-territory");
        if (from.Group == 0 || from.Group != to.Group || fromId == toId) return TravelOutcome.No("aethernet", "not-same-network");
        if (!AttunedOf(career).Contains(fromId) || !AttunedOf(career).Contains(toId)) return TravelOutcome.No("aethernet", "not-attuned");
        if (to.Arrival is null || !HasLanding(cat,to)) return TravelOutcome.No("aethernet", "arrival-unresolved");
        if (JobRefusesTravel(career, to.Territory)) return TravelOutcome.No("aethernet", "artisan-field-unavailable");
        var notes = new List<string>();
        Place(career, to.Territory, to.Arrival, to.ArrivalFacing);
        var released = ArriveRules(cat, st, to.Territory, notes);
        return Fill("aethernet", career, st, cat, released: released, notes: notes);
    });

    // ------------------------------------------------------------------------------------------------ mounts
    /// <summary>Unlock a mount row (quest / item hook). Returns Order for ACS 903 and the PlayerSetup bit.</summary>
    public TravelOutcome UnlockMount(Operation operation, int mountId) => store.Mutate(operation, new { kind = "travel-unlock-mount", operation.CharacterId, mountId }, state =>
    {
        var career = Own(state, operation); var cat = TCat(); var st = TravelOf(career);
        if (!cat.Mounts.TryGetValue(mountId, out var m) || !m.Eligible) return TravelOutcome.No("unlock-mount", "mount-unknown");
        var added = st.Mounts.Add(mountId);
        return Fill("unlock-mount", career, st, cat, code: added ? 1 : 0) with { Order = m.Order };
    });

    public TravelOutcome UnlockFlight(Operation operation, int territory) => store.Mutate(operation, new { kind = "travel-unlock-flight", operation.CharacterId, territory }, state =>
    {
        var career = Own(state, operation); var cat = TCat(); var st = TravelOf(career);
        if (!cat.Territories.TryGetValue(territory, out var t) || !t.MountAllowed) return TravelOutcome.No("unlock-flight", "territory-not-flyable");
        return Fill("unlock-flight", career, st, cat, code: st.FlightZones.Add(territory) ? 1 : 0);
    });

    /// <summary>
    /// E17 (OF_FLIGHT=1 only; the default front never asks): flight state for the client. Stores milestone zones in FlightZones (FlightUnlock.Apply,
    /// implementation_choice) and reports the open zones, whether <paramref name="territory"/> is open (never in a duty), the fully open comp-flag sets
    /// and the mount flying-condition quests. Needs the flight data (TravelCatalog.WithFlight).
    /// </summary>
    public FlightSnapshot FlightSync(Operation operation, int territory, bool inDuty) => store.Mutate(operation, new { kind = "travel-flight-sync", operation.CharacterId, territory, inDuty }, state =>
    {
        var career = Own(state, operation); var cat = TCat(); var st = TravelOf(career);
        var added = FlightUnlock.Apply(cat, st, career.ClientQuests);
        var zones = st.FlightZones.Where(t => cat.Territories.TryGetValue(t, out var tt) && tt.MountAllowed && tt.AetherCurrentSet > 0).ToList();
        var open = FlightUnlock.Open(cat, st, career.ClientQuests, territory, inDuty);
        return new FlightSnapshot(territory, open, inDuty, zones, FlightUnlock.OpenSets(cat, zones), zones.Count > 0 ? FlightUnlock.FlyQuests(cat) : [], added);
    });

    // 66541 MOUNT0 is an event mount (order -1), never a permanent unlock.
    public TravelOutcome BoardWorkshopRide(Operation operation, int npc, TravelCtx ctx, System.Numerics.Vector3 feet) =>
        store.Mutate(operation, new { kind = "workshop-ride", operation.CharacterId, npc, ctx, feet.X, feet.Y, feet.Z }, state =>
    {
        var career = Own(state, operation);
        var cat = TCat();
        var st = TravelOf(career);
        if (RunBlock(state, career) is { } blocked) return TravelOutcome.No("mount", blocked);
        if (QRules().Catalog.Find(66541) is not { IsTrial:true } q ||
            !LogOf(career).Active.TryGetValue(66541,out var p) || p.Seq is <4 or >7 ||
            npc!=1006559 || q.Step(4)?.TargetNpcs.Contains(npc)!=true ||
            ctx.Territory!=156 || ctx.InCombat || ctx.Indoors || st.Mounted!=0 || st.Swimming || st.Diving ||
            !(System.Numerics.Vector3.DistanceSquared(feet,new(-57.716f,3.801f,-636.662f))<=64f) ||
            !cat.Mounts.TryGetValue(14,out var mount) || mount.Eligible || mount.Order!=-1 ||
            !cat.Territories.TryGetValue(156,out var field) || !field.MountAllowed)
            return TravelOutcome.No("mount","workshop-ride-unavailable");
        if (p.Seq==4) QuestRules.Advance(q,p);
        st.Mounted=14;
        st.Flying=false;
        return Fill("mount",career,st,cat);
    });

    public TravelOutcome Mount(Operation operation, int mountId, TravelCtx ctx) => store.Mutate(operation, new { kind = "travel-mount", operation.CharacterId, mountId, ctx }, state =>
    {
        var career = Own(state, operation); var cat = TCat(); var st = TravelOf(career);
        if (TravelRules.MountBlock(cat, st, mountId, ctx) is { } why) return TravelOutcome.No("mount", why);
        st.Mounted = mountId; st.Flying = false;
        return Fill("mount", career, st, cat);
    });

    /// <summary>Dismount (client CT 101). Flying: refused with Code 2 (ACS 915 mode 2, client LogMessage 850) unless onGround. Passengers are released.</summary>
    public TravelOutcome Dismount(Operation operation, bool onGround = true) => store.Mutate(operation, new { kind = "travel-dismount", operation.CharacterId, onGround }, state =>
    {
        var career = Own(state, operation); var cat = TCat(); var st = TravelOf(career);
        if (st.Mounted == 0) return TravelOutcome.No("dismount", "not-mounted");
        if (st.Flying && !onGround) return TravelOutcome.No("dismount", "cannot-dismount-flying", 2);
        var released = st.Passengers.Keys.ToList();
        st.Passengers.Clear(); st.CompanionMounts.Clear(); st.Mounted = 0; st.Flying = false;
        return Fill("dismount", career, st, cat, released: released);
    });

    /// <summary>Forced dismount (combat started, zone refused mounts). Idempotent.</summary>
    public TravelOutcome ForceDismount(Operation operation, string reason) => store.Mutate(operation, new { kind = "travel-force-dismount", operation.CharacterId, reason }, state =>
    {
        var career = Own(state, operation); var cat = TCat(); var st = TravelOf(career);
        var released = st.Passengers.Keys.ToList();
        var was = st.Mounted;
        st.Passengers.Clear(); st.CompanionMounts.Clear(); st.Mounted = 0; st.Flying = false;
        return Fill("force-dismount", career, st, cat, code: was != 0 ? 1 : 0, released: released, notes: [reason]);
    });

    /// <summary>
    /// Seat recruited AI party members on the owner's mount (they are the "passengers" of this single-player project). The first free seat 1..seats-1
    /// in the order given; members without a seat ride their own mount (implementation_choice: the owner's mount row) when the territory allows mounts.
    /// Territory must enable ride-pillion (TerritoryIntendedUse.EnableRidePillion, client-sheet).
    /// </summary>
    public TravelOutcome SeatCompanions(Operation operation, IReadOnlyList<string> companionIds, TravelCtx ctx) => store.Mutate(operation, new { kind = "travel-seat", operation.CharacterId, companionIds, ctx }, state =>
    {
        var career = Own(state, operation); var cat = TCat(); var st = TravelOf(career);
        if (st.Mounted == 0 || !cat.Mounts.TryGetValue(st.Mounted, out var m)) return TravelOutcome.No("seat", "not-mounted");
        var pillion = cat.Territories.TryGetValue(ctx.Territory, out var t) && t.Pillion;
        var notes = new List<string>();
        foreach (var id in companionIds)
        {
            if (st.Passengers.ContainsKey(id)) continue;
            var seat = pillion ? Enumerable.Range(1, m.Seats - 1).FirstOrDefault(s => !st.Passengers.ContainsValue(s)) : 0;
            if (seat > 0) { st.Passengers[id] = seat; st.CompanionMounts.Remove(id); }   // a member on its own mount moves to a seat that became free
            else if (st.CompanionMounts.ContainsKey(id)) continue;
            else if (t?.MountAllowed == true) { st.CompanionMounts[id] = st.Mounted; notes.Add($"{id}: no seat, rides own mount {st.Mounted} (implementation_choice)"); }
            else notes.Add($"{id}: stays on foot");
        }
        return Fill("seat", career, st, cat, notes: notes);
    });

    public TravelOutcome Alight(Operation operation, string companionId) => store.Mutate(operation, new { kind = "travel-alight", operation.CharacterId, companionId }, state =>
    {
        var career = Own(state, operation); var st = TravelOf(career);
        var was = st.Passengers.Remove(companionId) | st.CompanionMounts.Remove(companionId);
        return Fill("alight", career, st, TCat(), code: was ? 1 : 0, released: was ? [companionId] : []);
    });

    // ------------------------------------------------------------------------------------------------ flight and diving
    public TravelOutcome Takeoff(Operation operation, TravelCtx ctx) => store.Mutate(operation, new { kind = "travel-takeoff", operation.CharacterId, ctx }, state =>
    {
        var career = Own(state, operation); var cat = TCat(); var st = TravelOf(career);
        if (TravelRules.FlightBlock(cat, st, career.ClientQuests, ctx) is { } why) return TravelOutcome.No("fly", why);
        st.Flying = true;
        return Fill("fly", career, st, cat);
    });

    public TravelOutcome Land(Operation operation) => store.Mutate(operation, new { kind = "travel-land", operation.CharacterId }, state =>
    {
        var career = Own(state, operation); var st = TravelOf(career);
        if (!st.Flying) return TravelOutcome.No("land", "not-flying");
        st.Flying = false;
        return Fill("land", career, st, TCat());
    });

    // Only the field can issue this operation. Avoid two separate swim/dive
    // commits during a cutscene, which could leave the player half-transitioned.
    internal bool BeginStoryDive(Operation operation) => store.Mutate(operation,
        new { kind="quest-dive", operation.CharacterId }, state =>
    {
        var c=Own(state,operation);
        if (c.ClientQuests is not {} quests || !quests.Completed.Contains(68020) ||
            quests.Active.GetValueOrDefault(69951) is not { BatchVersion:1, Seq:2 } ||
            c.ClientTravel is {Mounted:not 0} or {Flying:true} or {Diving:true} or {Swimming:true})
            return false;
        var travel=TravelOf(c);
        if (travel.Passengers.Count!=0 || travel.CompanionMounts.Count!=0) return false;
        travel.Diving=travel.Swimming=true;
        return true;
    });

    /// <summary>Swimming / diving state (client CT 608 BeginSwimming / 609 EndSwimming are REFERENCE; the dive transition is an UNKNOWN to measure).
    /// diveAllowed is supplied by the host from the territory's water data (gap: no sheet column).
    /// <para>E17 (OF_DIVE=1 only; the front sends fromFlight only then): the client also dives from flight (dive gate 0x1721100 accepts flying or swimming,
    /// MEASURED-STATIC); the mount is kept and Flying ends (implementation_choice). Default callers pass fromFlight false: unchanged.</para></summary>
    public TravelOutcome Water(Operation operation, string mode, bool diveAllowed, bool fromFlight = false) => Water(operation, mode, diveAllowed, fromFlight, releasePartyMounts: false);

    public TravelOutcome Water(Operation operation, string mode, bool diveAllowed, bool fromFlight, bool releasePartyMounts) => store.Mutate(operation, releasePartyMounts ? (object)new { kind = "travel-water-party-release", operation.CharacterId, mode, diveAllowed, fromFlight } : fromFlight ? new { kind = "travel-water", operation.CharacterId, mode, diveAllowed, fromFlight } : (object)new { kind = "travel-water", operation.CharacterId, mode, diveAllowed }, state =>
    {
        var career = Own(state, operation); var st = TravelOf(career);
        switch (mode)
        {
            case "swim" when releasePartyMounts:
                if (st.Mounted != 0 && st.Flying) return TravelOutcome.No("water", "flying");
                var released = st.Passengers.Keys.Union(st.CompanionMounts.Keys).ToList();
                st.Mounted = 0;
                st.Passengers.Clear();
                st.CompanionMounts.Clear();
                st.Swimming = true;
                return Fill("water", career, st, TCat(), released: released);
            case "swim": if (st.Mounted != 0 && st.Flying) return TravelOutcome.No("water", "flying"); st.Mounted = 0; st.Passengers.Clear(); st.Swimming = true; break;
            case "dive" when fromFlight && st.Flying: if (!diveAllowed) return TravelOutcome.No("water", "diving-not-allowed"); st.Flying = false; st.Diving = true; break;
            case "dive": if (!st.Swimming) return TravelOutcome.No("water", "not-swimming"); if (!diveAllowed) return TravelOutcome.No("water", "diving-not-allowed"); st.Diving = true; break;
            case "surface": st.Diving = false; break;
            case "shore": st.Diving = false; st.Swimming = false; break;
            default: return TravelOutcome.No("water", "bad-mode");
        }
        return Fill("water", career, st, TCat());
    });

    /// <summary>Movement speed in m/s for the current state (implementation_choice constants, see TravelCatalog).</summary>
    public static double SpeedOf(ClientTravelState st) =>
        st.Diving ? TravelCatalog.DiveSpeed : st.Swimming ? TravelCatalog.SwimSpeed : st.Flying ? TravelCatalog.FlightSpeed : st.Mounted != 0 ? TravelCatalog.MountedSpeed : TravelCatalog.FootSpeed;
}
