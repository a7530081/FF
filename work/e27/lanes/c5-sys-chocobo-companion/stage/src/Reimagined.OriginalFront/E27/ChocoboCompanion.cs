using System.Text.Json;
using System.Text.Json.Nodes;

namespace Reimagined.OriginalFront.E27;

/// <summary>
/// E27 lane c5-sys-chocobo-companion (work/e27/lanes/c5-sys-chocobo-companion/STATUS.md). Chocobo companion (搭檔) rules, default OFF.
/// Attach returns null unless OF_E27_CHOCOBO_COMPANION=1 at host start AND data/original-client/e27-sys-chocobo-companion/companion-rules.json
/// exists, and Program.cs keeps a null field. Inert until the hooks in HOOKS.md are added.
///
/// What it does when on: it answers the EXISTING item-use message for the summon item (Item 4868 基沙爾野菜, ItemAction 309 Type 851, MEASURED)
/// before the generic ItemUse, which today refuses it with "no-item-action". The rule decision (unlock quest, duty, recruited party, duration
/// stacking) is computed and logged, but the answer is ALWAYS a refusal while <see cref="SpawnWired"/> is false: the packets that show a summoned
/// companion (spawn, owner binding, timer, party row) are not in our packet docs (OPEN), so no 基沙爾野菜 is ever consumed for a bird that cannot
/// appear. The front turns the refusal into ACS 700 {0, 2, item, 0, 0, seq} as for every refused item (bridge_front.py r_item_result).
/// Nothing here was run in the client.
/// </summary>
public sealed class ChocoboCompanion
{
    public const string Switch = "OF_E27_CHOCOBO_COMPANION";
    public const string RelativeData = "data/original-client/e27-sys-chocobo-companion/companion-rules.json";
    public const string SpawnOpen = "e27-chocobo-spawn-open";

    /// <summary>False until a live session measures the companion spawn packets (STATUS.md OPEN-1). Flip only together with the spawn wiring.</summary>
    public static bool SpawnWired => false;

    public sealed record Command(int Row, string Name, int CommandId, int Order);

    public sealed record Rules(int SummonItem, string SummonName, int ItemActionType, int UnlockQuest, string UnlockQuestName,
        double BaseSeconds, double CapFactor, IReadOnlyList<Command> Commands, IReadOnlyList<long> RankExp);

    public sealed record Decision(bool Accepted, string Reason, double Until);

    public Rules R { get; }
    /// <summary>Companion out until this host time (0 = not out). Only changed by Commit, never by ItemUse while SpawnWired is false.</summary>
    public double Until { get; private set; }
    /// <summary>Current BuddyAction row (stance / follow). Null = not out or never commanded; the stance right after a summon is OPEN.</summary>
    public int? CommandRow { get; private set; }
    public int Refused { get; private set; }

    public ChocoboCompanion(Rules rules) => R = rules;

    public static bool On => Environment.GetEnvironmentVariable(Switch) == "1";

    public static Rules Load(string path)
    {
        var d = JsonNode.Parse(File.ReadAllText(path))!;
        var s = d["summonItem"]!; var dur = d["duration"]!; var q = d["unlockQuest"]!;
        var cmds = d["commands"]!.AsArray().Select(c => new Command((int)c!["row"]!, (string)c["name"]!, (int)c["commandId"]!, (int)c["order"]!)).ToList();
        var ranks = d["rankExp"]!.AsArray().Select(x => (long)x!).ToList();
        return new Rules((int)s["item"]!, (string)s["name"]!, (int)s["itemActionType"]!, (int)q["quest"]!, (string)q["name"]!,
            (double)dur["baseSeconds"]!, (double)dur["capFactor"]!, cmds, ranks);
    }

    /// <summary>Null unless OF_E27_CHOCOBO_COMPANION=1 and the data file exists. <paramref name="log"/> gets one start-up line.</summary>
    public static ChocoboCompanion? Attach(string projectRoot, Action<string>? log = null)
    {
        if (!On) return null;
        var path = Path.Combine(projectRoot, RelativeData);
        if (!File.Exists(path)) { log?.Invoke($"E27 CHOCOBO companion NOT attached: {RelativeData} missing"); return null; }
        var c = new ChocoboCompanion(Load(path));
        log?.Invoke($"E27 CHOCOBO companion attached ({Switch}=1): item {c.R.SummonItem} {c.R.SummonName}, {c.R.Commands.Count} BuddyAction rows, spawn wired={SpawnWired}; code only, never run live");
        return c;
    }

    /// <summary>Pure rule decision for one use of the summon item. Order of checks: unlock, duty, recruited party, then duration.
    /// Duration: until = min(now + cap*base, max(now, current until) + base) (INFERRED from the Item 4868 text, same shape as the front's food rule).</summary>
    public Decision Decide(double now, bool unlocked, bool inDuty, bool partyRecruited)
    {
        if (!unlocked) return new(false, "companion-locked", 0);
        if (inDuty) return new(false, "in-duty", 0);                       // INFERRED + owner decision D1
        if (partyRecruited) return new(false, "party-recruited", 0);       // owner decision D2 (conservative)
        var until = Math.Min(now + R.CapFactor * R.BaseSeconds, Math.Max(now, Until) + R.BaseSeconds);
        return new(true, "ok", until);
    }

