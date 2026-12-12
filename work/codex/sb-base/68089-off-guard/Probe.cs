// Inserted into the original 68089 probe inside the disposable replay tree.
int guardCalls=0;
void Guard(Func<QuestOutcome> implicitOff,Func<QuestOutcome> explicitOff)
{
    var path=Path.GetFullPath("synthetic.json");
    (long Revision,string Receipts) Snapshot(byte[] raw)
    {
        JsonElement Key(JsonElement root,string key)=>root.EnumerateObject()
            .Single(p=>String.Equals(p.Name,key,StringComparison.OrdinalIgnoreCase)).Value;
        using var envelope=JsonDocument.Parse(raw);
        using var payload=JsonDocument.Parse(Key(envelope.RootElement,"payload").GetString()!);
        return (Key(payload.RootElement,"revision").GetInt64(),Key(payload.RootElement,"receipts").GetRawText());
    }
    var before=File.ReadAllBytes(path);
    var stamp=File.GetLastWriteTimeUtc(path);
    var state=Snapshot(before);
    var files=Directory.GetFiles(Environment.CurrentDirectory).Order().ToArray();
    foreach(var call in new[]{implicitOff,explicitOff})
    {
        var rejected=call();
        Test(!rejected.Accepted && rejected.Reason=="off","guard must refuse");
        var after=File.ReadAllBytes(path);
        Test(Snapshot(after)==state,"disabled changed revision or receipts");
        Test(before.SequenceEqual(after) && File.GetLastWriteTimeUtc(path)==stamp,"disabled rewrote synthetic file");
        Test(files.SequenceEqual(Directory.GetFiles(Environment.CurrentDirectory).Order()),"disabled created files");
        guardCalls++;
    }
    // The original positive path must still accept this same operation ID.
}
