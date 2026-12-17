// Engineering checks for the 莫古利信箱 adaptation (改編, lane adapt-mail): ClientMail.cs, RunService.Mail.cs, MailHost.cs.
// Offline replay: replay.jsonl (deliveries and mail-op messages with expected results) runs through MailHost on a fresh save, then targeted checks
// (capacity, split, unique, bag full, persistence, store mailbox absorption). Reads the project's data files read-only; saves go under
// REIMAGINED_MAIL_TMP or the system temp folder. Nothing here ran in the original client: rules checks only, not client acceptance.
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = Environment.GetEnvironmentVariable("REIMAGINED_PROJECT") ?? FindUp("docs/MASTER-SPEC-V3.1.md");
var tmpRoot = Environment.GetEnvironmentVariable("REIMAGINED_MAIL_TMP") ?? Path.Combine(Path.GetTempPath(), "reimagined-adapt-mail");
Directory.CreateDirectory(tmpRoot);
var cat = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
var starters = StarterData.Load(project);
var storePath = Path.Combine(project, "data/original-client/store/catalogue.json");
var failed = 0; var total = 0;

void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
}
void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }

string FreshSave(string tag) { var d = Path.Combine(tmpRoot, tag + "-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d); return Path.Combine(d, "careers.json"); }
var seq = 0;
Operation Op(string _ = "") => new("op-" + ++seq, "owner", "character");
RunService NewService(string save, bool withStore = false)
{
    var s = new RunService(JobData.LoadManifest(Path.Combine(project, "data/jobs")), save);
    s.AttachItems(cat, starters, null);
    if (withStore) s.AttachStore(StoreCatalog.Load(storePath));
    return s;
}
RunService Fresh(string tag, string? save = null, bool withStore = false)
{
    var s = NewService(save ?? FreshSave(tag), withStore);
    s.CreateCharacter(Op(), "THM"); s.GetInventorySnapshot(Op());
    return s;
}
JsonElement J(object o) => JsonSerializer.SerializeToElement(o);
int BagCount(RunService s, int item) => s.GetInventorySnapshot(Op()).Slots.Where(x => x.Container is >= 0 and <= 3 && x.ItemId == item).Sum(x => x.Quantity);
MailDelivery D(string key, MailCategory c, (int, int, bool)[] items, long gil = 0, bool wait = false) => new("quest", key, c, items, gil, WaitForRequest: wait);
MailDelivery FromJson(JsonElement d)
{
    var c = d.GetProperty("category").GetString() switch { "system" => MailCategory.System, "friend" => MailCategory.Friend, _ => MailCategory.Reward };
    var items = d.GetProperty("items").EnumerateArray().Select(a => (a[0].GetInt32(), a[1].GetInt32(), a[2].GetBoolean())).ToArray();
    MailTextRef? subj = d.TryGetProperty("subject", out var sj) ? new MailTextRef(sj.GetProperty("sheet").GetString()!, sj.GetProperty("row").GetInt32(),
        sj.GetProperty("column").GetString()!, sj.GetProperty("text").GetString()!) : null;
    // the sender header follows the category: Addon 1809 for system letters, 1808 for reward letters (REVIEW fix M3)
    return new MailDelivery(d.GetProperty("source").GetString()!, d.GetProperty("key").GetString()!, c, items, d.GetProperty("gil").GetInt64(), "",
        c == MailCategory.System ? RunService.MailSystemHeader : RunService.MailRewardHeader, subj, null, d.TryGetProperty("wait", out var w) && w.GetBoolean());
}

// ------------------------------------------------------------------------------------------------------ replay
Check("replay_fixture_through_mail_host", () =>
{
    using var s = Fresh("replay");
    var host = new MailHost(s, Op, _ => { }, absorbStore: false, clock: () => 1_800_000_000);
    var lines = File.ReadAllLines(Path.Combine(AppContext.BaseDirectory, "replay.jsonl")).Where(l => l.Trim().Length > 0).ToList();
    True(lines.Count >= 15, "fixture lines");
    var dump = new JsonArray();
    foreach (var line in lines)
    {
        using var doc = JsonDocument.Parse(line); var e = doc.RootElement; var step = e.GetProperty("step").GetString();
        var r = e.TryGetProperty("deliver", out var dv) ? J(host.Deliver(FromJson(dv))) : J(host.Handle(JsonNode.Parse(e.GetProperty("msg").GetRawText())!.AsObject()));
        dump.Add(new JsonObject { ["step"] = step, ["result"] = JsonNode.Parse(r.GetRawText()) });
        var x = e.GetProperty("expect");
        Eq("mail-result", r.GetProperty("type").GetString(), step + " type");
        Eq(x.GetProperty("accepted").GetBoolean(), r.GetProperty("accepted").GetBoolean(), step + " accepted (" + r.GetProperty("reason") + ")");
        if (x.TryGetProperty("reason", out var why)) Eq(why.GetString(), r.GetProperty("reason").GetString(), step + " reason");
        if (x.TryGetProperty("logRows", out var lr))
            Eq(string.Join(",", lr.EnumerateArray().Select(v => v.GetInt32())), string.Join(",", r.GetProperty("logs").EnumerateArray().Select(v => v.GetProperty("row").GetInt32())), step + " logs");
        if (x.TryGetProperty("taken", out var tk)) Eq(tk.GetInt32(), r.GetProperty("taken").GetArrayLength(), step + " taken");
        if (x.TryGetProperty("gil", out var g)) Eq(g.GetInt64(), r.GetProperty("gil").GetInt64(), step + " gil");
        if (x.TryGetProperty("changedMin", out var cm)) True(r.GetProperty("changed").GetArrayLength() >= cm.GetInt32(), step + " changed slots");
        if (x.TryGetProperty("letters", out var lt)) Eq(lt.GetInt32(), r.GetProperty("letters").GetArrayLength(), step + " letters");
        if (x.TryGetProperty("status", out var st))
            foreach (var p in st.EnumerateObject()) Eq(p.Value.GetInt32(), r.GetProperty("status").GetProperty(p.Name).GetInt32(), step + " status." + p.Name);
    }
    Eq(3, BagCount(s, 5056), "bronze ingots in the bag after the replay");
    // REIMAGINED_MAIL_DUMP: write the rules' mail-result lines (the Python front test replays them: work/original-client-run/test_adapt_mail.py)
    if (Environment.GetEnvironmentVariable("REIMAGINED_MAIL_DUMP") is { Length: > 0 } dumpPath)
        File.WriteAllText(dumpPath, dump.ToJsonString(new JsonSerializerOptions { WriteIndented = false, Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping }) + "\n");
});

// ------------------------------------------------------------------------------------------------------ rules
Check("reward_capacity_20_then_pending_with_3902_and_80_percent_3903", () =>
{
    using var s = Fresh("cap");
    MailOutcome last = null!;
    for (var i = 1; i <= 21; i++)
    {
        last = s.MailDeliver(Op(), D("cap/" + i, MailCategory.Reward, [(5106, 1, false)]), 1);
        if (i < 16) Eq(0, last.Logs.Count, "no warning before 16 (i=" + i + ")");
        if (i is >= 16 and <= 20) Eq(MailRules.LogNearlyFull, last.Logs.Single().Row, "80 % warning at " + i);
    }
    Eq(20, last.Status.Reward, "letters"); Eq(1, last.Status.Pending, "pending");
    Eq(MailRules.LogFull, last.Logs.Single().Row, "full");
    // taking and deleting one makes room; the request flows the pending letter
    var first = s.MailLetters(Op()).OrderBy(l => l.Id).First().Id;
    True(s.MailTake(Op(), first).Accepted, "take"); True(s.MailDelete(Op(), first).Accepted, "delete");
    var req = s.MailRequest(Op(), false, false, 2);
    Eq(20, req.Status.Reward, "after request"); Eq(0, req.Status.Pending, "pending after request");
});

Check("system_capacity_10", () =>
{
    using var s = Fresh("sys");
    MailOutcome last = null!;
    for (var i = 1; i <= 11; i++) last = s.MailDeliver(Op(), D("sys/" + i, MailCategory.System, [], gil: 1), 1);
    Eq(10, last.Status.System); Eq(1, last.Status.Pending);
});

Check("split_by_five_and_gil_on_first_letter_only", () =>
{
    using var s = Fresh("split");
    var r = s.MailDeliver(Op(), D("split/1", MailCategory.Reward, Enumerable.Range(0, 11).Select(_ => (5106, 1, false)).ToArray(), gil: 30), 1);
    Eq(3, r.Status.Reward);
    var ls = s.MailLetters(Op()).OrderBy(l => l.Id).ToList();
    Eq("5,5,1", string.Join(",", ls.Select(l => l.Items.Count))); Eq(30L, ls[0].Gil); Eq(0L, ls[1].Gil + ls[2].Gil);
    Eq("split/1#1,split/1#2,split/1#3", string.Join(",", ls.Select(l => l.SourceKey)));
});

Check("unique_item_already_owned_stays_with_678", () =>
{
    using var s = Fresh("unique");
    True(cat.Find(1475) is { Unique: true }, "1475 is unique in the TC Item sheet data");
    s.MailDeliver(Op(), D("u/1", MailCategory.Reward, [(1475, 1, false)]), 1);
    s.MailDeliver(Op(), D("u/2", MailCategory.Reward, [(1475, 1, false)]), 1);
    var a = s.MailTake(Op(), 0);
    Eq(1, a.Taken.Count); True(a.Logs.Any(l => l.Row == MailRules.LogUniqueOwned), "678");
    var left = s.MailLetters(Op()).Single(l => l.HasItemsLeft);
    Eq(1475, left.Items[0].ItemId);
    Eq(MailRules.LogItemsLeft, s.MailDelete(Op(), left.Id).Logs.Single().Row);
});

Check("bag_full_keeps_items_but_gil_is_taken", () =>
{
    using var s = Fresh("full");
    var fillers = cat.Rows.Values.Where(r => !r.IsEquipment && !r.Unique && r.Stack > 1 && r.Id > 19 && r.Id != 5106 && r.Id != StoreCatalog.Currency).Select(r => r.Id).Take(400).ToList();
    var n = 0;
    foreach (var id in fillers) { if (BagFree(s) == 0) break; if (s.GrantItem(Op(), id, 1).Result.Accepted) n++; }
    Eq(0, BagFree(s), "bag filled");
    s.MailDeliver(Op(), D("full/1", MailCategory.Reward, [(5106, 1, false)], gil: 77), 1);
    var t = s.MailTake(Op(), 0);
    Eq(0, t.Taken.Count); Eq(77L, t.GilTaken); True(t.Logs.Any(l => l.Row == MailRules.LogBagFull), "1473");
    True(s.MailLetters(Op()).Single().HasItemsLeft, "item stays in the letter");
});

int BagFree(RunService s) => 4 * InvContainers.BagSize - s.GetInventorySnapshot(Op()).Slots.Count(x => x.Container is >= 0 and <= 3 && x.ItemId != 0);

Check("letters_persist_across_a_restart", () =>
{
    var save = FreshSave("persist");
    using (var s = Fresh("persist", save))
    {
        s.MailDeliver(Op(), D("p/1", MailCategory.Reward, [(5056, 2, false)], gil: 5), 1);
        s.MailView(Op(), 1);
        s.MailDeliver(Op(), D("p/2", MailCategory.Reward, [(5106, 1, false)], wait: true), 1);
    }
    using var again = NewService(save);
    var ls = again.MailLetters(Op());
    Eq(1, ls.Count); True(ls[0].Read, "read flag kept"); Eq(5L, ls[0].Gil);
    Eq(1, again.MailPending(Op()).Count, "pending kept");
    Eq("duplicate", again.MailDeliver(Op(), D("p/1", MailCategory.Reward, [(5056, 2, false)]), 1).Reason, "keys kept");
});

Check("operation_receipts_replay_without_double_take", () =>
{
    using var s = Fresh("receipt");
    s.MailDeliver(Op(), D("r/1", MailCategory.Reward, [(5056, 4, false)]), 1);
    var same = new Operation("fixed-take", "owner", "character");
    var a = s.MailTake(same, 0); var b = s.MailTake(same, 0);
    Eq(1, a.Taken.Count); Eq(1, b.Taken.Count, "replayed receipt");
    Eq(4, BagCount(s, 5056), "taken once");
});

Check("host_missing_or_malformed_letter_id_never_means_all", () =>
{
    using var s = Fresh("no-implicit-all");
    var host = new MailHost(s, Op, _ => { }, clock: () => 7);
    True(s.MailDeliver(Op(), D("safe/1", MailCategory.Reward, [(5056, 1, false)], gil: 5), 1).Accepted);
    True(s.MailDeliver(Op(), D("safe/2", MailCategory.Reward, [(5106, 1, false)]), 2).Accepted);
    JsonElement Send(string op, string fields) =>
        J(host.Handle(JsonNode.Parse("{\"type\":\"mail-op\",\"op\":\"" + op + "\"" + fields + "}")!.AsObject()));
    void RefuseInvalid(string op)
    {
        var revision = s.Revision;
        foreach (var id in new[] { "", "null", "-1", "0.0", "\"0\"", "false", "[]", "{}", "9223372036854775808" })
        {
            var result = Send(op, id == "" ? "" : ",\"id\":" + id);
            True(!result.GetProperty("accepted").GetBoolean(), op + "/" + id);
            Eq("bad-letter-id", result.GetProperty("reason").GetString());
            Eq(0, result.GetProperty("changed").GetArrayLength());
        }
        Eq(revision, s.Revision, "invalid request must not issue a mutation");
    }
    RefuseInvalid("take");
    RefuseInvalid("view");
    Eq("bad-letter-id", Send("view", ",\"id\":0").GetProperty("reason").GetString());
    Eq("bad-take", Send("request", ",\"take\":\"true\"").GetProperty("reason").GetString());
    Eq("bad-context", Send("take", ",\"id\":0,\"ctx\":false").GetProperty("reason").GetString());
    True(s.MailLetters(Op()).All(l => !l.Read && l.HasItemsLeft));
    True(J(host.Handle(new JsonObject { ["op"] = "take", ["id"] = 1 })).GetProperty("accepted").GetBoolean());
    RefuseInvalid("delete");
    Eq(2, s.MailLetters(Op()).Count);
    True(Send("delete", ",\"id\":0").GetProperty("accepted").GetBoolean());
    Eq(2L, s.MailLetters(Op()).Single().Id);
    Eq(1, Send("take", ",\"id\":0").GetProperty("taken").GetArrayLength());
    Eq(1, BagCount(s, 5056));
    Eq(1, BagCount(s, 5106));
});

Check("mailbox_reads_are_scoped_to_the_receiving_character", () =>
{
    using var s = Fresh("owner-check");
    True(s.MailDeliver(Op(), D("scope/1", MailCategory.Reward, [(5056, 1, false)]), 1).Accepted);
    True(s.MailDeliver(Op(), D("scope/2", MailCategory.Reward, [(5106, 1, false)], wait: true), 1).Accepted);
    var wrong = new Operation("test-scope", "other", "character");
    foreach (Action read in new Action[] { () => s.MailList(wrong), () => s.MailLetters(wrong), () => s.MailPending(wrong) })
    {
        try { read(); throw new Exception("mailbox exposed to another owner"); }
        catch (RuleException e) { Eq("character-owner-mismatch", e.Code); }
    }
    Eq(1, s.MailList(Op()).Letters.Count);
    Eq(1, s.MailPending(Op()).Count);
});

Check("store_mailbox_becomes_pending_letters_with_1808_header", () =>
{
    if (!File.Exists(storePath)) { Console.WriteLine("  (store catalogue absent: skipped)"); return; }
    using var s = Fresh("store", withStore: true);
    var store = s.StoreCatalogue!;
    var p = store.Items.Values.Where(x => x.Price > 0).OrderBy(x => x.Price).ThenBy(x => x.ItemId).First();
    True(s.GrantItem(Op(), StoreCatalog.Currency, p.Price).Result.Accepted, "currency");
    var buy = s.StoreBuy(Op(), p.ItemId, 0, true);
    True(buy.Accepted && buy.Mailed, "mailed purchase: " + buy.Reason);
    var host = new MailHost(s, Op, _ => { }, absorbStore: true, clock: () => 5);
    var sync = J(host.Handle(new JsonObject { ["type"] = "mail-op", ["op"] = "sync" }));
    Eq(0, sync.GetProperty("status").GetProperty("pending").GetInt32(), "sync does not absorb");
    Eq(1, s.StoreSync(Op()).Mailbox.Count, "store list kept until the request (keeps the store's already-owned check)");
    var req = J(host.Handle(new JsonObject { ["type"] = "mail-op", ["op"] = "request", ["take"] = true }));
    True(req.GetProperty("accepted").GetBoolean(), "request"); Eq(p.ItemId, req.GetProperty("taken")[0].GetProperty("item").GetInt32());
    Eq(0, s.StoreSync(Op()).Mailbox.Count, "store list emptied by the request");
    var l = s.MailLetters(Op()).Single();
    Eq("store", l.Source); Eq(1808, l.SenderRef!.Row); Eq("", l.SenderName); Eq(0, l.Body.Count, "no invented body"); True(!l.HasItemsLeft, "taken");
});

Check("take_continues_after_a_full_bag_for_items_that_stack", () =>
{
    using var s = Fresh("stack");
    var fillers = cat.Rows.Values.Where(r => !r.IsEquipment && !r.Unique && r.Stack > 1 && r.Id > 19 && r.Id != 5106 && r.Id != StoreCatalog.Currency).Select(r => r.Id).Take(400).ToList();
    foreach (var id in fillers) { if (BagFree(s) == 0) break; s.GrantItem(Op(), id, 1); }
    Eq(0, BagFree(s), "bag filled");
    var stackable = s.GetInventorySnapshot(Op()).Slots.First(x => x.Container is >= 0 and <= 3 && x.ItemId != 0).ItemId;
    s.MailDeliver(Op(), D("st/1", MailCategory.Reward, [(5106, 1, false)]), 1);          // needs a free slot
    s.MailDeliver(Op(), D("st/2", MailCategory.Reward, [(stackable, 1, false)]), 1);     // stacks onto an existing slot
    var t = s.MailTake(Op(), 0);
    Eq(1, t.Taken.Count, "the stacking item is taken"); Eq(stackable, t.Taken[0].ItemId);
    Eq(1, t.Logs.Count(x => x.Row == MailRules.LogBagFull), "1473 once");
});

Check("companion_coffer_overflow_letter_has_header_and_duty_subject_only", () =>
{
    using var s = Fresh("companion");
    var host = new MailHost(s, Op, _ => { }, clock: () => 9);
    var duty = DutyCatalog.Load(Path.Combine(project, "data/original-client/duties")).Duties.Values.OrderBy(d => d.Cfc).First();   // name verbatim from the duty data (TC sheet)
    var r = J(host.CofferOverflow(duty.Cfc, duty.Name, duty.Cfc + "-1-0", 5056));
    True(r.GetProperty("accepted").GetBoolean(), "accepted");
    var l = s.MailLetters(Op()).Single();
    Eq("companion", l.Source); Eq("ContentFinderCondition", l.Subject!.Sheet); Eq(duty.Name, l.Subject.Text); Eq(0, l.Body.Count); Eq(1808, l.SenderRef!.Row);
    Eq(false, J(host.CofferOverflow(duty.Cfc, duty.Name, duty.Cfc + "-1-0", 5056)).GetProperty("accepted").GetBoolean(), "same coffer key once");
});

Console.WriteLine($"{total - failed}/{total} adapt-mail checks passed");
return failed == 0 ? 0 : 1;

static string FindUp(string relative)
{
    for (var d = new DirectoryInfo(Directory.GetCurrentDirectory()); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, relative))) return d.FullName;
    throw new Exception("project root not found from " + Directory.GetCurrentDirectory());
}
