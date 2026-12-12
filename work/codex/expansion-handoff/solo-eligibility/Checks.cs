using Reimagined.Runs;
using System.Text.Json;

var fixtures = JsonSerializer.Deserialize<Fixture[]>(File.ReadAllBytes(args.Single()),
    new JsonSerializerOptions {PropertyNameCaseInsensitive=true})!;
int accepted=0, rejected=0;
void Refuse(List<DutySlot>? value)
{
    if (value is not null) throw new InvalidDataException("unexpected registration");
    rejected++;
}
foreach (var f in fixtures)
{
    var raw = File.ReadAllBytes(f.Path);
    foreach (var id in Enumerable.Range(1,42))
    {
        Refuse(NativeSoloRegistration.Plan(f.Cfc,raw,id,f.Level));
        Refuse(NativeSoloRegistration.Plan(f.Cfc,raw,id,f.Level-1,true));
        foreach(var level in new[]{f.Level, f.Level+1})
        {
            var result = NativeSoloRegistration.Plan(f.Cfc,raw,id,level,true);
            if (!f.Expected.TryGetValue(id,out var role)) { Refuse(result); continue; }
            if (result is not [{Party:0, Slot:0, Player:true}] || result[0].Role!=role)
                throw new InvalidDataException($"incorrect role {f.Cfc}/{id}");
            accepted++;
        }
    }
    foreach(var id in new[]{0,43,-1}) Refuse(NativeSoloRegistration.Plan(f.Cfc,raw,id,100,true));
    Refuse(NativeSoloRegistration.Plan(f.Cfc,[],19,100,true));
    Refuse(NativeSoloRegistration.Plan(0,raw,19,100,true));
}
Console.WriteLine(JsonSerializer.Serialize(new {duties=fixtures.Length, jobs=42, accepted, rejected}));
record Fixture(int Cfc,int Level,string Path,Dictionary<int,string> Expected);
