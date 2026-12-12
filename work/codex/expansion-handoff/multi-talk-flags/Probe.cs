using Reimagined.Runs;
using System.Text.Json;
using Sample = Reimagined.Runs.TalkPredicate.Sample;

int checks=0,missing=0,repeat=0,total=0;
void Expect(bool ok,string what)
{
    if(!ok) throw new InvalidDataException(what);
    checks++;
}
using var doc=JsonDocument.Parse(File.ReadAllBytes("evidence.json"));
foreach (var row in doc.RootElement.GetProperty("rows").EnumerateArray())
{
    int Num(string key) => row.GetProperty(key).GetInt32();
    string? Str(string key) => row.GetProperty(key).GetString();
    int id=Num("quest"),seq=Num("seq"),npc=Num("npc"),bit=Num("bit");
    bool limited=row.GetProperty("acceptChecksBit").GetBoolean();
    string field=Str("counter")!;
    string? effect=Str("effect");
    var p=new QuestProgress { Seq=seq };
    var clean=new Sample("player",2,id,seq,npc,field,0,bit,false,effect,effect==null?null:true);
    bool First(Sample? s,bool on=true)=>TalkPredicate.First("player",2,id,p,npc,s,on);
    Expect(!First(clean,false) && First(clean),"switch");
    foreach (var invalid in new Sample?[]{null,clean with { Owner="alternate" },clean with { Revision=1 },
        clean with { Quest=1 },clean with { Sequence=0 },clean with { Npc=42 },clean with { Field="UI8ZZ" },
        clean with { Bit=9 },clean with { Value=null },clean with { Value=true },clean with { Count=1 },
        clean with { Effect="not-present" },clean with { EffectResult=false }})
        Expect(!First(invalid),"bad pre-observation");
    foreach(int count in new[]{0,1,2,15})
    foreach(bool? flag in new bool?[]{null,false,true})
    foreach(bool? active in effect==null?new bool?[]{null}:new bool?[]{null,false,true})
    {
        p.Counters[field]=count;
        var s=clean with { Count=count,Value=flag,EffectResult=active };
        var before=JsonSerializer.Serialize(p);
        var r=TalkPredicate.Observe("player",2,id,p,npc,s,true);
        bool? expected;
        if(effect!=null && active==null) expected=null;
        else if(active==false || count>0) expected=false;
        else expected=!flag;
        Expect(r.Announce==expected && r.Accept==(limited?expected:true),"branch");
        Expect(First(s)==(expected==true),"should only count once");
        Expect(before==JsonSerializer.Serialize(p),"observation mutated state");
        total++;
    }
    p.Counters.Clear();
    p.Credited=[npc];
    Expect(!First(clean),"already counted");
    if(!limited)repeat++;
    if (row.GetProperty("mask").ValueKind==JsonValueKind.Null) missing++;
}
Expect(repeat==16 && missing==4,"coverage");
Console.WriteLine(JsonSerializer.Serialize(new {checks,combinations=total,repeat,missing}));
