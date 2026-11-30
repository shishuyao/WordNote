import json

P = r"D:\DeepSeekWorkPlace\projects\wordnote\data\tmp\roots_affixes.json"
with open(P, encoding="utf-8") as f:
    d = json.load(f)

print("type:", type(d).__name__)
if isinstance(d, dict):
    print("keys:", list(d.keys())[:12])
    for k in list(d.keys())[:3]:
        v = d[k]
        print(f"  {k}: {type(v).__name__}" + (f" len={len(v)}" if hasattr(v, "__len__") else ""))
    items = None
    for key in ("entries", "roots", "data", "items"):
        if key in d and isinstance(d[key], list):
            items = d[key]
            break
else:
    items = d
    print("len:", len(items))

if items:
    print("条目数:", len(items))
    print("第 1 条:")
    print(json.dumps(items[0], ensure_ascii=False, indent=2)[:1200])
    # 字段统计
    keys = {}
    for it in items:
        if isinstance(it, dict):
            for k in it:
                keys[k] = keys.get(k, 0) + 1
    print("字段出现次数:", keys)
