namespace Reimagined.Runs;

/// <summary>
/// A single-step race. The sheet puts the battle prompt and the conversation
/// on the same sequence. Only a successful instance return may advance it.
/// </summary>
public static class QuestContest
{
    public const int Quest = 66347, Battle = 59, Marker = 4259892, From = 135, Arena = 307, Keeper = 1006265;
    public const int Prerequisite = 66346, Issuer = 1006264, Reporter = 1006266, Destination = 137;

    public static bool AtKeeper(System.Numerics.Vector3 feet) =>
        System.Numerics.Vector3.DistanceSquared(feet, new(703.529f, 65.783f, -288.749f)) <= 36;
    public static bool Ready(QuestCatalog catalog) =>
        Environment.GetEnvironmentVariable("OF_QB59_CONTEST") == "1" &&
        catalog.Battles.Served(Quest) && Shape(catalog.Find(Quest));

    internal static bool Shape(QuestDef? q) => q is
    {
        Id: Quest, IsTrial: false, Level: 30, IssuerNpc: Issuer, IssuerTerritory: From,
        ReceiverNpc: Reporter, ReceiverTerritory: Destination, Previous: [Prerequisite], PreviousJoin: "all",
        InstanceCfcIds: [], QuestBattleIds: [Battle],
        Steps: [{ Seq: 0, Type: "accept" }, { Seq: 1, Type: "talk", TargetNpcs: [Keeper] },
            { Seq: 255, Type: "report" }],
        Rewards: { Gil: 2416, ExpFactor: 400, Items: [], OptionalItems: [] }
    } && q.Capabilities.Contains(QuestBattlePrompt.Capability);

    // Persist only the acceptance generation and the successful return. No
    // live ticket survives a session restart. An old plain seq 255 is invalid.
    public sealed record Progress(Guid Admission, Guid? ReturnedAttempt = null);
    internal static bool Reportable(ClientQuestLog log, QuestProgress p) =>
        p is { Seq: 255, Contest: { Admission: var admission, ReturnedAttempt: Guid winner } } &&
        admission != Guid.Empty && winner != Guid.Empty && winner != admission &&
        log.Completed.Contains(Prerequisite) && !log.Completed.Contains(Quest);

    // Not a DTO: only BeginQuestContest may create an attempt. The server
    // lends the same reference to the field and the instance host.
    public sealed class Attempt
    {
        internal Attempt(Operation op, Guid admission)
        {
            Owner = op.OwnerId;
            Character = op.CharacterId;
            Admission = admission;
        }

        public string Owner { get; }
        public string Character { get; }
        public Guid Id { get; } = Guid.NewGuid();
        internal Guid Admission { get; }
        private int phase; // 0 admitted, 1 ticket claimed, 2 won awaiting return, 3 terminal
        public bool Active => Volatile.Read(ref phase) != 3;
        public void Cancel() => Interlocked.Exchange(ref phase, 3);
        internal bool Claim(string owner, string character) => Owner == owner && Character == character &&
            Interlocked.CompareExchange(ref phase, 1, 0) == 0;
        internal Victory? Award() => Interlocked.CompareExchange(ref phase, 2, 1) == 1 ? new(this) : null;
        internal bool Consume() => Interlocked.CompareExchange(ref phase, 3, 2) == 2;
    }

    public sealed class Victory
    {
        internal Victory(Attempt attempt) => Attempt = attempt;
        public Attempt Attempt { get; }
    }
}

public sealed partial class RunService
{
    private readonly Dictionary<string, QuestContest.Attempt> contests = new(StringComparer.Ordinal);
    public bool QuestContestReady => questRules is {} rules && QuestContest.Ready(rules.Catalog);

    private bool ContestAdmission(SaveState state, Career c, bool returning, out Guid admission)
    {
        admission = default;
        // Entry follows Leave. A genuine return has already created a fresh
        // field visit on 135. A private battle also uses RunMode.Field.
        if (returning ? !FieldVisit(state, c) || state.Runs[c.ActiveRunId!].DungeonId != "field.135" :
            c.ActiveRunId != null) return false;
        if (c.TownLocation is not { TerritoryId: QuestContest.From } at ||
            !QuestContest.AtKeeper(new((float)at.X, (float)at.Y, (float)at.Z)) ||
            Level(c, c.SelectedJobId) < 30 ||
            c.ClientQuests is not {} log || log.Completed.Contains(QuestContest.Quest) ||
            !log.Completed.Contains(QuestContest.Prerequisite) ||
            log.Active.GetValueOrDefault(QuestContest.Quest) is not
                { Seq: 1, Contest: { Admission: var id, ReturnedAttempt: null } } ||
            id == Guid.Empty) return false;
        admission = id;
        return true;
    }

    /// <summary>Server-only. No client command, receipt string or result flag can issue a victory.</summary>
    public QuestContest.Attempt? BeginQuestContest(Operation operation, int territory, int npc, int instance)
    {
        if (operation == null || string.IsNullOrWhiteSpace(operation.OwnerId) ||
            string.IsNullOrWhiteSpace(operation.CharacterId) || !QuestContestReady ||
            (territory, npc, instance) != (QuestContest.From, QuestContest.Keeper, QuestContest.Marker)) return null;
        lock (contests)
        {
            var grant = store.Read(state => state.Careers.TryGetValue(operation.CharacterId, out var c) &&
                c.OwnerId == operation.OwnerId && ContestAdmission(state, c, false, out var id)
                ? new QuestContest.Progress(id) : null);
            if (grant is not { Admission: var admission }) return null;
            if (contests.TryGetValue(operation.CharacterId, out var earlier) && earlier.Active)
            {
                if (earlier.Admission == admission) return null;
                earlier.Cancel();
            }
            return contests[operation.CharacterId] = new QuestContest.Attempt(operation, admission);
        }
    }

    /// <summary>Called after the host has actually returned the character to the launch territory.</summary>
    public QuestOutcome ReturnQuestContest(Operation operation, QuestContest.Victory? victory, int territory)
    {
        const int quest = QuestContest.Quest;
        QuestOutcome Deny() => Refuse("battle-result", quest, "contest-return-required");
        if (victory?.Attempt is not {} attempt || operation.OwnerId != attempt.Owner ||
            operation.CharacterId != attempt.Character || territory != QuestContest.From || !QuestContestReady)
            return Deny();
        lock (contests)
        {
            if (!ReferenceEquals(contests.GetValueOrDefault(attempt.Character), attempt) || !attempt.Consume())
                return Deny();
            contests.Remove(attempt.Character);
            return store.Mutate(operation, new { kind = "quest-contest-return", operation.CharacterId, territory, attempt.Id }, state =>
            {
                var c = Own(state, operation);
                if (!QuestContestReady || !ContestAdmission(state, c, true, out var admission) || admission != attempt.Admission)
                    return Deny();
                var p = c.ClientQuests!.Active[quest];
                p.Contest = new(admission, attempt.Id);
                QuestRules.Advance(QRules().Catalog.Find(quest)!, p);
                var entry = QuestRules.View(quest, p);
                return new QuestOutcome("battle-result", quest, true, null, entry, false, false, null, [], entry.Slot);
            });
        }
    }
}
