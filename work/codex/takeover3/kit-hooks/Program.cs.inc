using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

if (args.Length != 2) throw new ArgumentException("Expected repo root and dedicated scratch directory.");
string jobs = Path.Combine(Path.GetFullPath(args[0]), "data", "jobs");
string scratch = Path.Combine(Path.GetFullPath(args[1]), "whm-negative-" + Guid.NewGuid().ToString("N"));
var source = Path.Combine(jobs, "e28-kits", "WHM");
var mutations = Path.Combine(scratch, "e28-kits", "WHM");
Directory.CreateDirectory(mutations);
static void Check(bool ok, string msg) { if (!ok) throw new InvalidDataException(msg); }
static string Snapshot(SkillCatalog c) => JsonSerializer.Serialize(new
{
    c.Abilities, allowed = c.Job("WHM").AllowedSkillIds, c.Kits["WHM"].Resources, c.Kits["WHM"].Spec,
    tables = c.LevelValueTables.Where(k => k.Key.Job == "WHM").Select(k => new { k.Key.Ability, k.Value }).ToList()
});
foreach (var variable in new[] { "OF_E28_KITS", "OF_E28_KIT_WAR", "OF_E28_BLM_KIT", "OF_E28_WHM_KIT",
                                 "OF_MRD_CLASS_SPEC", "OF_THM_SPEC_OVERLAY", "OF_ROLE_ACTIONS" })
    Environment.SetEnvironmentVariable(variable, null);
var catalog = JobData.LoadManifest(jobs);
Check(!catalog.Abilities.Any(a => a.Id is "whm.glare4" or "war.fell_cleave" or "mnk.elixir_field"), "unexpected default activation");
Check(catalog.Kits["BLM"].Spec?.Rule?.Contains("e28-kit-BLM") != true, "BLM loaded by default");
var before = Snapshot(catalog);
var originalSpec = catalog.Kits["WHM"].Spec!;
var originalEntries = originalSpec.Brackets.SelectMany(b => b.Lists()).SelectMany(t => t.Item2)
    .Select(e => (Entry: e, Before: e.Parsed)).ToList();
Check(originalEntries.Count > 0, "empty baseline");
void Fail(string label, Action<JsonNode,JsonNode> change, string reason)
{
    var data = JsonNode.Parse(File.ReadAllText(Path.Combine(source, "abilities.json")))!;
    var spec = JsonNode.Parse(File.ReadAllText(Path.Combine(source, "spec-rotations.json")))!;
    change(data, spec);
    File.WriteAllText(Path.Combine(mutations, "abilities.json"), data.ToJsonString());
    File.WriteAllText(Path.Combine(mutations, "spec-rotations.json"), spec.ToJsonString());
    try
    {
        E28WhmKit.Apply(catalog, scratch);
        throw new Exception("accepted " + label);
    }
    catch (JobDataException ex) { Check(ex.Message.Contains(reason), ex.Message); }
    Check(before == Snapshot(catalog), "partial write after " + label);
    Check(ReferenceEquals(catalog.Kits["WHM"].Spec, originalSpec) &&
          originalEntries.All(p => ReferenceEquals(p.Entry.Parsed, p.Before)), "mutated parsed conditions: " + label);
    Console.WriteLine("PASS no partial write: " + label);
}
Fail("unknown replacement", (f,s) => f["replaceAbilities"]![0]!["id"] = "whm.invalid", "whm-replace");
Fail("unknown binding", (f,s) => f["levelValues"]![0]!["abilityId"] = "whm.invalid", "whm-binding");
Fail("invalid level", (f,s) => f["levelValues"]![0]!["byLevel"]!["bad"] = 3, "whm-level");
Fail("bad range", (f,s) => s["overlayRange"]![1] = 99, "whm-range");
Fail("broken bracket", (f,s) => s["brackets"]![0]!["fromLevel"] = 31, "whm-bracket");
Fail("invalid catalog", (f,s) => f["abilities"]![0]!["minPermanentLevel"] = 0, "whm-catalog");
Fail("late spec rejection", (f,s) => s["brackets"]![0]!["st"]![0]!["do"] = "whm.no_action", "E-spec-ability");
Check(E28WhmKit.Apply(catalog, jobs), "WHM missing");
Check(catalog.Abilities.Any(a => a.Id == "whm.glare4") && catalog.Kits["WHM"].Resources.Any(r => r.Id == "sacredSight")
      && catalog.Kits["WHM"].Spec!.For(100) != null, "WHM incomplete");
var applied = Snapshot(catalog);
try { E28WhmKit.Apply(catalog, jobs); throw new Exception("duplicate WHM"); }
catch (JobDataException ex) { Check(ex.Message.Contains("whm-dup") && applied == Snapshot(catalog), "WHM duplicate mutation"); }
Check(E28BlmKit.Apply(catalog, jobs), "BLM missing");
catalog.Validate();
Console.WriteLine("PASS WHM duplicate unchanged + WHM/BLM explicit load");
Environment.SetEnvironmentVariable("OF_E28_KIT_WAR", "1");
Environment.SetEnvironmentVariable("OF_E28_KITS", "MNK");
var both = JobData.LoadManifest(jobs);
Check(both.Abilities.Any(a => a.Id == "war.fell_cleave") && both.Abilities.Any(a => a.Id == "mnk.elixir_field"), "WAR/MNK not loaded");
Check(E28BlmKit.Apply(both, jobs) && E28WhmKit.Apply(both, jobs), "combined overlay failed");
both.Validate();
Console.WriteLine("PASS all four together, no host or save data used");
