using System.Text.Json;

namespace Reimagined.OriginalFront.E27;

/// <summary>
/// E27 c5-sys-blue-mage lane (work/e27/lanes/c5-sys-blue-mage/STATUS.md). Default OFF and inert: nothing in the host constructs this class
/// (no hook is required by this lane); <see cref="Attach"/> returns null unless OF_E27_BLUE_MAGE=1.
///
/// Rules (the one rule set for Blue Mage learning; replaces Codex work/codex/systems/solo-round2/bluemage/rules.patch, which is not applied):
///  - TC HowToPage 2502 (MEASURED): a Blue Mage learns a spell by SEEING a monster use a learnable action in battle and then DEFEATING it, with
///    some chance. Here: <see cref="Witness"/> records (spawn, spell) only for job 36 and only for an approved (BNpcName, enemy Action) pair;
///    <see cref="Defeated"/> resolves every witnessed spell of that spawn once (no reroll for the same spawn), calling the caller's roll.
///  - HowToPage 2504 (MEASURED): at most 24 active spells. <see cref="Equip"/> accepts only learned catalogue spells, distinct, at most 24.
///  - Spell catalogue = data/original-client/e27-sys-blue-mage/spells.json (124 AozAction rows, Action.ClassJob 36, MEASURED).
///  - Approved enemy pairs = data/original-client/e27-sys-blue-mage/pairs.json, EMPTY: no local sheet links an enemy action to a spell, and
///    114 of the 124 spell names are shared with other Action rows (e.g. 4星噸 11384 with 3130, 3131, 35121, 35122), so a name match is not
///    evidence. Until a pair is measured, nothing can be learned (content stays closed).
///  - The chance is NOT in local data (HowToPage 2502 「一定機率」, 2505 sync bonus with no number): the caller supplies the roll; OPEN.
/// Learned spells map to Action.UnlockLink bits (102..461, PlayerSetup 0x363, docs/original-client-travel-packets.md:140) through
/// <see cref="UnlockLinks"/>; whether the client spellbook shows a spell from that bit alone is OPEN (not measured). Nothing here was run in the client.
/// </summary>
public sealed class BlueMageBook
{
    public const string Switch = "OF_E27_BLUE_MAGE";
    public const int BlueMageJob = 36;          // TC ClassJob 36 青魔道士 BLU, IsLimitedJob (MEASURED)
    public const int ActiveLimit = 24;          // HowToPage 2504 (MEASURED)
    public const int UnlockBits = 92 * 8;       // PlayerSetup 0x363, 92 B (travel-packets.md:140; zone_c.py:155-160)

    public sealed record Spell(uint Action, int Number, string Name, int UnlockLink);

    private readonly Dictionary<uint, Spell> spells;
    private readonly Dictionary<(uint BNpcName, uint EnemyAction), uint> pairs;
    private readonly HashSet<(ulong Spawn, uint Spell)> witnessed = [];
    private readonly HashSet<(ulong Spawn, uint Spell)> resolved = [];
    private readonly SortedSet<uint> known = [];
    private uint[] active = [];

    public BlueMageBook(IEnumerable<Spell> catalogue, IEnumerable<KeyValuePair<(uint BNpcName, uint EnemyAction), uint>> approvedPairs)
    {
        spells = [];
        var links = new HashSet<int>();
        foreach (var s in catalogue)
        {
            if (s.Action == 0 || !spells.TryAdd(s.Action, s)) throw new ArgumentException($"bad or duplicate spell action {s.Action}");
            if (s.UnlockLink <= 0 || s.UnlockLink >= UnlockBits || !links.Add(s.UnlockLink)) throw new ArgumentException($"bad unlock link {s.UnlockLink}");
        }
        pairs = [];
        foreach (var (k, v) in approvedPairs)
        {
            if (!spells.ContainsKey(v)) throw new ArgumentException($"pair {k} -> {v}: not a catalogue spell");
            pairs.Add(k, v);
        }
    }

    public static bool On => Environment.GetEnvironmentVariable(Switch) == "1";

