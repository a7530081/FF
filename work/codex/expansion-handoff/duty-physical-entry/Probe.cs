using System.Text.Json;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
var cases=JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("entries.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
int checks=0,accepted=0,missing=0,wrong=0,messages=0,unresolved=0,otherOptions=0,otherTargets=0;
var unique=new HashSet<(int,int)>();
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
foreach(var c in cases)
{
    var s=new S.Active("offline","10",c.Quest,200,8000+c.Cfc);
    var t=new S.Ticket(s,c.Stage,c.Cfc,c.Content,c.Zone);
    var obj=c.Obj;
    var e=new P.Entry(t,t,obj,true,true,true,true,c.Zone);
    var win=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",c.Slot,true,true,false);
    void No(P.Entry x)
    {
        Check(!P.Admitted(s,c.Stage,x,true) && !P.SameVictory(s,c.Stage,x,win,true),"unexpected entry "+c.Cfc);
        wrong++;
    }
    Check(!P.Admitted(s,c.Stage,e) && !P.SameVictory(s,c.Stage,e,win),"off");
    if(!c.Located)
    {
        No(e);
        No(e with {Object=obj with {Zone=978,Level=1}});
        missing++;
        continue;
    }
    Check(P.Admitted(s,c.Stage,e,true) && P.SameVictory(s,c.Stage,e,win,true),"entry "+c.Cfc);
    accepted++;
    var old=t with {Session=s with {Instance=s.Instance+1}};
    foreach(var v in new[]{e with {InReach=false},e with {Interacted=null},e with {Selected=false},e with {Accepted=null},
        e with {Entered=old},e with {Registered=old},e with {ActualZone=c.Zone+1},e with {Entered=t with {Content=c.Content+1}},
        e with {Registered=t with {Stage=c.Stage+1}},e with {Entered=t with {Session=s with {Attempt=201}}}})
        No(v);
    foreach(var v in new[]{obj with {Zone=obj.Zone+1},obj with {Level=obj.Level+1},obj with {EObj=obj.EObj+1},
        obj with {Handler=obj.Handler+1},obj with {Guide=obj.Guide+1},obj with {ArraySlot=(obj.ArraySlot??-1)+1}})
        No(e with {Object=v});
    foreach(var v in c.Other)
    {
        No(e with {Object=obj with {Guide=v.Guide,ArraySlot=v.ArraySlot}});
        var ticket=t with {Content=v.Content};
        No(e with {Object=obj with {Guide=v.Guide,ArraySlot=v.ArraySlot},Registered=ticket,Entered=ticket});
        otherOptions++;
    }
    foreach(var v in cases.Where(x=>x.Located && x.Cfc!=c.Cfc))
    {
        No(e with {Object=v.Obj});
        otherTargets++;
    }
    foreach(var v in new[]{win with {Listener=c.Slot+1},win with {Won=null},win with {Dispatched=false},
        win with {PriorFlag=true},win with {Reported=old},win with {Family="QUESTBATTLE"}})
        Check(!P.SameVictory(s,c.Stage,e,v,true),"unconfirmed victory");
    if(!unique.Add((c.Quest,c.Stage)))continue;
    var display=new P.Display(s.Owner,s.Actor,s.Attempt,s.Quest,c.Stage,
        c.Expected??new P.Open(4,"LogMessageContentOpen",20004,1),true);
    Check(P.MatchesDisplay(s,c.Stage,display)==null && !P.SameVictory(s,c.Stage,e,null,true),"no automatic victory");
    if(c.Expected==null)
    {
        Check(P.MatchesDisplay(s,c.Stage,display,true)==null,"no display");
        unresolved++;
        continue;
    }
    Check(P.MatchesDisplay(s,c.Stage,display,true)==true,"verified display");
    messages++;
    foreach(var v in new[]{display with {Actor="11"},display with {Attempt=201},display with {Seen=null},
        display with {Message=c.Expected with {Scene=c.Expected.Scene+1}},
        display with {Message=c.Expected with {Image=c.Expected.Image+1}},
        display with {Message=c.Expected with {Method="OpenDawnUI"}},
        display with {Message=c.Expected with {Content=c.Content+1}}})
        Check(P.MatchesDisplay(s,c.Stage,v,true)!=true,"bad display");
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,accepted,missing,wrong,otherTargets,otherOptions,messages,unresolved}));
record Case(int Quest,int Stage,int Cfc,int Content,int Zone,int Slot,P.Entrance Obj,Option[] Other,bool Located,P.Open? Expected);
record Option(int? ArraySlot,int Guide,int Content);
