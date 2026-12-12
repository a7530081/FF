using System.Text.Json;
using S=Reimagined.Runs.StoryDuty;
using P=Reimagined.Runs.PhysicalDuty;
using L=Reimagined.Runs.RecordedLayout69985;

var options=new JsonSerializerOptions(JsonSerializerDefaults.Web);
var all=JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("entries.json"),options)!;
var layout=JsonSerializer.Deserialize<L.Layout>(File.ReadAllBytes("layout.json"),options)!;
var active=new S.Active("host","player",69985,30,80);
var t=new S.Ticket(active,2,786,81,978);
var guide=new L.Guide(854520,0,1900790);
var a=new L.Activation(t,layout,7,true,true,true,true);
var e=new L.Arrival(t,t,layout,guide,7,978,true,true,true,true,true,true,null);
int checks=0,wrong=0,levels=0,missing=0,legacyRejected=0,mixed=0;
void Check(bool ok,string tag)
{
    checks++;
    if(!ok) throw new InvalidOperationException(tag);
}
void No(L.Activation x,L.Arrival y)
{
    Check(!L.MatchesHistory(active,2,x,y,true),"unexpected match "+wrong);
    wrong++;
}
Check(!L.MatchesHistory(active,2,a,e),"disabled");
Check(L.MatchesHistory(active,2,a,e,true) && L.MatchesHistory(active,2,a,e,true),"history");
Check(!L.MatchesHistory(null,2,a,e,true) && !L.MatchesHistory(active,4,a,e,true),"stage");
No(null,e);
No(a,null);
No(a with {Object=null},e);
No(a,e with {Object=null});
No(a,e with {Selection=null});
No(a with {Ticket=null},e);
No(a,e with {Registered=null});
No(a,e with {Entered=null});
No(a with {Observation=0},e with {ActivationObservation=0});
No(a with {Observation=-1},e with {ActivationObservation=-1});
No(a,e with {ActivationObservation=6});
No(a,e with {ActualTerritory=956});
No(a,e with {ActualTerritory=995});
foreach(bool? v in new bool?[]{false,null})
{
    No(a with {HostVerified=v},e);
    No(a with {EnabledAtInteraction=v},e);
    No(a with {LayerActive=v},e);
    No(a with {Visible=v},e);
    No(a,e with {HostVerified=v});
    No(a,e with {InReach=v});
    No(a,e with {Interacted=v});
    No(a,e with {Selected=v});
    No(a,e with {Accepted=v});
    No(a,e with {EnteredConfirmed=v});
}
foreach(var other in new[]{layout with {Territory=978},layout with {LayerSet=257034},layout with {Layer=262571},
    layout with {Kind=8},layout with {InstanceId=8957150},layout with {EObj=2012229},layout with {EObj=2012230},
    layout with {Path="planevent.lgb"},layout with {Sha256=""},layout with {X=0},layout with {Y=0},
    layout with {Z=0},layout with {X=float.NaN},layout with {X=float.BitIncrement(layout.X)}})
{
    No(a with {Object=other},e);
    No(a,e with {Object=other});
    No(a with {Object=other},e with {Object=other});
}
foreach(var other in new[]{guide with {Handler=854521},guide with {ArraySlot=1},guide with {GuideId=1900791}})
    No(a,e with {Selection=other});
foreach(var x in new[]{t with {Cfc=790},t with {Content=20077},t with {Zone=995},t with {Stage=4},
    t with {Session=active with {Actor="someone"}},t with {Session=active with {Owner="other"}},
    t with {Session=active with {Attempt=31}},t with {Session=active with {Instance=81}},
    t with {Session=active with {Quest=69986}}})
{
    No(a with {Ticket=x},e);
    No(a,e with {Registered=x});
    No(a,e with {Entered=x});
    No(a with {Ticket=x},e with {Registered=x,Entered=x});
}
foreach(var invalid in new[]{active with {Actor=" "},active with {Owner=""},active with {Attempt=0},
                              active with {Instance=0},active with {Quest=69986}})
{
    var x=t with {Session=invalid};
    Check(!L.MatchesHistory(invalid,2,a with {Ticket=x},e with {Registered=x,Entered=x},true),"bad session");
}

// A positive result in the independent Level path must never fill the LGB record.
foreach(var r in all)
{
    var s=active with {Quest=r.Quest};
    var ticket=new S.Ticket(s,r.Stage,r.Cfc,r.Content,r.Zone);
    var legacy=new P.Entry(ticket,ticket,r.Obj,true,true,true,true,r.Zone);
    Check(P.Admitted(s,r.Stage,legacy,true)==r.Located,"old Level regression");
    if(r.Located) levels++; else missing++;
    No(a,e with {LevelEvidence=r.Obj});
    mixed++;
}
var original=all.Single(r=>r.Quest==69985 && r.Stage==2 && r.Located).Obj;
var unplaced=all.Single(r=>!r.Located).Obj;
Check(original.Level==8957150 && original.EObj==2012229 && unplaced.EObj==2012742 && unplaced.Level==0,"fixture");
var win=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",17,true,true,false);
foreach(var mistaken in new[]{unplaced,unplaced with {Zone=956},original with {EObj=2012742},
    original with {Level=9062515},unplaced with {Zone=956,Level=9062515},
    unplaced with {Zone=956,Level=8957150},unplaced with {Zone=956,Level=263336}})
{
    var legacy=new P.Entry(t,t,mistaken,true,true,true,true,978);
    Check(!P.Admitted(active,2,legacy,true) && !P.SameVictory(active,2,legacy,win,true),"LGB is not a Level");
    No(a,e with {LevelEvidence=mistaken});
    legacyRejected++;
}
Check(levels==75 && missing==1 && mixed==76 && legacyRejected==7,"old entries");
Console.WriteLine(JsonSerializer.Serialize(new{checks,wrong,levels,missing,mixed,legacyRejected,matched=1}));
record Case(int Quest,int Stage,int Cfc,int Content,int Zone,P.Entrance Obj,bool Located);