    /// <summary>Apply an accepted decision (only for the future spawn wiring and the offline checks).</summary>
    public void Commit(Decision d) { if (d.Accepted) Until = d.Until; }

    public bool Out(double now) => Until > now;

    /// <summary>BuddyAction command by row. 離開 (the row whose CommandId is 901, MEASURED) ends the companion; any other row is stored as the
    /// current command. Refused when the companion is not out or the row is unknown. Whether 離開 keeps the remaining time is OPEN (here: cleared).</summary>
    public bool Apply(int row, double now)
    {
        var c = R.Commands.FirstOrDefault(x => x.Row == row);
        if (c is null || !Out(now)) return false;
        if (c.CommandId == 901) { Until = 0; CommandRow = null; return true; }
        CommandRow = row;
        return true;
    }

    /// <summary>BuddyRank Column0 for a rank row (INFERRED: exp to the next rank). Null outside the sheet.</summary>
    public long? ExpToNext(int rank) => rank >= 0 && rank < R.RankExp.Count ? R.RankExp[rank] : null;

    /// <summary>Hook for case "item-use" (HOOKS.md H3). Null = not the summon item, let the existing handlers run.
    /// Otherwise an item-result refusal (accepted=false) with the decision attached as e27Chocobo; never mutates state while SpawnWired is false.</summary>
    public object? ItemUse(JsonObject m, Func<IReadOnlyCollection<int>> completedQuests, bool inDuty, bool partyRecruited, double now)
    {
        var raw = (int?)m["item"] ?? 0;
        if (raw % 1000000 != R.SummonItem) return null;
        var seq = (long?)m["seq"] ?? 0;
        var hq = (bool?)m["hq"] ?? false;
        var d = Decide(now, completedQuests().Contains(R.UnlockQuest), inDuty, partyRecruited);
        var reason = d.Accepted ? (SpawnWired ? "ok" : SpawnOpen) : d.Reason;
        Refused++;
        Console.WriteLine($"TIMELINE item-use seq={seq} item={raw} E27 chocobo decision={d.Reason} wouldUntil={d.Until:F1} -> refused {reason}");
        return new { type = "item-result", seq, item = raw, hq, accepted = false, reason, e27Chocobo = new { decision = d.Reason, wouldSeconds = d.Accepted ? d.Until - now : 0 } };
    }

    /// <summary>Offline checks over the loaded rules (harness only).</summary>
    public static List<string> SelfCheck(Rules r)
    {
        var fail = new List<string>();
        void Ok(bool c, string what) { if (!c) fail.Add(what); }
        Ok(r.SummonItem == 4868 && r.SummonName == "基沙爾野菜", "summon item row/name");
        Ok(r.ItemActionType == 851, "ItemAction type 851");
        Ok(r.UnlockQuest == 66698 && r.UnlockQuestName == "可靠的搭檔", "unlock quest row/name");
        Ok(r.BaseSeconds == 1800 && r.CapFactor == 2, "duration 30 min, cap x2");
        Ok(r.Commands.Count == 6 && r.Commands.Any(c => c.CommandId == 901 && c.Name == "離開"), "BuddyAction rows");
        Ok(r.RankExp.Count == 21, "BuddyRank rows");
        var c = new ChocoboCompanion(r);
        Ok(c.Decide(0, false, false, false).Reason == "companion-locked", "locked first");
        Ok(c.Decide(0, true, true, false).Reason == "in-duty", "duty refused");
        Ok(c.Decide(0, true, false, true).Reason == "party-recruited", "recruited party refused");
        var d1 = c.Decide(100, true, false, false); Ok(d1.Accepted && d1.Until == 1900, "first summon 30 min"); c.Commit(d1);
        var d2 = c.Decide(200, true, false, false); Ok(d2.Until == 3700, "second use stacks to cap now+60 min"); c.Commit(d2);
        var d3 = c.Decide(300, true, false, false); Ok(d3.Until == 3900, "third use stays at now+60 min"); c.Commit(d3);
        var follow = r.Commands.First(x => x.CommandId == 902).Row;
        Ok(c.Apply(follow, 400) && c.CommandRow == follow, "follow command while out");
        Ok(!c.Apply(999, 400), "unknown row refused");
        var leave = r.Commands.First(x => x.CommandId == 901).Row;
        Ok(c.Apply(leave, 500) && !c.Out(500) && c.CommandRow is null, "離開 dismisses");
        Ok(!c.Apply(follow, 600), "command refused when not out");
        Ok(c.ExpToNext(0) == r.RankExp[0] && c.ExpToNext(21) is null, "rank lookup");
        // messages are parsed JSON lines in the host (Program.cs), so the checks parse too
        var before = c.Until;
        var res = c.ItemUse(JsonNode.Parse("""{"type":"item-use","seq":5,"item":4868,"hq":false}""")!.AsObject(), () => new[] { 66698 }, false, false, 1000);
        var j = JsonSerializer.SerializeToNode(res)!;
        Ok((bool)j["accepted"]! == false && (string)j["reason"]! == SpawnOpen && c.Until == before, "item use refused with spawn-open, no state change");
        Ok(c.ItemUse(JsonNode.Parse("""{"type":"item-use","seq":6,"item":4551}""")!.AsObject(), () => [], false, false, 1000) is null, "other items pass through");
        return fail;
    }
}
