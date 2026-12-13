using System.Text.Json;
using System.Text.Json.Nodes;

namespace Reimagined.OriginalFront.E27;

/// <summary>
/// E27 wire-repair-materia offline checks of <see cref="RepairMateriaHost"/> with an in-memory writer. All item ids, fees and gil are FAKE
/// shape values (not game data). Run() returns the failures (empty = pass). The accepted answer is compared with <see cref="Golden"/>, the same
/// text the Python replay test (work/original-client-run/e27_repair_materia_test.py) feeds to the front.
/// </summary>
public static class RepairMateriaChecks
{
    public const string Golden = "{\"type\":\"e27-repair-result\",\"ctx\":268435458,\"key\":\"k1\",\"mode\":\"npc\",\"accepted\":true,\"reason\":null," +
        "\"changed\":[{\"c\":1000,\"s\":0,\"item\":999001,\"qty\":1,\"hq\":false,\"cond\":30000,\"primary\":false}," +
        "{\"c\":2000,\"s\":0,\"item\":1,\"qty\":450,\"hq\":false,\"cond\":30000,\"primary\":false}],\"equippedChanged\":false,\"gil\":450}";

    private sealed class Store
    {
        public readonly Dictionary<(int, int), RepairSlot> Slots = new();
        public long Gil;
        public int Commits;
        public RepairView View() => new(Slots.Values.ToList(), Gil);
        public RepairCommitResult Write(RepairCommit c)
        {
            Commits++;
            foreach (var r in c.Repaired)
                if (!Slots.TryGetValue((r.Container, r.Slot), out var cur) || cur.ItemId != r.ItemId) return new(false, "stale", [], Gil);
            if (c.GilCost > Gil) return new(false, "no-gil", [], Gil);
            Gil -= c.GilCost;
            var changed = new List<RepairSlot>();
            foreach (var r in c.Repaired) { Slots[(r.Container, r.Slot)] = r; changed.Add(r); }
            changed.Add(new RepairSlot(RepairMateriaHost.GilContainer, 0, RepairMateriaHost.GilItem, (int)Gil, false, RepairMateriaHost.ConditionFull));
            return new(true, null, changed, Gil);
        }
    }

    private static Store Fresh()
    {
        var s = new Store { Gil = 500 };
        s.Slots[(1000, 0)] = new RepairSlot(1000, 0, 999001, 1, false, 12000);
        s.Slots[(1000, 3)] = new RepairSlot(1000, 3, 999002, 1, false, 30000);
        s.Slots[(2001, 0)] = new RepairSlot(2001, 0, 999003, 5, false, 30000);
        return s;
    }

    private static JsonObject Msg(string json) => JsonNode.Parse(json)!.AsObject();
    private static string J(object? o) => JsonSerializer.Serialize(o);
    private static string? Reason(object? o) => o is null ? "<null>" : (string?)JsonNode.Parse(J(o))!["reason"];

