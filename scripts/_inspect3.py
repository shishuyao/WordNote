import json

P = r"D:\DeepSeekWorkPlace\projects\wordnote\data\tmp\roots_affixes.json"
with open(P, encoding="utf-8") as f:
    d = json.load(f)

print("meta:", d["meta"])
print("roots 前 3 条:")
for r in d["roots"][:3]:
    print(json.dumps(r, ensure_ascii=False)[:400])

# 字段统计
keys = {}
for it in d["roots"]:
    for k in it:
        keys[k] = keys.get(k, 0) + 1
print("roots 字段:", keys)

# 示例：act 相关
for r in d["roots"]:
    s = json.dumps(r, ensure_ascii=False)
    if '"act"' in s or "'act'" in s:
        print("act:", s[:300])
        break

# 每词根平均例词数
from collections import Counter
cnt = Counter()
for e in d["entries"]:
    for c in e.get("components") or []:
        m = (c.get("morpheme") or "").strip()
        if m:
            cnt[m] += 1
print("覆盖的 morpheme 数:", len(cnt))
print("例词最多的 8 个:", cnt.most_common(8))
