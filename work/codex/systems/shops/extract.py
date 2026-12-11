"""Export TC shop rows; generated data stays under this package's out directory."""
from pathlib import Path
import json
import sys
import struct

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/"tools/story"))
import _msq_schema as exd

def shop_items(native, schema, fields):
    fixed, cols, pages, _ = exd.named_columns(native, "GilShopItem", schema)
    selected = [(n,k,o) for n,k,o,_ in cols if n in fields]
    assert len(selected)==len(fields)
    result={}
    for page in pages:
        path=native/f"GilShopItem_{page}_tc.exd"
        if not path.exists():path=native/f"GilShopItem_{page}.exd"
        data=path.read_bytes()
        size=struct.unpack_from(">I",data,8)[0]
        for row,offset in struct.iter_unpack(">II",data[32:32+size]):
            length,count=struct.unpack_from(">IH",data,offset)
            assert length >= count*(fixed+2) and offset+6+length <= len(data)
            values=[]
            for i in range(count):
                base=offset+6+i*(fixed+2)
                sub={"sub":struct.unpack_from(">H",data,base)[0]}
                for n,k,o in selected:sub[n]=struct.unpack_from(exd.FORMATS[k],data,base+2+o)[0]
                values.append(sub)
            result[row]=values
    return result


def main():
    out=HERE/"out"
    out.mkdir(exist_ok=True)
    native=ROOT.parent/"FINAL FANTASY XIV TC/素材提取/named_tables/exd"
    schemas=ROOT/"tools/territory/npcs/schemas_src"
    wanted={"GilShop":{"Name","Quest"},"GilShopItem":{"Item","QuestRequired[0]","QuestRequired[1]"},
            "SpecialShop":{"Column0"}}
    summary={}
    for name,fields in wanted.items():
        exd.MISSING_PAGES.clear()
        rows=shop_items(native,schemas/(name+".yml"),fields) if name=="GilShopItem" else exd.read(native,name,None if name=="SpecialShop" else schemas/(name+".yml"),want=fields)
        if exd.MISSING_PAGES or not rows:raise ValueError((name,exd.MISSING_PAGES))
        sample=[]
        for key,value in rows.items():
            if isinstance(value,list) and not value: continue
            first=value[0] if isinstance(value,list) else value
            if set(fields)-set(first):raise ValueError((name,set(fields)-set(first)))
            if key and any(first.values()) and (name!="SpecialShop" or first["Column0"]):
                sample.append({"id":key,"row":first})
            if len(sample)==2:break
        summary[name]={"rows":len(rows),"subrows":sum(len(v) for v in rows.values()) if name=="GilShopItem" else None,"sample":sample}
        (out/(name+".json")).write_text(json.dumps(rows,ensure_ascii=False),encoding="utf8")
    (out/"sample.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print({key:value["rows"] for key,value in summary.items()})

if __name__=="__main__":main()
