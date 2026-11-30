import json

P = r"D:\DeepSeekWorkPlace\projects\wordnote\data\tmp\roots.json"
with open(P, encoding="utf-8") as f:
    d = json.load(f)

print("顶层 keys:", list(d.keys())[:10])
meta = d.get("meta") or {}
print("meta:", {k: meta.get(k) for k in list(meta)[:8]})
entries = d.get("entries") or []
print("entries:", len(entries))
if entries:
    print("前 2 条:")
    for e in entries[:2]:
        print(json.dumps(e, ensure_ascii=False, indent=2)[:900])
    types = {}
    for e in entries:
        types[e.get("type")] = types.get(e.get("type"), 0) + 1
    print("type 分布:", types)
    # 例词字段名
    if entries[0].get("examples"):
        print("example 字段:", list(entries[0]["examples"][0].keys()))
