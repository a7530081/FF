# print structure (keys, list lengths, first element) of project json files. usage: shape.py file...
import sys, json
def shape(v, d=0, mx=3):
    pad = '  ' * d
    if isinstance(v, dict):
        for k in list(v)[:25]:
            x = v[k]
            if isinstance(x, (dict, list)):
                print(f"{pad}{k}: {type(x).__name__}[{len(x)}]")
                if d < mx: shape(x, d + 1, mx)
            else: print(f"{pad}{k}: {str(x)[:160]}")
    elif isinstance(v, list) and v:
        x = v[0]
        if isinstance(x, (dict, list)): shape(x, d + 1, mx)
        else: print(f"{pad}[0]: {str(x)[:160]}")
for f in sys.argv[1:]:
    print('#####', f); shape(json.load(open(f, encoding='utf-8')))
