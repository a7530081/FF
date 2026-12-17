using System.Buffers;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

internal sealed record SaveEnvelope(int Version, string Sha256, string Payload);

/// <summary>How a <see cref="RunService"/> keeps its save file.</summary>
public enum SaveMode
{
    /// <summary>
    /// Every call takes the cross-process lock file, reloads and verifies the file, and a mutation is on disk
    /// before it returns. Several instances (and offline tools) may share one file. Used by tools and tests.
    /// </summary>
    WriteThrough,
    /// <summary>
    /// The single authority process holds the lock file for its lifetime, keeps the verified state in memory and
    /// persists it on a dedicated writer thread (coalesced, atomic temp file + fsync + replace). Callers that must
    /// acknowledge a mutation await <see cref="RunService.WhenDurable"/>. Used by the game server.
    /// </summary>
    Deferred
}

/// <summary>
/// Save file store. File format: an envelope {version, sha256, payload} whose payload is the JSON SaveState and whose
/// sha256 is the upper-case SHA-256 of the payload's UTF-8 bytes. Both modes share the operation receipt rules:
/// payload-bound idempotent replay, and bounded retention (see <see cref="ReceiptPolicy"/>).
/// </summary>
internal sealed class SaveStore : IDisposable
{
    // Receipts keep their full result for the newest few operations of each character (client retries return the
    // original reply); older receipts that idempotency still needs keep only their payload hash.
    internal const int FullResultsPerCharacter = 8;
    private static readonly JsonSerializerOptions Compact = new(Json.Options) { WriteIndented = false };
    // Test switch: after every commit and rollback, compare the persisted image with a full serialisation.
    private readonly bool VerifyFragments = Environment.GetEnvironmentVariable("REIMAGINED_SAVE_VERIFY") == "1";

    private readonly string path;
    private readonly Action<Career> reconcileCareer;
    private readonly Action<RunState>? reconcileActiveRun;
    private readonly Func<SaveState, Operation, object>? currentView;
    private readonly SaveMode mode;

    // Deferred mode state. All fields below are guarded by sync.
    private readonly object sync = new();
    private SaveState state = new();
    private readonly SortedDictionary<string, byte[]> careerJson = new(StringComparer.Ordinal);
    private readonly SortedDictionary<string, byte[]> runJson = new(StringComparer.Ordinal);
    private readonly SortedDictionary<string, byte[]> settlementJson = new(StringComparer.Ordinal);
    private readonly SortedDictionary<string, byte[]> receiptJson = new(StringComparer.Ordinal);
    private readonly Dictionary<string, List<string>> receiptsByCharacter = new(StringComparer.Ordinal);
    private readonly List<(long Revision, TaskCompletionSource Done)> waiters = [];
    private FileStream? lifetimeLock;
    private Thread? writer;
    private bool dirty;
    private bool writing;
    private bool stopping;
    private long durableRevision;
    private Exception? writeFailure;
    private (long Length, DateTime Written)? lastWritten;

    public SaveStore(string path, Action<Career> reconcileCareer, SaveMode mode = SaveMode.WriteThrough,
        Func<SaveState, Operation, object>? currentView = null, Action<RunState>? reconcileActiveRun = null)
    {
        this.path = Path.GetFullPath(path);
        this.reconcileCareer = reconcileCareer;
        this.reconcileActiveRun = reconcileActiveRun;
        this.mode = mode;
        this.currentView = currentView;
        Directory.CreateDirectory(Path.GetDirectoryName(this.path)!);
        if (mode == SaveMode.Deferred) OpenDeferred();
    }

    public long Revision { get { lock (sync) return state.Revision; } }

    public T Read<T>(Func<SaveState, T> read)
    {
        if (mode == SaveMode.WriteThrough)
        {
            using var gate = AcquireLock();
            return read(Load(out _));
        }
        lock (sync)
        {
            ThrowIfClosed();
            // Callers serialise results outside every lock; never hand out live objects.
            return Clone(read(state));
        }
    }