    /// <summary>Null unless OF_E27_BLUE_MAGE=1. Reads spells.json and pairs.json from <paramref name="dataDir"/>.</summary>
    public static BlueMageBook? Attach(string dataDir, Action<string>? log = null)
    {
        if (!On) return null;
        var book = Load(dataDir);
        log?.Invoke($"E27 blue mage: {book.spells.Count} spells, {book.pairs.Count} approved enemy pairs ({Switch}=1)");
        return book;
    }

    public static BlueMageBook Load(string dataDir)
    {
        using var sd = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dataDir, "spells.json")));
        var cat = sd.RootElement.GetProperty("spells").EnumerateArray().Select(e => new Spell(
            e.GetProperty("action").GetUInt32(), e.GetProperty("number").GetInt32(), e.GetProperty("name").GetString() ?? "",
            e.GetProperty("unlockLink").GetInt32())).ToList();
        using var pd = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dataDir, "pairs.json")));
        var pr = pd.RootElement.GetProperty("pairs").EnumerateArray().Select(e => new KeyValuePair<(uint, uint), uint>(
            (e.GetProperty("bnpcName").GetUInt32(), e.GetProperty("enemyAction").GetUInt32()), e.GetProperty("spell").GetUInt32())).ToList();
        return new BlueMageBook(cat, pr);
    }

    public int SpellCount => spells.Count;
    public int PairCount => pairs.Count;
    public IReadOnlyCollection<uint> Known => known;
    public IReadOnlyList<uint> Active => active;

    /// <summary>The enemy spawn <paramref name="spawn"/> (BNpcName <paramref name="bnpcName"/>) used <paramref name="enemyAction"/> while a job
    /// <paramref name="job"/> character was in the battle. Returns the spell recorded, or null (wrong job, unapproved pair).</summary>
    public uint? Witness(ulong spawn, int job, uint bnpcName, uint enemyAction)
    {
        if (job != BlueMageJob || !pairs.TryGetValue((bnpcName, enemyAction), out var spell)) return null;
        witnessed.Add((spawn, spell));
        return spell;
    }

    /// <summary>The spawn died. <paramref name="eligible"/> = the character counts for this kill (attribution rule OPEN; caller decides).
    /// Each witnessed, unresolved, unknown spell of this spawn is resolved once with <paramref name="roll"/>; returns the newly learned spells.</summary>
    public IReadOnlyList<uint> Defeated(ulong spawn, int job, bool eligible, Func<uint, bool> roll)
    {
        var learned = new List<uint>();
        if (job != BlueMageJob || !eligible) return learned;
        foreach (var key in witnessed.Where(w => w.Spawn == spawn).OrderBy(w => w.Spell).ToList())
        {
            if (!resolved.Add(key) || known.Contains(key.Spell)) continue;
            if (roll(key.Spell)) { known.Add(key.Spell); learned.Add(key.Spell); }
        }
        witnessed.RemoveWhere(w => w.Spawn == spawn);
        return learned;
    }

    /// <summary>Restore learned spells from a save (the save field does not exist yet: STATUS.md 先留). Unknown ids are refused.</summary>
    public void Restore(IEnumerable<uint> learned)
    {
        var list = learned.ToList();
        if (list.Any(a => !spells.ContainsKey(a))) throw new ArgumentException("restore: not a catalogue spell");
        known.UnionWith(list);
    }

    /// <summary>Set the active spells (HowToPage 2504: up to 24). Throws on duplicates, unlearned or non-catalogue ids, or more than 24.</summary>
    public void Equip(IReadOnlyList<uint> set)
    {
        if (set.Count > ActiveLimit || set.Distinct().Count() != set.Count || set.Any(a => !spells.ContainsKey(a) || !known.Contains(a)))
            throw new ArgumentException("invalid active spell set");
        active = [.. set];
    }

    /// <summary>The Action.UnlockLink bits of the learned spells, for the existing PlayerSetup 0x363 writer (zone_c.py unlock_links).</summary>
    public IReadOnlyList<int> UnlockLinks() => known.Select(a => spells[a].UnlockLink).OrderBy(x => x).ToList();

    /// <summary>Offline replay of the rules with a SYNTHETIC pair (BNpcName 3047 奧爾特羅斯, enemy Action 3130 -> spell 11384 4星噸; the enemy
    /// action is one of four same-name rows and is NOT a verified source). Returns failures (empty = pass). Used by the lane harness only.</summary>
    public static List<string> Replay(string dataDir)
    {
        var fail = new List<string>();
        void Check(bool ok, string what) { if (!ok) fail.Add(what); }
        var real = Load(dataDir);
        Check(real.SpellCount == 124, $"catalogue has 124 spells (got {real.SpellCount})");
        Check(real.PairCount == 0, "shipped pairs.json is empty");
        Check(real.Witness(1, BlueMageJob, 3047, 3130) is null, "no learning without an approved pair");
        using var sd = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dataDir, "spells.json")));
        var cat = sd.RootElement.GetProperty("spells").EnumerateArray().Select(e => new Spell(
            e.GetProperty("action").GetUInt32(), e.GetProperty("number").GetInt32(), e.GetProperty("name").GetString() ?? "",
            e.GetProperty("unlockLink").GetInt32())).ToList();
        var s = new BlueMageBook(cat, [new(((uint)3047, (uint)3130), 11384u)]);   // SYNTHETIC fixture
        var rolls = 0;
        bool Yes(uint _) { rolls++; return true; }
        bool No(uint _) { rolls++; return false; }
        Check(s.Witness(10, 35, 3047, 3130) is null, "wrong job does not witness");
        Check(s.Witness(10, BlueMageJob, 3047, 3131) is null, "same-name unapproved enemy action does not witness");
        Check(s.Witness(10, BlueMageJob, 3047, 3130) == 11384u, "approved pair witnesses 11384");
        Check(s.Defeated(11, BlueMageJob, true, Yes).Count == 0 && rolls == 0, "another spawn's death learns nothing, no roll");
        Check(s.Defeated(10, BlueMageJob, false, Yes).Count == 0 && rolls == 0, "ineligible kill learns nothing, no roll");
        Check(s.Witness(12, BlueMageJob, 3047, 3130) == 11384u, "witness spawn 12");
        Check(s.Defeated(12, BlueMageJob, true, No).Count == 0 && rolls == 1, "failed roll learns nothing");
        Check(s.Defeated(12, BlueMageJob, true, Yes).Count == 0 && rolls == 1, "same spawn is not rerolled");
        Check(s.Witness(13, BlueMageJob, 3047, 3130) == 11384u && s.Defeated(13, BlueMageJob, true, Yes).SequenceEqual([11384u]) && rolls == 2, "learned on spawn 13");
        Check(s.Witness(14, BlueMageJob, 3047, 3130) == 11384u && s.Defeated(14, BlueMageJob, true, Yes).Count == 0 && rolls == 2, "known spell is not rolled again");
        Check(s.UnlockLinks().SequenceEqual([103]), "11384 -> UnlockLink 103");
        s.Equip([11384u]);
        Check(s.Active.SequenceEqual([11384u]), "equip learned spell");
        Check(Throws(() => s.Equip([11384u, 11384u])), "duplicate refused");
        Check(Throws(() => s.Equip([11383u])), "unlearned refused");
        Check(Throws(() => s.Restore([99999u])), "non-catalogue restore refused");
        s.Restore(cat.Select(c => c.Action).Take(30));
        Check(!Throws(() => s.Equip(cat.Select(c => c.Action).Take(24).ToList())), "24 active accepted");
        Check(Throws(() => s.Equip(cat.Select(c => c.Action).Take(25).ToList())), "25 active refused");
        Check(Throws(() => _ = new BlueMageBook(cat, [new(((uint)1, (uint)2), 3130u)])), "pair to an enemy (non-catalogue) action refused");
        return fail;
    }

    private static bool Throws(Action a) { try { a(); return false; } catch (ArgumentException) { return true; } }
}