    public static List<string> Run()
    {
        var fail = new List<string>();
        void Check(bool ok, string what) { if (!ok) fail.Add(what); }
        var log = new List<string>();
        const string npc = "{\"type\":\"e27-repair-npc\",\"handler\":720915,\"target\":4294967297}";
        const string req = "{\"type\":\"e27-repair\",\"ctx\":268435458,\"key\":\"k1\",\"mode\":\"npc\",\"targets\":[{\"c\":1000,\"s\":0,\"item\":999001}]}";

        Check(!RepairMateriaHost.On(_ => null) && !RepairMateriaHost.On(_ => "true") && RepairMateriaHost.On(_ => "1"), "switch default off, literal 1 only");
        Check(RepairMateriaHost.RepairNpcHandler == (0x0B << 16 | 19), "720915 = CustomTalk type 0x0B row 19");

        // defaults: no NPC talked, no quote, no writer -> refused, nothing written
        var s = Fresh();
        var h = new RepairMateriaHost(s.View, log.Add);
        Check(Reason(h.Handle(Msg(req))) == "no-repair-npc", "repair before any repair-NPC talk refused");
        h = new RepairMateriaHost(s.View, log.Add);
        Check(h.Handle(Msg("{\"type\":\"e27-repair-npc\",\"handler\":2031627,\"target\":1}")) is null && h.NpcTarget is null, "non-repair handler ignored");
        Check(h.Handle(Msg(npc)) is null && h.NpcTarget == 4294967297, "repair NPC talk recorded");
        Check(Reason(h.Handle(Msg(req))) == "fee-open", "no verified quote -> fee-open");
        h = new RepairMateriaHost(s.View, log.Add) { NpcQuote = _ => 50 };
        h.Handle(Msg(npc));
        Check(Reason(h.Handle(Msg(req))) == "commit-open", "no writer -> commit-open");
        Check(s.Gil == 500 && s.Slots[(1000, 0)].Condition == 12000 && s.Commits == 0, "refusals change nothing");

        // every refusal reason with a writer attached
        string R(string body, Action<RepairMateriaHost>? setup = null)
        {
            var st = Fresh();
            var hh = new RepairMateriaHost(st.View, log.Add) { NpcQuote = _ => 50, Commit = st.Write };
            setup?.Invoke(hh);
            hh.Handle(Msg(npc));
            var r = Reason(hh.Handle(Msg(body)));
            if (st.Commits != 0 || st.Gil != 500) fail.Add("refusal wrote state: " + body);
            return r ?? "";
        }
        const string p = "{\"type\":\"e27-repair\",\"ctx\":1,\"key\":\"x\",";
        Check(R(p + "\"mode\":\"self\",\"targets\":[{\"c\":1000,\"s\":0}]}") == "self-repair-open", "self repair open");
        Check(R(p + "\"mode\":\"npc\",\"targets\":[{\"c\":1000,\"s\":3,\"item\":999002}]}") == "not-needed", "full condition -> not-needed");
        Check(R(p + "\"mode\":\"npc\",\"targets\":[{\"c\":1000,\"s\":0,\"item\":5}]}") == "item-mismatch", "item identity re-checked");
        Check(R(p + "\"mode\":\"npc\",\"targets\":[{\"c\":1000,\"s\":7}]}") == "item-mismatch", "empty slot refused");
        Check(R(p + "\"mode\":\"npc\",\"targets\":[{\"c\":2001,\"s\":0}]}") == "container-not-repairable", "crystals not repairable");
        Check(R(p + "\"mode\":\"npc\",\"targets\":[]}") == "no-target", "no target");
        Check(R(p + "\"mode\":\"npc\",\"targets\":[{\"c\":1000,\"s\":0},{\"c\":1000,\"s\":0}]}") == "duplicate-target", "duplicate target");
        Check(R(p + "\"mode\":\"npc\",\"targets\":[{\"c\":1000,\"s\":0}]}", hh => hh.NpcQuote = _ => 501) == "no-gil", "fee above gil -> no-gil");
        Check(R(p + "\"mode\":\"npc\",\"targets\":[{\"c\":1000,\"s\":0}]}", hh => hh.NpcQuote = _ => null) == "fee-open", "null quote -> fee-open");
        Check(R("{\"type\":\"e27-meld\",\"ctx\":1,\"key\":\"m\"}") == "materia-open", "meld always refused");

        // accepted NPC repair, then a resend of the same key (refused already-applied: no stale absolute values are resent)
        s = Fresh();
        h = new RepairMateriaHost(s.View, log.Add) { NpcQuote = _ => 50, Commit = s.Write };
        h.Handle(Msg(npc));
        var a = J(h.Handle(Msg(req)));
        Check(a == Golden, "accepted answer equals Golden: " + a);
        Check(s.Gil == 450 && s.Slots[(1000, 0)].Condition == 30000 && s.Commits == 1, "one commit, gil charged once");
        Check(Reason(h.Handle(Msg(req))) == "already-applied" && s.Commits == 1 && s.Gil == 450, "resend: refused already-applied, not applied twice");

        // a refused key may succeed later (refusals are not cached); key-less requests are refused
        s = Fresh();
        h = new RepairMateriaHost(s.View, log.Add) { NpcQuote = _ => 50, Commit = s.Write };
        Check(Reason(h.Handle(Msg(req))) == "no-repair-npc", "refused before the NPC talk");
        h.Handle(Msg(npc));
        Check(J(h.Handle(Msg(req))) == Golden && s.Commits == 1, "same key succeeds once the condition changed");
        Check(Reason(h.Handle(Msg("{\"type\":\"e27-repair\",\"mode\":\"npc\",\"targets\":[{\"c\":1000,\"s\":0}]}"))) == "no-request-key", "no key and no ctx refused");

        // a throwing view or writer is a refusal, never an exception out of Handle
        s = Fresh();
        h = new RepairMateriaHost(() => throw new InvalidOperationException("view"), log.Add) { NpcQuote = _ => 50, Commit = s.Write };
        h.Handle(Msg(npc));
        Check(Reason(h.Handle(Msg(req))) == "view-failed" && s.Commits == 0, "view exception -> view-failed");
        h = new RepairMateriaHost(s.View, log.Add) { NpcQuote = _ => 50, Commit = _ => throw new InvalidOperationException("commit") };
        h.Handle(Msg(npc));
        Check(Reason(h.Handle(Msg(req))) == "commit-failed" && s.Gil == 500, "commit exception -> commit-failed");
        return fail;
    }
}
