"""adapt-mail rules-side hooks H1-H5 of HOOKS.md, applied to a TREE ROOT given as argv[1] (a scratch copy, or the integrator's tree).
This lane ran it only against a scratch copy. Each anchor must occur exactly once; otherwise nothing is written for that hook."""
import sys
root = sys.argv[1]


def sub(path, anchor, line, before=False):
    s = open(path, encoding='utf-8', newline='').read()   # keep the file's own line endings
    eol = '\r\n' if '\r\n' in s else '\n'
    assert s.count(anchor) == 1, (path, anchor, s.count(anchor))
    i = s.index(anchor)
    ls = s.rfind('\n', 0, i) + 1
    ind = s[ls:i]
    if before:
        s = s[:ls] + ind + line + eol + s[ls:]
    else:
        le = s.index('\n', i) + 1
        s = s[:le] + ind + line + eol + s[le:]
    open(path, 'w', encoding='utf-8', newline='').write(s)


ST = root + '/src/Reimagined.Runs/State.cs'
sub(ST, 'public ClientStoreState? ClientStore { get; set; }', '[System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)] public ClientMailState? ClientMail { get; set; }   // adapt-mail HOOK')
P = root + '/src/Reimagined.OriginalFront/Program.cs'
sub(P, 'private StoreHost? storeHost;', 'private MailHost? mailHost;         // adapt-mail (work/e27/lanes/adapt-mail): 莫古利信箱 (改編), only with OF_ADAPT_MAIL=1')
sub(P, 'inventory = new InventoryHost(runs, Op, Say);', 'if (Environment.GetEnvironmentVariable("OF_ADAPT_MAIL") == "1") mailHost = new MailHost(runs, Op, Say, absorbStore: Environment.GetEnvironmentVariable("OF_ADAPT_MAIL_STORE") == "1");   // adapt-mail HOOK')
sub(P, 'case "store-sync" or "store-op":', 'case "mail-op": Emit(mailHost is not null ? mailHost.Handle(m) : new { type = "mail-result", ctx = (long?)m["ctx"] ?? 0, op = (string?)m["op"] ?? "", accepted = false, reason = "mail-disabled" }); break;   // adapt-mail HOOK', before=True)
sub(P, 'Console.WriteLine($"DUTY coffer item {item} -> inventory lane', 'if (!ok && reason == "bag-full" && mailHost is not null && Environment.GetEnvironmentVariable("OF_ADAPT_MAIL_COMPANION") == "1" && dutyHost?.Active is { } mailDs) Emit(mailHost.CofferOverflow(mailDs.Duty.Cfc, mailDs.Duty.Name, key + "@" + DateTimeOffset.UtcNow.ToUnixTimeMilliseconds(), item));   // adapt-mail HOOK (instance ids restart per session: the time keeps the persisted key unique)')
print('host hooks applied under', root)
