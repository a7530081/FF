using System.Text.Json;
using R=Reimagined.Runs.JobItemObservation;
int checks=0,targets=0;
void Check(bool ok){if(!ok)throw new Exception("check "+checks);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
foreach(var r in cases.RootElement.EnumerateArray()){
    int Get(string k)=>r.GetProperty(k).GetInt32();
    int q=Get("q"),s=Get("seq"),z=Get("zone"),item=Get("item"),output=Get("output");
    foreach(var t in r.GetProperty("targets").EnumerateArray()){
        int id=t[0].GetInt32(),bit=t[1].GetInt32();
        int obj=bit==0?1:id,layout=bit==0?id:1;
        Check(!R.Matches(q,s,z,item,obj,layout,_=>false));
        Check(R.Matches(q,s,z,item,obj,layout,i=>i!=bit,true));
        Check(!R.Matches(q,s,z,item,layout,obj,_=>false,true));
        Check(!R.Matches(q,s,z+1,item,obj,layout,_=>false,true));
        Check(!R.Matches(q,s,z,output,obj,layout,_=>false,true));
        if(bit>0){
            Check(!R.Matches(q,s,z,item,obj,layout,_=>true,true));
            Check(!R.Matches(q,s,z,item,obj,layout,_=>null,true));
        }
        targets++;
    }
    Check(R.ObservedIncrease(q,s,output,0,1)==null);
    Check(R.ObservedIncrease(q,s,item,0,1,true)==null);
    Check(R.ObservedIncrease(q,s,output,1,1,true)==null);
    Check(R.ObservedIncrease(q,s,output,1,16,true)==null);
    Check(R.ObservedIncrease(q,s,output,1,3,true)==2);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,targets}));
