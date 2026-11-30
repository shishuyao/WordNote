"""词根接口冒烟测试（TestClient，免登录）。"""
import os
import sys

ROOT = r"D:\DeepSeekWorkPlace\projects\wordnote"
sys.path.insert(0, os.path.join(ROOT, "server"))
os.environ.setdefault("WORDNOTE_DATA", os.path.join(ROOT, "data"))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.security import current_user  # noqa: E402

app.dependency_overrides[current_user] = lambda: {"uid": 1, "u": "roots-test"}

with TestClient(app) as c:
    r = c.get("/api/roots")
    d = r.json()
    print("列表:", r.status_code, "count=", len(d["items"]), "letters=", list(d["letters"].items())[:5])
    first = d["items"][0]
    print("首条:", first["root"], first["kind"], first["gloss"], "words=", first["word_count"])

    r = c.get(f"/api/roots/{first['id']}")
    item = r.json()["item"]
    print("详情:", r.status_code, item["root"], "words=", len(item["words"]))
    for w in item["words"][:3]:
        print("   ", w["word"], "|", w["decomposition"], "|", w["meaning_zh"], "| phon=", w["phonetic"], "|", w["dict_meaning"][:30])

    # 搜索
    r = c.get("/api/roots", params={"q": "做"})
    print("搜 '做':", r.status_code, len(r.json()["items"]))

    # 新增词根 + 例词（用户后续自己加）
    r = c.post("/api/roots", json={"root": "zztest", "kind": "root", "gloss": "测试用", "note": "临时"})
    print("新增:", r.status_code, r.json()["item"]["root"])
    rid = r.json()["item"]["id"]
    r = c.post(f"/api/roots/{rid}/words", json={"word": "zztesting", "meaning_zh": "测试", "decomposition": "zztest + ing"})
    print("加例词:", r.status_code, r.json()["item"]["word"])
    r = c.get(f"/api/roots/{rid}")
    print("详情词数:", len(r.json()["item"]["words"]))
    c.delete(f"/api/roots/{rid}")
    print("已清理测试词根")
