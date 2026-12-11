"""Inspect metadata and declared dependencies of native PAP, SKLB and MTRL.

This module validates structure and payload bounds. It does not evaluate Havok
animation curves or reproduce shaders.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct

def c_string(data: bytes, offset: int, end: int) -> str:
    if not 0<=offset<end<=len(data):
        raise ValueError("String offset outside declared section")
    stop=data.find(b"\0",offset,end)
    if stop<0:raise ValueError("Unterminated string in declared section")
    return data[offset:stop].decode("utf-8")

def material(data: bytes) -> dict:
    if len(data)<16:raise ValueError("Truncated material header")
    version,total,data_size,string_size,shader_offset,textures,uvs,colors,additional=struct.unpack_from("<IHHHHBBBB",data)
    if version not in (0x01030000,0x01020000) or total!=len(data):
        raise ValueError("Unsupported material version or file size")
    strings=16+4*(textures+uvs+colors)
    end=strings+string_size
    if end+additional+data_size+12>len(data):raise ValueError("Material sections exceed file")
    texture_paths=[]
    for i in range(textures):
        offset,flags=struct.unpack_from("<HH",data,16+i*4)
        texture_paths.append({"path":c_string(data,strings+offset,end),"flags":flags})
    header=end+additional+data_size
    shader_values,shader_keys,constants,samplers,flags=struct.unpack_from("<HHHHI",data,header)
    return {"format":"mtrl","version":version,"textures":texture_paths,"shader":c_string(data,strings+shader_offset,end),"color_data_bytes":data_size,"additional_data_bytes":additional,"shader_keys":shader_keys,"constants":constants,"samplers":samplers,"shader_value_bytes":shader_values,"flags":flags}

def animation(data: bytes) -> dict:
    if len(data)<26 or data[:4]!=b"pap ":raise ValueError("Invalid PAP header")
    version,count,model_id,model_type,variant,info,havok,tmb=struct.unpack_from("<IhHBBiii",data,4)
    if count<0 or not 26<=info<=havok<=tmb<=len(data) or info+count*40>havok:
        raise ValueError("PAP count or section bounds invalid")
    animations=[]
    for i in range(count):
        start=info+i*40
        name=data[start:start+32].split(b"\0",1)[0].decode("utf-8")
        kind,havok_index,face=struct.unpack_from("<Hhi",data,start+32)
        animations.append({"name":name,"type":kind,"havok_index":havok_index,"face":bool(face)})
    timeline_offsets=[]
    cursor=tmb
    while True:
        cursor=data.find(b"TMLB",cursor)
        if cursor<0:break
        timeline_offsets.append(cursor);cursor+=4
    return {"format":"pap","version":version,"model_id":model_id,"model_type":model_type,"variant":variant,"animations":animations,"havok_offset":havok,"havok_bytes":tmb-havok,"havok_sha256":hashlib.sha256(data[havok:tmb]).hexdigest(),"tmb_offset":tmb,"timeline_magic_offsets":timeline_offsets,"scope":"Animation metadata and contained Havok payload, curves not decoded"}

def skeleton(data: bytes) -> dict:
    if len(data)<16 or data[:4]!=b"blks":raise ValueError("Invalid SKLB header")
    version=struct.unpack_from("<I",data,4)[0]
    if version==0x31323030:
        _,havok=struct.unpack_from("<HH",data,8)
    elif version in (0x31333030,0x31333031):
        _,havok=struct.unpack_from("<II",data,8)
    else:raise ValueError(f"Unsupported SKLB version {version:08x}")
    if not 16<=havok<len(data):raise ValueError("Invalid Havok payload offset")
    payload=data[havok:]
    markers=[name for name in ("hkRootLevelContainer","hkaAnimationContainer","hkaSkeleton","parentIndices","referencePose") if name.encode() in payload]
    return {"format":"sklb","version":version,"havok_offset":havok,"havok_bytes":len(payload),"havok_sha256":hashlib.sha256(payload).hexdigest(),"havok_type_markers":markers,"scope":"Container and declared Havok types, bone hierarchy not decoded"}

def collision(data: bytes) -> dict:
    if len(data)<64:raise ValueError("Truncated PCB mesh")
    entry,version,expected_children,expected_polygons=struct.unpack_from("<4I",data)
    if entry!=0 or version!=1:raise ValueError("Unsupported PCB mesh header")
    visited=set()
    stack=[16]
    polygons=0
    vertices=0
    bounds=[]
    while stack:
        start=stack.pop()
        if start in visited or start<16 or start+48>len(data):
            raise ValueError("PCB tree cycle or invalid node offset")
        visited.add(start)
        _,_,child1,child2,*rest=struct.unpack_from("<IIii6f4H",data,start)
        box=rest[:6]
        compressed,faces,full,_=rest[6:]
        if not all(math.isfinite(x) for x in box) or any(box[i]>box[i+3] for i in range(3)):
            raise ValueError("Invalid PCB node bounds")
        payload=start+48
        polygon_start=payload+full*12+compressed*6
        if polygon_start+faces*12>len(data):raise ValueError("PCB node payload outside file")
        count=compressed+full
        for i in range(faces):
            indices=struct.unpack_from("<3B",data,polygon_start+i*12)
            if any(index>=count for index in indices):
                raise ValueError("PCB polygon references missing vertex")
        for i in range(full):
            point=struct.unpack_from("<3f",data,payload+i*12)
            if not all(math.isfinite(x) for x in point):raise ValueError("Non-finite PCB vertex")
        polygons+=faces;vertices+=count;bounds.append(box)
        for child in (child1,child2):
            if child:stack.append(start+child)
    if len(visited)-1!=expected_children or polygons!=expected_polygons:
        raise ValueError("PCB tree totals disagree with file header")
    return {"format":"pcb","nodes":len(visited),"vertices":vertices,"polygons":polygons,"bounds":bounds[0],"scope":"Full collision tree and vertex-index bounds validated; physics integration still required"}

def inspect(data: bytes) -> dict:
    if data[:4]==b"pap ":result=animation(data)
    elif data[:4]==b"blks":result=skeleton(data)
    elif len(data)>=8 and data[:8]==b"\0\0\0\0\1\0\0\0":result=collision(data)
    else:result=material(data)
    return {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),**result}
def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    report={"source":str(args.input),**inspect(args.input.read_bytes())}
    text=json.dumps(report,ensure_ascii=False,indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(text,encoding="utf-8")
    else:print(text)
if __name__=="__main__":main()

