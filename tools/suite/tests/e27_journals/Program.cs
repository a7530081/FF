using System.Text.Json.Nodes;
using Reimagined.OriginalFront.E27;

// Usage: dotnet Reimagined.JournalChecks.dll <repo-root>
// Offline rules only. Never follow paths supplied by a catalog or a register.
if (args.Length != 1 || string.IsNullOrWhiteSpace(args[0]))
{
    Console.Error.WriteLine("usage: Reimagined.JournalChecks <repo-root>");
    return 2;
}

var data = Path.Combine(Path.GetFullPath(args[0]), "data", "original-client");
JsonNode Read(string lane, string file) =>
    JsonNode.Parse(File.ReadAllText(Path.Combine(data, lane, file))) ?? throw new InvalidDataException(file);
void Require(bool ok, string message)
{
    if (!ok) throw new InvalidDataException(message);
}

// Process-local switches may be inherited from a developer shell. Exercise defaults and restore both.
var oldLeves = Environment.GetEnvironmentVariable(LeveJournal.Switch);
var oldFates = Environment.GetEnvironmentVariable(FateSession.Switch);
try
{
    Environment.SetEnvironmentVariable(LeveJournal.Switch, null);
    Environment.SetEnvironmentVariable(FateSession.Switch, null);
    var leves = Read("e27-sys-leves", "register.json");
    var fates = Read("e27-sys-fates", "register.json");
    Require(!LeveJournal.SwitchOn() && (string?)leves["switch"] == LeveJournal.Switch &&
        (bool?)leves["enabled"] == false && leves["capabilities"]!.AsArray().Count == 0, "Leves must be inert");
    Require(!FateSession.On && (string?)fates["switch"] == FateSession.Switch &&
        (bool?)fates["enabled"] == false && fates["openFates"]!.AsArray().Count == 0, "FATEs must be inert");

    var journal = Read("e27-sys-leves", "leve-journal.json");
    var catalog = LeveJournal.Catalog.Parse(journal);
    Require(journal["leves"]!.AsArray().Count == catalog.Rows.Count, "Duplicate leve IDs");
    var errors = LeveJournal.SelfCheck(catalog);
    Console.WriteLine($"LeveJournal.SelfCheck rows={catalog.Rows.Count} cap={catalog.AcceptedCap} failures={errors.Count}");
    var fateErrors = FateSession.SelfCheck();
    Console.WriteLine($"FateSession.SelfCheck failures={fateErrors.Count}");
    errors.AddRange(fateErrors);
    foreach (var failure in errors) Console.Error.WriteLine(failure);
    if (errors.Count != 0) return 1;
    Require(Environment.GetEnvironmentVariable(FateSession.Switch) is null, "SelfCheck did not restore the FATE switch");

    var rows = Read("e27-sys-fates", "fates-2x.json")["fates"]!.AsArray();
    Require(rows.Count == 151 && rows.Select(x => (int)x!["fateId"]!).Distinct().Count() == rows.Count,
        "Unexpected FATE count or duplicate IDs");
    Environment.SetEnvironmentVariable(FateSession.Switch, "1");
    foreach (var row in rows)
    {
        // Give the probe a valid goal and duration so neither can hide a missing closed gate.
        var entry = new FateSession.Entry((int)row!["fateId"]!, (string)row["name"]!, (bool)row["open"]!, 1, 60);
        Require(!entry.Open && FateSession.TryStart(entry, 1, 0, out var reason) is null && reason == "fate-closed",
            $"FATE {entry.FateId} must remain closed");
    }

    // Test disabling on a running session and on an earned, unclaimed settlement.
    var dummy = new FateSession.Entry(1, "offline", true, 1, 60);
    var session = FateSession.TryStart(dummy, 1, 0, out var refusal) ?? throw new InvalidDataException(refusal);
    Environment.SetEnvironmentVariable(FateSession.Switch, null);
    Require(!session.Credit(1, 1, 1, false, 1) && session.Progress == 0, "Disabled credit accepted");
    Environment.SetEnvironmentVariable(FateSession.Switch, "1");
    Require(session.Credit(1, 1, 1, false, 1), "Refused credit consumed the event");
    Environment.SetEnvironmentVariable(FateSession.Switch, null);
    Require(session.Settle(1) is null, "Disabled settlement accepted");
    Environment.SetEnvironmentVariable(FateSession.Switch, "1");
    Require(session.Settle(1) is { Contribution: 1 } && session.Settle(1) is null, "Expected exactly one settlement");
    Console.WriteLine($"FATE closed rows={rows.Count}, credit and settlement switch checks passed");

    // The mutation never leaves memory.
    journal["limits"]!["acceptedCap"] = 17;
    Require(LeveJournal.SelfCheck(LeveJournal.Catalog.Parse(journal)).Count > 0, "Leve cap mutant escaped");
    Console.WriteLine("Leve cap mutant rejected");
    return 0;
}
catch (Exception ex)
{
    Console.Error.WriteLine($"Journal checks failed: {ex.Message}");
    return 1;
}
finally
{
    Environment.SetEnvironmentVariable(LeveJournal.Switch, oldLeves);
    Environment.SetEnvironmentVariable(FateSession.Switch, oldFates);
}
