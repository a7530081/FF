using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Reimagined.Runs;

// No game data, service host, network or existing save is needed. Every case starts with its own fixture.
internal static class Checks
{
    private const string Owner = "synthetic-owner", Character = "synthetic-thm";
    private const long Initial = 17, Gil = 500;
    private static readonly TownLocation Home = new(130, 1, 2, 3, 0.25);
    private static readonly TownLocation Away = new(131, -4, 5, 6, 0.75);
    private static readonly InventoryRequest BagMove = new("move", 0, 0, DstContainer: 1, DstSlot: 1);
    // Keep historical payload hashes independent of any future change to the current save options.
    private static readonly JsonSerializerOptions Legacy = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase, WriteIndented = true
    };
    private static readonly SkillCatalog Catalog = new()
    {
        Jobs = [new() { Id = "THM", AllowedSkillIds = ["sample"] }, new() { Id = "CNJ", AllowedSkillIds = ["sample"] }],
        Abilities = [new() { Id = "sample" }]
    };

    private static Operation Op(string id) => new(id, Owner, Character);
    private static string Key(string id) => Owner + "\0" + id;
    private static void Check(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException(message);
    }

    private static void ExpectRule(string code, Action attempt)
    {
        try { attempt(); }
        catch (RuleException e) when (e.Code == code) { return; }
        throw new InvalidOperationException("Expected " + code);
    }

    private static string Hash(string text) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text)));

    // Seed the documented version-one envelope. Old receipts deliberately use the original hash input.
    private static void Seed(string path, bool populated = true, Action<SaveState>? customize = null)
    {
        var career = new Career
        {
            OwnerId = Owner, CharacterId = Character, StartingJobId = "CNJ", SelectedJobId = "THM",
            TownLocation = Home, Gil = Gil, Progress = { ["THM"] = new() { Level = 14 } },
            UnlockedJobs = ["CNJ", "THM"], ClientInventory = new(),
            ClientStore = populated ? new() { UnlockLinks = [47, 86], Orchestrion = [17, 63] } : null,
            ClientQuests = populated ? new() { Completed = [101, 102], Attuned = [14] } : null
        };
        career.ClientInventory.Set(0, 0, new ItemStack { ItemId = 9001, Quantity = 1 });
        var state = new SaveState { Revision = Initial, Careers = { [Character] = career } };
        customize?.Invoke(state);
        var payload = JsonSerializer.Serialize(state, Json.Options);
        using var output = new FileStream(path, FileMode.CreateNew);
        JsonSerializer.Serialize(output, new SaveEnvelope(1, Hash(payload), payload), Json.Options);
    }

    private static void ReceiptFor(SaveState state, string id, object payload, string result, long seq = Initial)
    {
        state.Receipts.Add(Key(id), new Receipt(Hash(JsonSerializer.Serialize(payload, Legacy)), result,
            Character, null, seq));
    }

    private static RunService Open(string path, SaveMode mode)
    {
        var runs = new RunService(Catalog, path, saveMode: mode);
        runs.AttachTravel(new TravelCatalog());
        runs.AttachItems(new ItemCatalog(
            [new ItemRow(9001, "Synthetic", 1, 1, [0], [], 1, 1, 1, 1, 0, 0, 1, 0, false, false, false)],
            new Dictionary<int, string[]> { [1] = ["CNJ"] }, new Dictionary<string, int>()), new StarterData());
        return runs;
    }

    private static void Position(RunService runs, TownLocation? expected, long gil, long revision)
    {
        var view = runs.GetCharacter(Owner, Character);
        Check(view.Revision == revision && view.Career.Gil == gil && view.Career.TownLocation == expected,
            $"State mismatch at revision {view.Revision}, gil {view.Career.Gil}, location {view.Career.TownLocation}");
    }

    private static void Snapshot(string path, SaveMode mode, bool populated, bool collection)
    {
        Seed(path, populated);
        using var runs = Open(path, mode);
        var op = Op("read");
        if (collection)
        {
            var view = runs.ReadCollection(op);
            Check(view.Level == 14 && view.UnlockLinks.SetEquals(populated ? [47, 86] : []) &&
                view.SongRows.SequenceEqual(populated ? [17, 63] : []) && view.RewardEmotes.Count == 0, "Missing collection data");
            if (view.UnlockLinks is ISet<int> links) links.Add(900);
            if (populated && view.SongRows is IList<int> songs) songs[0] = 42;
            var again = runs.ReadCollection(op);
            Check(again.UnlockLinks.SetEquals(populated ? [47, 86] : []) &&
                again.SongRows.SequenceEqual(populated ? [17, 63] : []), "Collection alias mutated the save");
        }
        else
        {
            var chapter = runs.ReadChapterProgress(Owner, Character);
            Check(chapter.OriginalClass == "CNJ" && chapter.Snapshot is { Job: "THM", Level: 14, JobId: 7 } &&
                chapter.Snapshot.Completed.SequenceEqual(populated ? [101, 102] : []) &&
                chapter.Snapshot.Attuned.SequenceEqual(populated ? [14] : []), "Missing chapter data");
            chapter.Snapshot.Completed.Add(999);
            Check(!runs.ReadChapterProgress(Owner, Character).Snapshot.Completed.Contains(999), "Quest alias mutated the save");
        }
        var c = runs.GetCharacter(Owner, Character).Career;
        Check((c.ClientStore != null) == populated && (c.ClientQuests != null) == populated && !runs.HasReceipt(op), "Read created state");
        Position(runs, Home, Gil, Initial);
    }

    private static void Probe(string path, SaveMode mode, string kind)
    {
        var op = Op("probe");
        bool old = kind == "old-null", positive = kind == "switch";
        var request = positive ? BagMove with { DstContainer = InvContainers.Equipped, DstSlot = 0 } : BagMove;
        Seed(path, customize: state =>
        {
            if (!old) return;
            ReceiptFor(state, op.Id, new { kind = "class-change-probe", op.CharacterId, request }, "null");
            ReceiptFor(state, "malformed", new { kind = "class-change-probe-v2", op.CharacterId, request }, "null", Initial - 1);
        });
        string? Read(RunService run) => kind switch
        {
            "default" => run.WeaponClassChangeTarget(op, request),
            "v2" => run.WeaponClassChangeTarget(op, request, safeReceipt: true),
            _ => run.WeaponClassChangeTarget(op, request, safeReceipt: false)
        };
        for (int pass = 0; pass < 2; pass++)
        {
            using var runs = Open(path, mode);
            var expected = positive ? "CNJ" : null;
            Check(Read(runs) == expected && Read(runs) == expected && runs.HasReceipt(op), "Probe replay mismatch");
            Check(runs.GetCharacter(Owner, Character).Career.SelectedJobId == "THM", "Probe changed class");
            if (old)
            {
                bool rejected = false;
                try { runs.WeaponClassChangeTarget(Op("malformed"), request, safeReceipt: true); }
                catch (InvalidDataException) { rejected = true; }
                Check(rejected, "Legacy null handling leaked into the v2 probe");
            }
            Position(runs, Home, Gil, old ? Initial : Initial + 1);
            ExpectRule("operation-conflict", () => runs.WeaponClassChangeTarget(op, request with { SrcSlot = 7 }, kind == "v2"));
        }
    }

    private static void BadLocation(string path, SaveMode mode, string kind)
    {
        Seed(path);
        var op = Op("retry");
        var places = new[]
        {
            Away with { X = double.NaN }, Away with { Y = double.PositiveInfinity },
            Away with { Z = double.NegativeInfinity }, Away with { Facing = double.NaN }
        };
        using (var runs = Open(path, mode))
        {
            void Apply(TownLocation at)
            {
                switch (kind)
                {
                    case "save": runs.SaveTownLocation(Owner, Character, at); break;
                    case "pay": runs.PayTravel(op, 123, at, "warp"); break;
                    case "refund": runs.RefundTravel(op, 123, at, "warp"); break;
                    case "move": runs.TravelMove(op, at.X, at.Y, at.Z, at.Facing); break;
                    default: throw new ArgumentOutOfRangeException(nameof(kind));
                }
            }
            foreach (var at in places)
            {
                if (kind == "move")
                    Check(runs.TravelMove(op, at.X, at.Y, at.Z, at.Facing) is
                        { Accepted: false, Reason: "invalid-location", Op: "move" }, "Bad movement was not refused");
                else ExpectRule("invalid-location", () => Apply(at));
                Position(runs, Home, Gil, Initial);
                Check(!runs.HasReceipt(op), "Invalid location consumed operation ID");
            }
            Apply(Away);
            Check(runs.HasReceipt(op) == (kind != "save"), "Valid retry receipt mismatch");
        }
        using var again = Open(path, mode);
        Position(again, kind == "move" ? Away with { TerritoryId = Home.TerritoryId } : Away,
            kind switch { "pay" => Gil - 123, "refund" => Gil + 123, _ => Gil }, Initial + 1);
    }

    private static void FareReplay(string path, SaveMode mode)
    {
        Seed(path);
        var pay = Op("pay");
        var refund = Op("refund");
        using (var runs = Open(path, mode))
        {
            runs.PayTravel(pay, 75, Away, "warp 5");
            Position(runs, Away, Gil - 75, Initial + 1);
        }
        using (var runs = Open(path, mode))
        {
            // Arrival and price are derived from the request, which alone defines a PayTravel replay.
            var paid = runs.PayTravel(pay, 99, Home, "warp 5");
            Check(paid.Career.Gil == Gil - 75 && paid.Career.TownLocation == Away, "Replayed derived inputs");
            runs.PayTravel(pay, 99, Home with { X = double.NaN }, "warp 5");
            ExpectRule("operation-conflict", () => runs.PayTravel(pay, 75, Away, "warp 6"));
            Position(runs, Away, Gil - 75, Initial + 1);
            runs.RefundTravel(refund, 75, Home, "warp 5");
            runs.RefundTravel(refund, 75, Away with { Z = double.NaN }, "warp 5");
            ExpectRule("operation-conflict", () => runs.RefundTravel(refund, 76, Home, "warp 5"));
            Position(runs, Home, Gil, Initial + 2);
        }
        using var again = Open(path, mode);
        Position(again, Home, Gil, Initial + 2);
        Check(again.HasReceipt(pay) && again.HasReceipt(refund), "Travel receipt missing");
        again.RefundTravel(Op("no-origin"), 0, null, "warp 7");
        Position(again, null, Gil, Initial + 3);
    }

    private static void Movement(string path, SaveMode mode, bool legacy)
    {
        var op = Op("move");
        const double x = 9, y = 10, z = 11, facing = 0.625;
        var saved = new TownLocation(Home.TerritoryId, x, y, z, facing);
        Seed(path, customize: state =>
        {
            if (!legacy) return;
            state.Careers[Character].TownLocation = saved;
            var reply = new TravelOutcome("move", true, null, 0, 0, saved.TerritoryId, x, y, z, facing,
                0, 0, false, false, [], [], Gil, -1, []);
            ReceiptFor(state, op.Id, new { kind = "travel-move", op.CharacterId, x, y, z },
                JsonSerializer.Serialize(reply, Json.Options));
        });
        for (int pass = 0; pass < 2; pass++)
        {
            using var runs = Open(path, mode);
            Check(runs.TravelMove(op, x, y, z, facing) is { Accepted: true, Facing: facing }, "Move failed");
            Check(runs.TravelMove(op, x, y, z, facing).X == x, "Move replay failed");
            ExpectRule("operation-conflict", () => runs.TravelMove(op, x + 1, y, z, facing));
            ExpectRule("operation-conflict", () => runs.TravelMove(op, x, y + 1, z, facing));
            ExpectRule("operation-conflict", () => runs.TravelMove(op, x, y, z + 1, facing));
            if (legacy) Check(runs.TravelMove(op, x, y, z, 1.5).Facing == facing, "Legacy move lost its original facing");
            else ExpectRule("operation-conflict", () => runs.TravelMove(op, x, y, z, 1.5));
            Position(runs, saved, Gil, legacy ? Initial : Initial + 1);
        }
    }

    // Public property serializes, but parameter not matching that property prevents deserialization.
    private sealed class BadRead(long input) { public long Balance { get; } = input; }
    private sealed record BadWrite(double Amount);

    // RunState has no floating point field. Force a failure as the serializer enumerates an offer,
    // after a valid career has already been serialized. No application hooks are needed.
    private sealed class BrokenList : IReadOnlyList<string>
    {
        public int Count => 1;
        public string this[int index] => throw new InvalidOperationException("injected-list");
        public IEnumerator<string> GetEnumerator() => throw new InvalidOperationException("injected-list");
        System.Collections.IEnumerator System.Collections.IEnumerable.GetEnumerator() => GetEnumerator();
    }

    private static void Rollback(string path, SaveMode mode, string failure)
    {
        var op = Op("attempt");
        var payload = new { kind = "synthetic", op.CharacterId };
        var limit = SaveStore.FullResultsPerCharacter;
        const string active = "synthetic-run";
        bool late = failure is "run" or "untracked-run" or "previous-run" or "settlement";
        Seed(path, customize: state =>
        {
            if (late)
            {
                state.Careers[Character].ActiveRunId = active;
                state.Runs[active] = new RunState { Id = active, CharacterId = Character, JobId = "THM", Level = 4 };
            }
            for (int i = 0; i < limit; i++) ReceiptFor(state, "earlier-" + i, payload, "42", Initial - limit + i);
        });
        bool RunIntact(SaveState state) => !late ||
            state.Careers[Character].ActiveRunId == active && state.Settlements.Count == 0 && state.Runs.Count == 1 &&
            state.Runs[active] is { Level: 4, Phase: RunPhase.Active, Offers: null };
        SaveStore Create() => new(path, _ => { }, mode);
        using (var store = Create())
        {
            store.Flush();
            var before = File.ReadAllBytes(path);
            bool attempted = false;
            long Debit(SaveState s)
            {
                attempted = true;
                return s.Careers[Character].Gil -= 100;
            }
            bool CorruptLocation(SaveState s)
            {
                Debit(s);
                s.Careers[Character].TownLocation = Home with { Y = double.NaN };
                return true;
            }
            bool LateFault(SaveState s)
            {
                Debit(s);
                var run = s.Runs[active];
                run.Level = 5;
                if (failure is "previous-run" or "settlement")
                {
                    s.Careers[Character].ActiveRunId = null;
                    run.Phase = RunPhase.Settled;
                }
                if (failure == "settlement")
                    s.Settlements[active] = new Settlement(active, Character, "THM", "test", true, 0, 14, 5, 0,
                        NewlyEligibleDraftAbilities: new BrokenList());
                else run.Offers = new OfferSet { Options = [new OfferOption("sample", false, new BrokenList())] };
                return true;
            }

            Exception? fault = null;
            try
            {
                switch (failure)
                {
                    case "serialize":
                        store.Mutate(op, payload, state => { Debit(state); return new BadWrite(double.NaN); });
                        break;
                    case "deserialize":
                        store.Mutate(op, payload, state => new BadRead(Debit(state)));
                        break;
                    case "null":
                        store.Mutate<string?>(op, payload, state => { Debit(state); return null; });
                        break;
                    case "fragment":
                        store.Mutate(op, payload, CorruptLocation);
                        break;
                    case "untracked":
                        store.UpdateUntracked(Character, CorruptLocation);
                        break;
                    case "run" or "previous-run" or "settlement":
                        store.Mutate(op, payload, LateFault);
                        break;
                    case "untracked-run":
                        store.UpdateUntracked(Character, LateFault);
                        break;
                    case "callback":
                        store.Mutate<long>(op, payload, state => { Debit(state); throw new RuleException("injected", "injected"); });
                        break;
                    default: throw new ArgumentOutOfRangeException(nameof(failure));
                }
            }
            catch (Exception ex) when (ex is ArgumentException or InvalidOperationException or InvalidDataException
                or NotSupportedException or JsonException or RuleException) { fault = ex; }
            Check(attempted && fault != null, "Fault did not abort a debit");
            Check(!late || fault!.Message.Contains("injected-list"), "Fault failed outside the selected fragment");
            store.Flush();
            var revision = store.Read(s => s.Revision);
            var balance = store.Read(s => s.Careers[Character].Gil);
            var count = store.Read(s => s.Receipts.Count);
            var hasReceipt = store.Read(s => s.Receipts.ContainsKey(Key(op.Id)));
            Check(revision == Initial && balance == Gil && count == limit && !hasReceipt &&
                store.Read(s => s.Receipts.ContainsKey(Key("earlier-0"))),
                $"After {fault?.GetType().Name}, revision={revision}, gil={balance}, receipts={count}, newReceipt={hasReceipt}");
            Check(store.Read(s => s.Careers[Character]).TownLocation == Home, "Failed write poisoned subsequent reads");
            Check(store.Read(RunIntact), "Rollback did not restore the active run");
            Check(before.SequenceEqual(File.ReadAllBytes(path)), "Failure changed persisted data");
            Check(store.Mutate(op, payload, Debit) == Gil - 100, "Retry failed");
            Check(store.Mutate(op, payload, Debit) == Gil - 100, "Retry double charged");
            Check(store.Read(s => s.Revision) == Initial + 1, "Retry advanced revision twice");
            store.WhenDurable(Initial + 1).WaitAsync(TimeSpan.FromSeconds(5)).GetAwaiter().GetResult();
        }
        using var again = Create();
        Check(again.Read(RunIntact), "Active run changed after reopening");
        Check(again.Read(s => s.Revision == Initial + 1 && s.Careers[Character].Gil == Gil - 100 &&
            s.Careers[Character].TownLocation == Home && s.Receipts.ContainsKey(Key(op.Id)) &&
            s.Receipts.Count == limit && !s.Receipts.ContainsKey(Key("earlier-0"))), "Retry not durable or receipt index changed");
        Check(again.Mutate<long>(op, payload, _ => throw new InvalidOperationException("Reapplied persisted debit")) == Gil - 100,
            "Stored result did not replay");
    }

    public static int Main(string[] args)
    {
        if (args.Length != 1) throw new ArgumentException("Expected a synthetic fixture directory.");
        var output = Directory.CreateDirectory(Path.Combine(args[0], Guid.NewGuid().ToString("N"))).FullName;
        var results = new List<string>();
        int failures = 0;
        foreach (var mode in new[] { SaveMode.WriteThrough, SaveMode.Deferred })
        {
            void Case(string name, Action<string> test)
            {
                string id = mode + "/" + name;
                try
                {
                    test(Path.Combine(output, mode + "-" + name + ".json"));
                    results.Add("PASS " + id);
                }
                catch (Exception e)
                {
                    failures++;
                    results.Add($"FAIL {id} {e.GetType().Name} {e.Message}");
                    Console.Error.WriteLine(results[^1]);
                }
            }
            foreach (bool populated in new[] { false, true })
            {
                var suffix = populated ? "populated" : "empty";
                Case("chapter-" + suffix, p => Snapshot(p, mode, populated, false));
                Case("collection-" + suffix, p => Snapshot(p, mode, populated, true));
            }
            foreach (var probe in new[] { "default", "v1", "v2", "old-null", "switch" })
                Case("weapon-" + probe, p => Probe(p, mode, probe));
            foreach (var kind in new[] { "save", "pay", "refund", "move" })
                Case("invalid-" + kind, p => BadLocation(p, mode, kind));
            Case("fare-replay", p => FareReplay(p, mode));
            Case("move-replay", p => Movement(p, mode, false));
            Case("move-legacy", p => Movement(p, mode, true));
            foreach (var fault in new[] { "callback", "serialize", "deserialize", "null", "fragment", "untracked",
                "run", "untracked-run", "previous-run", "settlement" })
                Case("rollback-" + fault, p => Rollback(p, mode, fault));
        }
        string summary = $"Transaction guards passed {results.Count - failures}/{results.Count} scenarios";
        File.WriteAllLines(Path.Combine(output, "results.txt"), results.Append(summary));
        Console.WriteLine(summary);
        Console.WriteLine("Synthetic evidence " + output);
        return failures == 0 ? 0 : 1;
    }
}