    private static string PayloadHash(object payload) =>
        Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(JsonSerializer.Serialize(payload, Json.Options))));

    public T Mutate<T>(Operation operation, object payload, Func<SaveState, T> update) =>
        MutateCompatible(operation, payload, update);

    internal T MutateCompatible<T>(Operation operation, object payload, Func<SaveState, T> update,
        object? legacyReplayPayload = null, Func<T>? legacyNullResult = null)
    {
        if (string.IsNullOrWhiteSpace(operation.Id) || operation.Id.Length > 128 ||
            string.IsNullOrWhiteSpace(operation.OwnerId) || string.IsNullOrWhiteSpace(operation.CharacterId))
            throw new RuleException("invalid-operation", "An operation needs a bounded ID, owner and character.");
        var key = operation.OwnerId + "\0" + operation.Id;
        // Same hash as every earlier save so pre-existing receipts still bind their payloads.
        var hash = PayloadHash(payload);
        T Reuse(SaveState current, Receipt stored)
        {
            // Only old receipts may use the old shape. Never write the legacy hash for new operations.
            var match = hash;
            if (stored.PayloadHash != hash && legacyReplayPayload != null) match = PayloadHash(legacyReplayPayload);
            if (stored.PayloadHash == match && stored.ResultJson == "null" && legacyNullResult != null)
                return legacyNullResult();
            return Replay<T>(current, operation, stored, match);
        }
        if (mode == SaveMode.WriteThrough)
        {
            using var gate = AcquireLock();
            var loaded = Load(out _);
            if (loaded.Receipts.TryGetValue(key, out var stored)) return Reuse(loaded, stored);
            var runBefore = loaded.Careers.GetValueOrDefault(operation.CharacterId)?.ActiveRunId;
            var careerExisted = loaded.Careers.ContainsKey(operation.CharacterId);
            var result = update(loaded);
            var detached = Commit(loaded, operation, key, hash, result, runBefore, careerExisted, null);
            Persist(loaded);
            return detached;
        }
        lock (sync)
        {
            ThrowIfClosed();
            if (state.Receipts.TryGetValue(key, out var stored)) return Reuse(state, stored);
            var characterId = operation.CharacterId;
            var careerBefore = careerJson.GetValueOrDefault(characterId);
            var runBefore = state.Careers.GetValueOrDefault(characterId)?.ActiveRunId;
            T detached;
            try
            {
                var result = update(state);
                detached = Commit(state, operation, key, hash, result, runBefore, careerBefore is not null, receiptsByCharacter);
            }
            catch
            {
                Rollback(characterId, careerBefore, runBefore);
                if (VerifyFragments) Verify("rollback of " + operation.Id);
                throw;
            }
            if (VerifyFragments) Verify("commit of " + operation.Id);
            dirty = true;
            Monitor.PulseAll(sync);
            return detached;
        }
    }

    /// <summary>
    /// A state-setting change that needs no idempotency receipt (for example a town position): the update returns
    /// whether it changed anything; only then is the revision advanced and the change persisted. It never evicts
    /// another operation's receipt.
    /// </summary>
    public bool UpdateUntracked(string characterId, Func<SaveState, bool> update)
    {
        if (mode == SaveMode.WriteThrough)
        {
            using var gate = AcquireLock();
            var loaded = Load(out _);
            if (!update(loaded)) return false;
            loaded.Revision++;
            Persist(loaded);
            return true;
        }
        lock (sync)
        {
            ThrowIfClosed();
            var careerBefore = careerJson.GetValueOrDefault(characterId);
            var runBefore = state.Careers.GetValueOrDefault(characterId)?.ActiveRunId;
            try
            {
                if (!update(state)) return false;
                RefreshFragments(characterId, runBefore);
            }
            catch
            {
                Rollback(characterId, careerBefore, runBefore);
                throw;
            }
            state.Revision++;
            if (VerifyFragments) Verify("untracked update of " + characterId);
            dirty = true;
            Monitor.PulseAll(sync);
            return true;
        }
    }

    /// <summary>Completes when every mutation up to <paramref name="revision"/> is on disk (Deferred mode).</summary>
    public Task WhenDurable(long revision)
    {
        if (mode == SaveMode.WriteThrough) return Task.CompletedTask;
        lock (sync)
        {
            if (durableRevision >= revision) return Task.CompletedTask;
            if (writeFailure is not null && stopping) return Task.FromException(writeFailure);
            var done = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
            waiters.Add((revision, done));
            return done.Task;
        }
    }

    /// <summary>Blocks until everything committed so far (including a load-time migration) is on disk.</summary>
    public void Flush()
    {
        if (mode == SaveMode.WriteThrough) return;
        var deadline = Environment.TickCount64 + 30_000;
        lock (sync)
        {
            while (dirty || writing)
            {
                if (writeFailure is not null) throw new IOException("The save could not be written: " + writeFailure.Message, writeFailure);
                var remaining = deadline - Environment.TickCount64;
                if (remaining <= 0) throw new IOException("The save writer did not finish within 30 seconds.");
                Monitor.Wait(sync, (int)Math.Min(remaining, 250));
            }
        }
    }

    public void Dispose()
    {
        if (mode == SaveMode.WriteThrough) return;
        Thread? thread;
        lock (sync)
        {
            if (stopping) return;
            stopping = true;
            thread = writer;
            Monitor.PulseAll(sync);
        }
        // The writer drains every pending commit before it exits.
        thread?.Join();
        lock (sync)
        {
            lifetimeLock?.Dispose();
            lifetimeLock = null;
            foreach (var (_, done) in waiters)
                done.TrySetException(writeFailure ?? new ObjectDisposedException(nameof(SaveStore)));
            waiters.Clear();
            if (writeFailure is not null)
                throw new IOException("Pending career changes could not be written: " + writeFailure.Message, writeFailure);
        }
    }

    // ---------------------------------------------------------------- shared rules

    private T Replay<T>(SaveState current, Operation operation, Receipt receipt, string hash)
    {
        if (receipt.PayloadHash != hash) throw new RuleException("operation-conflict", "An operation ID was reused with another payload.");
        if (receipt.ResultJson is not null) return Deserialize<T>(receipt.ResultJson);
        // Compacted receipt: the operation was applied; its original view is no longer stored. Return the current view.
        if (currentView is not null && typeof(T) == typeof(CharacterView))
            return mode == SaveMode.Deferred ? Clone((T)currentView(current, operation)) : (T)currentView(current, operation);
        throw new InvalidDataException("Stored operation receipt has no result.");
    }

    /// <summary>Validate the detached result and changed fragments before publishing any new receipt or revision.</summary>
    private T Commit<T>(SaveState target, Operation operation, string key, string hash, T result, string? runBefore,
        bool careerExisted, Dictionary<string, List<string>>? index)
    {
        var resultJson = JsonSerializer.Serialize(result, Compact);
        var detached = Deserialize<T>(resultJson);
        var revision = checked(target.Revision + 1);
        // Previously every load reconciled every career before use; a career only changes through its own operations.
        if (target.Careers.TryGetValue(operation.CharacterId, out var career)) reconcileCareer(career);
        var receipt = new Receipt(hash, resultJson, operation.CharacterId, runBefore ?? career?.ActiveRunId, revision,
            result is CharacterView ? "view" : result is Settlement ? "settlement" : null, careerExisted ? null : true);
        if (mode == SaveMode.Deferred)
        {
            var receiptBytes = JsonSerializer.SerializeToUtf8Bytes(receipt, Compact);
            RefreshFragments(operation.CharacterId, runBefore);
            receiptJson[key] = receiptBytes;
        }
        target.Revision = revision;
        target.Receipts.Add(key, receipt);
        var keys = index is null ? CharacterReceipts(target, operation.CharacterId) : Index(index, operation.CharacterId);
        if (index is not null) keys.Add(key);
        var activeChanged = runBefore != career?.ActiveRunId;
        ApplyRetention(target, keys, career?.ActiveRunId, sweep: index is null || activeChanged);
        return detached;
    }

    /// <summary>
    /// Retention rule (per character, keys ordered oldest→newest):
    /// - the newest <see cref="FullResultsPerCharacter"/> keep their full result;
    /// - older receipts of the character's current active run, and the character's creation receipt, are kept as
    ///   hash-only (a restart re-runs the encounter from a checkpoint and must not grant stable reward IDs twice;
    ///   a retried creation must not report character-exists);
    /// - every other older receipt is removed (its run is settled, or it was a run-less request whose retry window passed).
    /// </summary>
    private void ApplyRetention(SaveState target, List<string> keys, string? activeRunId, bool sweep)
    {
        var boundary = keys.Count - FullResultsPerCharacter;
        if (boundary <= 0) return;
        var from = sweep ? 0 : boundary - 1;
        var kept = new List<string>(keys.Count);
        for (var i = 0; i < keys.Count; i++)
        {
            var key = keys[i];
            if (i < from || i >= boundary || !target.Receipts.TryGetValue(key, out var receipt)) { if (target.Receipts.ContainsKey(key)) kept.Add(key); continue; }
            var needed = receipt.Pinned == true || receipt.RunId is not null && receipt.RunId == activeRunId || receipt.CharacterId is null;
            if (!needed)
            {
                target.Receipts.Remove(key);
                if (mode == SaveMode.Deferred) receiptJson.Remove(key);
                continue;
            }
            if (receipt.ResultJson is not null && receipt.Kind == "view")
            {
                var compacted = receipt with { ResultJson = null };
                target.Receipts[key] = compacted;
                if (mode == SaveMode.Deferred) receiptJson[key] = JsonSerializer.SerializeToUtf8Bytes(compacted, Compact);
            }
            kept.Add(key);
        }
        keys.Clear();
        keys.AddRange(kept);
    }

    private static List<string> Index(Dictionary<string, List<string>> index, string characterId)
    {
        if (!index.TryGetValue(characterId, out var keys)) index.Add(characterId, keys = []);
        return keys;
    }

    private static List<string> CharacterReceipts(SaveState target, string characterId) => target.Receipts
        .Where(entry => entry.Value.CharacterId == characterId)
        .OrderBy(entry => entry.Value.Sequence).ThenBy(entry => entry.Key, StringComparer.Ordinal)
        .Select(entry => entry.Key).ToList();

    /// <summary>
    /// Loads attribute legacy receipts (saved before receipts carried their character/run) from their stored result,
    /// then apply the retention rule to every character. Returns the number of receipts removed or compacted.
    /// </summary>
    private int Normalize(SaveState target, Dictionary<string, List<string>>? index)
    {
        var changed = 0;
        foreach (var (key, receipt) in target.Receipts.ToArray())
        {
            if (receipt.CharacterId is not null) continue;
            var attributed = Attribute(key, receipt);
            if (attributed is null) continue;
            target.Receipts[key] = attributed;
            changed++;
        }
        var before = target.Receipts.Count;
        var compactedBefore = target.Receipts.Values.Count(r => r.ResultJson is null);
        foreach (var group in target.Receipts.Where(entry => entry.Value.CharacterId is not null)
                     .GroupBy(entry => entry.Value.CharacterId!, StringComparer.Ordinal).ToArray())
        {
            var keys = group.OrderBy(entry => entry.Value.Sequence).ThenBy(entry => entry.Key, StringComparer.Ordinal)
                .Select(entry => entry.Key).ToList();
            ApplyRetention(target, keys, target.Careers.GetValueOrDefault(group.Key)?.ActiveRunId, sweep: true);
            if (index is not null) index[group.Key] = keys;
        }
        return changed + (before - target.Receipts.Count) + (target.Receipts.Values.Count(r => r.ResultJson is null) - compactedBefore);
    }

    private static Receipt? Attribute(string key, Receipt receipt)
    {
        if (receipt.ResultJson is null) return null;
        try
        {
            using var document = JsonDocument.Parse(receipt.ResultJson);
            var root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object) return null;
            if (TryGet(root, "career", out var career) && TryGet(career, "characterId", out var id) && id.ValueKind == JsonValueKind.String)
            {
                string? runId = TryGet(root, "run", out var run) && run.ValueKind == JsonValueKind.Object && TryGet(run, "id", out var runKey)
                    ? runKey.GetString() : null;
                long sequence = TryGet(root, "revision", out var revision) && revision.TryGetInt64(out var number) ? number : 0;
                var operationId = key[(key.IndexOf('\0') + 1)..];
                return receipt with { CharacterId = id.GetString(), RunId = runId, Sequence = sequence, Kind = "view",
                    Pinned = operationId.StartsWith("create-", StringComparison.Ordinal) ? true : null };
            }
            if (TryGet(root, "characterId", out var owner) && owner.ValueKind == JsonValueKind.String && TryGet(root, "runId", out var settled))
                return receipt with { CharacterId = owner.GetString(), RunId = settled.GetString(), Sequence = 0, Kind = "settlement" };
        }
        catch (JsonException) { }
        return null;
    }

    private static bool TryGet(JsonElement element, string name, out JsonElement value)
    {
        foreach (var property in element.EnumerateObject())
            if (string.Equals(property.Name, name, StringComparison.OrdinalIgnoreCase)) { value = property.Value; return true; }
        value = default;
        return false;
    }

    private static T Deserialize<T>(string json) => JsonSerializer.Deserialize<T>(json, Compact)
        ?? throw new InvalidDataException("Stored operation receipt is invalid.");

    private static T Clone<T>(T value)
    {
        // Only immutable scalars are returned as-is; every other value (including structs such as tuples, whose
        // fields JSON would drop) must be a JSON round-trippable class so callers never hold live state.
        if (value is null || value is string || typeof(T).IsPrimitive || typeof(T).IsEnum) return value;
        if (typeof(T).IsValueType) throw new InvalidOperationException($"Store reads must return a class or scalar, not {typeof(T)}.");
        return JsonSerializer.Deserialize<T>(JsonSerializer.SerializeToUtf8Bytes(value, Compact), Compact)!;
    }

    // ---------------------------------------------------------------- file format

    private FileStream AcquireLock()
    {
        var deadline = Environment.TickCount64 + 5000;
        while (true)
        {
            try { return new FileStream(path + ".lock", FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None); }
            catch (IOException) when (Environment.TickCount64 < deadline) { Thread.Sleep(10); }
        }
    }

    private SaveState Load(out byte[]? original)
    {
        original = null;
        RecoverInterruptedReplace();
        if (!File.Exists(path)) return new SaveState();
        original = File.ReadAllBytes(path);
        var text = original.AsSpan();
        if (text.StartsWith(Encoding.UTF8.Preamble)) text = text[Encoding.UTF8.Preamble.Length..];
        var envelope = JsonSerializer.Deserialize<SaveEnvelope>(text, Json.Options)
            ?? throw new InvalidDataException("Empty save envelope.");
        if (envelope.Version != 1) throw new InvalidDataException("Unsupported save envelope.");
        var hash = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(envelope.Payload)));
        if (hash != envelope.Sha256) throw new InvalidDataException("Save checksum mismatch. Current state was not changed.");
        var loaded = JsonSerializer.Deserialize<SaveState>(envelope.Payload, Json.Options)
            ?? throw new InvalidDataException("Save payload is empty.");
        if (loaded.SchemaVersion != 1) throw new InvalidDataException("Unsupported run save schema.");
        foreach (var career in loaded.Careers.Values) reconcileCareer(career);
        if (reconcileActiveRun is not null)
            foreach (var career in loaded.Careers.Values)
                if (career.ActiveRunId is { } active && loaded.Runs.TryGetValue(active, out var run)) reconcileActiveRun(run);
        if (mode == SaveMode.WriteThrough) Normalize(loaded, null);
        return loaded;
    }

    /// <summary>
    /// File.Replace (Win32 ReplaceFile) is not one atomic step: it renames the save to <c>.previous</c> and then renames the
    /// temporary file to the save. A process killed (or a power loss) between the two renames leaves no save, the last
    /// durable version as <c>.previous</c> and the new temporary file. Every waiter of the interrupted write is still waiting
    /// (durability is acknowledged only after the replace returns), so <c>.previous</c> holds everything acknowledged.
    /// Before this, the next load saw no save and started an empty state. Only that exact signature (no save, a
    /// <c>.previous</c>, and a temporary file of this save) is restored; a save that was deliberately removed together with
    /// its temporary files stays absent. Called under the lock file (per call or for the authority's lifetime), so no other
    /// writer of this save can be inside its own replace while this runs.
    /// </summary>
    private void RecoverInterruptedReplace()
    {
        if (File.Exists(path)) return;
        var folder = Path.GetDirectoryName(path)!;
        var name = Path.GetFileName(path);
        // A restore copy left by a process killed during an earlier restore, before its move (after the move it no longer
        // exists, so a leftover only occurs while the save is still absent). Never loaded.
        foreach (var leftover in Directory.EnumerateFiles(folder, name + ".*.restore").ToArray()) File.Delete(leftover);
        var previous = path + ".previous";
        if (!File.Exists(previous)) return;
        var unacknowledged = Directory.EnumerateFiles(folder, name + ".*.tmp").ToArray();
        if (unacknowledged.Length == 0) return;
        var restoring = path + "." + Guid.NewGuid().ToString("N") + ".restore";
        try
        {
            using (var source = new FileStream(previous, FileMode.Open, FileAccess.Read, FileShare.Read))
            using (var copy = new FileStream(restoring, FileMode.CreateNew, FileAccess.Write, FileShare.None, 1, FileOptions.None))
            {
                source.CopyTo(copy);
                copy.Flush(flushToDisk: true);
            }
            // A plain rename onto a name that does not exist: atomic, and .previous stays as it was.
            File.Move(restoring, path);
        }
        finally
        {
            if (File.Exists(restoring)) File.Delete(restoring);
        }
        // The interrupted write was never acknowledged; once the save is back its temporary file is only a stale signature
        // (a write-through reader would otherwise leave it, and a later deliberate removal of the save would be undone).
        foreach (var stale in unacknowledged) File.Delete(stale);
        Console.Error.WriteLine($"[save-store] {path} was missing after an interrupted replace; restored from {Path.GetFileName(previous)}.");
    }

    private void Persist(SaveState saved)
    {
        var payload = JsonSerializer.SerializeToUtf8Bytes(saved, Compact);
        WriteEnvelope(payload);
    }

    private void WriteEnvelope(byte[] payload)
    {
        var buffer = new ArrayBufferWriter<byte>(payload.Length + payload.Length / 8 + 256);
        using (var json = new Utf8JsonWriter(buffer))
        {
            json.WriteStartObject();
            json.WriteNumber("version", 1);
            json.WriteString("sha256", Convert.ToHexString(SHA256.HashData(payload)));
            json.WriteString("payload", payload);
            json.WriteEndObject();
        }
        var temporary = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
        try
        {
            using (var file = new FileStream(temporary, FileMode.CreateNew, FileAccess.Write, FileShare.None, 1, FileOptions.None))
            {
                file.Write(buffer.WrittenSpan);
                file.Flush(flushToDisk: true);
            }
            if (File.Exists(path)) File.Replace(temporary, path, path + ".previous", ignoreMetadataErrors: true);
            else File.Move(temporary, path);
        }
        finally
        {
            if (File.Exists(temporary)) File.Delete(temporary);
        }
    }

    // ---------------------------------------------------------------- deferred mode

    private void OpenDeferred()
    {
        // Same 5 s retry as the per-call lock: a just-killed predecessor may still be releasing its handle.
        try { lifetimeLock = AcquireLock(); }
        catch (IOException error)
        {
            throw new IOException($"The save {path} is in use by another process (its .lock file is held). " +
                "Only one authority may own a save; stop the other process or use another state directory.", error);
        }
        try
        {
            // Before the temporary files go: they are part of the interrupted-replace signature.
            RecoverInterruptedReplace();
            // Temporary files of an earlier process that was killed before its replace; this process now owns the save.
            foreach (var stale in Directory.EnumerateFiles(Path.GetDirectoryName(path)!, Path.GetFileName(path) + ".*.tmp"))
                File.Delete(stale);
            state = Load(out var original);
            var migrated = Normalize(state, receiptsByCharacter);
            if (migrated > 0 && original is not null)
            {
                // One-time copy of the pre-retention file; career data is unchanged by the migration.
                var backup = path + ".pre-receipt-retention";
                if (!File.Exists(backup)) File.WriteAllBytes(backup, original);
            }
            foreach (var (id, career) in state.Careers) careerJson[id] = JsonSerializer.SerializeToUtf8Bytes(career, Compact);
            foreach (var (id, run) in state.Runs) runJson[id] = JsonSerializer.SerializeToUtf8Bytes(run, Compact);
            foreach (var (id, settlement) in state.Settlements) settlementJson[id] = JsonSerializer.SerializeToUtf8Bytes(settlement, Compact);
            foreach (var (id, receipt) in state.Receipts) receiptJson[id] = JsonSerializer.SerializeToUtf8Bytes(receipt, Compact);
            if (VerifyFragments) Verify("load");
            durableRevision = state.Revision;
            dirty = migrated > 0;
            if (File.Exists(path)) { var info = new FileInfo(path); lastWritten = (info.Length, info.LastWriteTimeUtc); }
        }
        catch
        {
            lifetimeLock.Dispose();
            lifetimeLock = null;
            throw;
        }
        writer = new Thread(WriterLoop) { IsBackground = true, Name = "save-writer", Priority = ThreadPriority.AboveNormal };
        writer.Start();
    }

    private void ThrowIfClosed()
    {
        if (stopping) throw new ObjectDisposedException(nameof(SaveStore), "The save store is closed.");
    }

    private void Rollback(string characterId, byte[]? careerBefore, string? runBefore)
    {
        if (careerBefore is null) state.Careers.Remove(characterId);
        else state.Careers[characterId] = JsonSerializer.Deserialize<Career>(careerBefore, Compact)!;
        if (runBefore is not null && runJson.TryGetValue(runBefore, out var run))
            state.Runs[runBefore] = JsonSerializer.Deserialize<RunState>(run, Compact)!;
        // Updates only add entries. Drop any uncommitted addition; restore anything removed.
        Restore(state.Careers, careerJson);
        Restore(state.Runs, runJson);
        Restore(state.Settlements, settlementJson);
    }

    private static void Restore<TValue>(SortedDictionary<string, TValue> live, SortedDictionary<string, byte[]> committed)
    {
        if (live.Count == committed.Count && live.Keys.Zip(committed.Keys).All(pair => pair.First == pair.Second)) return;
        foreach (var key in live.Keys.Where(key => !committed.ContainsKey(key)).ToArray()) live.Remove(key);
        foreach (var (key, json) in committed)
            if (!live.ContainsKey(key)) live.Add(key, JsonSerializer.Deserialize<TValue>(json, Compact)!);
    }

    private void RefreshFragments(string characterId, string? runBefore)
    {
        // Until all serialization succeeds the old fragments must still be usable by Rollback.
        // The common path stages one career and, at most, its current run. Extra entries are
        // rare and allocated only for insertions, never by copying the entire save.
        state.Careers.TryGetValue(characterId, out var career);
        var careerBytes = career == null ? null : JsonSerializer.SerializeToUtf8Bytes(career, Compact);
        var active = career?.ActiveRunId;
        var currentBytes = active != null && state.Runs.TryGetValue(active, out var current)
            ? JsonSerializer.SerializeToUtf8Bytes(current, Compact) : null;
        var oldBytes = runBefore != null && runBefore != active && state.Runs.TryGetValue(runBefore, out var previous)
            ? JsonSerializer.SerializeToUtf8Bytes(previous, Compact) : null;

        List<(SortedDictionary<string, byte[]> Map, string Key, byte[] Bytes)>? additions = null;
        void StageNew<T>(SortedDictionary<string, T> live, SortedDictionary<string, byte[]> committed,
            string? first = null, string? second = null)
        {
            if (live.Count == committed.Count) return;
            foreach (var (id, value) in live)
                if (id != first && id != second && !committed.ContainsKey(id))
                    (additions ??= []).Add((committed, id, JsonSerializer.SerializeToUtf8Bytes(value, Compact)));
        }
        StageNew(state.Careers, careerJson, characterId);
        StageNew(state.Runs, runJson, active, runBefore);
        StageNew(state.Settlements, settlementJson);

        if (careerBytes == null) careerJson.Remove(characterId);
        else careerJson[characterId] = careerBytes;
        if (currentBytes != null) runJson[active!] = currentBytes;
        if (oldBytes != null) runJson[runBefore!] = oldBytes;
        if (additions != null)
            foreach (var (map, id, bytes) in additions) map[id] = bytes;
    }

    private void Verify(string when)
    {
        var expected = JsonSerializer.SerializeToUtf8Bytes(state, Compact);
        var composed = Compose(state.Revision, careerJson.ToArray(), runJson.ToArray(), settlementJson.ToArray(), receiptJson.ToArray());
        if (!expected.AsSpan().SequenceEqual(composed))
            throw new InvalidOperationException($"Save fragments diverged from the live state after {when}. " +
                "An update touched an entity other than its own career and active run.");
    }

    private static byte[] Compose(long revision, KeyValuePair<string, byte[]>[] careers, KeyValuePair<string, byte[]>[] runs,
        KeyValuePair<string, byte[]>[] settlements, KeyValuePair<string, byte[]>[] receipts)
    {
        var size = 256L;
        foreach (var part in new[] { careers, runs, settlements, receipts })
            foreach (var (key, value) in part) size += value.Length + key.Length * 6 + 4;
        var buffer = new ArrayBufferWriter<byte>((int)Math.Min(size, int.MaxValue));
        using (var json = new Utf8JsonWriter(buffer, new JsonWriterOptions { Encoder = Compact.Encoder, SkipValidation = true }))
        {
            json.WriteStartObject();
            json.WriteNumber("schemaVersion", 1);
            json.WriteNumber("revision", revision);
            Section("careers", careers);
            Section("runs", runs);
            Section("settlements", settlements);
            Section("receipts", receipts);
            json.WriteEndObject();

            void Section(string name, KeyValuePair<string, byte[]>[] entries)
            {
                json.WriteStartObject(name);
                foreach (var (key, value) in entries)
                {
                    json.WritePropertyName(key);
                    json.WriteRawValue(value, skipInputValidation: true);
                }
                json.WriteEndObject();
            }
        }
        return buffer.WrittenSpan.ToArray();
    }

    private void WriterLoop()
    {
        var failingSince = 0L;
        while (true)
        {
            long revision;
            KeyValuePair<string, byte[]>[] careers, runs, settlements, receipts;
            lock (sync)
            {
                while (!dirty && !stopping) Monitor.Wait(sync);
                if (!dirty) return;
                // Fragments are immutable byte arrays; copying the references is enough for a consistent snapshot.
                revision = state.Revision;
                careers = careerJson.ToArray();
                runs = runJson.ToArray();
                settlements = settlementJson.ToArray();
                receipts = receiptJson.ToArray();
                dirty = false;
                writing = true;
            }
            try
            {
                var payload = Compose(revision, careers, runs, settlements, receipts);
                PreserveForeignCopy();
                WriteEnvelope(payload);
                var info = new FileInfo(path);
                List<TaskCompletionSource> finished;
                lock (sync)
                {
                    lastWritten = (info.Length, info.LastWriteTimeUtc);
                    durableRevision = Math.Max(durableRevision, revision);
                    writeFailure = null;
                    writing = false;
                    Monitor.PulseAll(sync);
                    finished = [];
                    for (var i = waiters.Count - 1; i >= 0; i--)
                        if (waiters[i].Revision <= durableRevision) { finished.Add(waiters[i].Done); waiters.RemoveAt(i); }
                }
                failingSince = 0;
                foreach (var done in finished) done.TrySetResult();
            }
            catch (Exception error) when (error is IOException or UnauthorizedAccessException)
            {
                Console.Error.WriteLine($"[save-writer] {DateTime.Now:HH:mm:ss.fff} write of revision {revision} failed: {error.Message}");
                if (failingSince == 0) failingSince = Environment.TickCount64;
                List<TaskCompletionSource> failed = [];
                lock (sync)
                {
                    dirty = true;
                    writing = false;
                    writeFailure = error;
                    Monitor.PulseAll(sync);
                    // Requests waiting for durability get an error after 10 s instead of hanging; state stays in memory and is retried.
                    if (Environment.TickCount64 - failingSince > 10_000 || stopping)
                    {
                        failed.AddRange(waiters.Select(waiter => waiter.Done));
                        waiters.Clear();
                    }
                    if (stopping && Environment.TickCount64 - failingSince > 10_000) return;
                }
                foreach (var done in failed) done.TrySetException(error);
                Thread.Sleep(Math.Min(1000, 50 + (int)((Environment.TickCount64 - failingSince) / 10)));
            }
        }
    }

    private void PreserveForeignCopy()
    {
        if (lastWritten is not { } expected || !File.Exists(path)) return;
        var info = new FileInfo(path);
        if (info.Length == expected.Length && info.LastWriteTimeUtc == expected.Written) return;
        // Another program rewrote the save while this authority owned it. Its content is not loaded; keep a copy.
        var copy = path + ".foreign-" + DateTime.UtcNow.ToString("yyyyMMddHHmmssfff");
        File.Copy(path, copy);
        Console.Error.WriteLine($"[save-writer] {path} was modified by another program while this authority owned it; " +
            $"that version was preserved as {Path.GetFileName(copy)} and replaced by the authority state.");
    }
}
