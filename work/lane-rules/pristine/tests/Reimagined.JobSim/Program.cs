using Reimagined.Runs;

var project = args.Length > 1 ? Path.GetFullPath(args[1]) : Directory.GetCurrentDirectory();
return args.FirstOrDefault() switch
{
    // golden <project> [out] [dataDir]: dataDir defaults to <project>/data/jobs.
    "golden" => Golden.Run(args.Length > 3 ? Path.GetFullPath(args[3]) : Path.Combine(project, "data/jobs"),
        args.Length > 2 ? args[2] : Path.Combine(project, "work/engine_jobs/golden.txt")),
    "validate" => Validate(project),
    // rotation <project> [--update]: THM/BLM elemental rotation goldens and assertions (tests/Reimagined.JobSim/rotation-golden.txt).
    "rotation" => Rotation.Run(project, args.Contains("--update")),
    // roles <project> [--update]: healer/tank/outline rotation goldens and assertions (tests/Reimagined.JobSim/roles-golden.txt).
    "roles" => Roles.Run(project, args.Contains("--update")),
    // starters <project> [--update]: PGL/MNK, LNC/DRG, ROG/NIN, ACN/SMN/SCH goldens, recruitability and the autoRotation guard (starters-golden.txt).
    "starters" => Roles.Run(project, args.Contains("--update"), starters: true),
    // simulate <project> [out] [seconds]: data strategies against a dummy and a pack (evidence/jobs/strategy-sim.tsv).
    "simulate" => Simulator.Run(Path.Combine(project, "data/jobs"), args.Length > 2 ? args[2] : Path.Combine(project, "evidence/jobs/strategy-sim.tsv"),
        args.Length > 3 ? int.Parse(args[3]) : 120),
    _ => Usage()
};

static int Validate(string project)
{
    try
    {
        var catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        foreach (var job in catalog.Jobs) Console.WriteLine($"{job.Id}: pool {string.Join(",", job.DraftPoolIds ?? [])}");
        Console.WriteLine($"ok: {catalog.Jobs.Count} jobs, {catalog.LevelValueTables.Count} level tables");
        return 0;
    }
    catch (JobDataException error) { foreach (var e in error.Errors) Console.WriteLine(e); return 1; }
}
static int Usage() { Console.WriteLine("usage: golden <project> [out] [dataDir] | validate <project> | simulate <project> [out] [seconds] | rotation <project> [--update] | roles <project> [--update] | starters <project> [--update]"); return 2; }
