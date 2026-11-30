"""把公开词根数据导入 wordnote.db（幂等，可重复执行）。

数据源：data/roots_src/roots_affixes.json
  meta / roots[{root, gloss, wordCount, sampleWords}] / entries[{word, meaning, decomposition, components}]

用法：.venv\\Scripts\\python.exe scripts\\import_roots.py
"""

from __future__ import annotations

import json
import os
import sys
import time

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT_DIR, "server"))

from app.db import execute, init_db, query, query_one  # noqa: E402

SRC = os.path.join(ROOT_DIR, "data", "roots_src", "roots_affixes.json")

PREFIXES = {
    "un", "re", "dis", "in", "im", "il", "ir", "pre", "pro", "sub", "inter", "trans",
    "con", "com", "de", "ex", "en", "em", "ad", "ab", "anti", "auto", "bi", "co",
    "counter", "extra", "fore", "hyper", "hypo", "micro", "mono", "multi", "non",
    "over", "post", "semi", "super", "sur", "under", "uni", "vice", "with", "dia",
    "epi", "eu", "hemi", "homo", "infra", "intra", "mal", "meta", "neo", "omni",
    "pan", "para", "per", "peri", "poly", "retro", "syn", "ultra", "out", "mis", "up",
}
SUFFIXES = {
    "ate", "ive", "tion", "sion", "ment", "able", "ible", "ous", "al", "ial", "ic",
    "ical", "ity", "ty", "ness", "less", "ful", "ly", "er", "or", "ist", "ism", "ize",
    "ise", "en", "ify", "age", "ance", "ence", "ant", "ent", "ary", "ory", "ure",
    "ing", "ed", "hood", "ship", "ward", "wise", "some", "cy", "fy", "logy", "graphy",
}


def guess_kind(root: str) -> str:
    r = root.lower()
    if r in PREFIXES:
        return "prefix"
    if r in SUFFIXES:
        return "suffix"
    return "root"


def main() -> None:
    if not os.path.exists(SRC):
        print("找不到数据源:", SRC)
        sys.exit(1)
    with open(SRC, encoding="utf-8") as f:
        data = json.load(f)

    init_db()
    roots = data.get("roots") or []
    entries = data.get("entries") or []
    now = int(time.time())

    created = updated = 0
    for item in roots:
        root = (item.get("root") or "").strip()
        if not root:
            continue
        gloss = (item.get("gloss") or "").strip()
        kind = guess_kind(root)
        row = query_one("SELECT id FROM roots WHERE root=?", (root,))
        if row:
            execute("UPDATE roots SET gloss=CASE WHEN gloss='' THEN ? ELSE gloss END WHERE id=?", (gloss, row["id"]))
            updated += 1
        else:
            execute(
                "INSERT INTO roots(root, kind, gloss, explain, word_count, note, source, created_at) "
                "VALUES(?,?,?,'',0,'','public',?)",
                (root, kind, gloss, now),
            )
            created += 1
    print(f"词根：新增 {created}，已存在 {updated}")

    added = 0
    for e in entries:
        word = (e.get("word") or "").strip()
        if not word:
            continue
        meaning = (e.get("meaning") or "").strip()
        decomposition = (e.get("decomposition") or "").strip()
        components = e.get("components") or []
        morphemes = []
        for c in components:
            m = (c.get("morpheme") or "").strip()
            if m:
                morphemes.append(m)
        for m in dict.fromkeys(morphemes):
            row = query_one("SELECT id FROM roots WHERE lower(root)=lower(?)", (m,))
            if not row:
                continue
            rid = row["id"]
            exists = query_one("SELECT id FROM root_words WHERE root_id=? AND word=?", (rid, word))
            payload = (
                word,
                meaning,
                decomposition,
                json.dumps(components, ensure_ascii=False),
            )
            if exists:
                execute(
                    "UPDATE root_words SET meaning_zh=?, decomposition=?, components=? "
                    "WHERE root_id=? AND word=?",
                    (payload[1], payload[2], payload[3], rid, word),
                )
            else:
                execute(
                    "INSERT INTO root_words(root_id, word, meaning_zh, decomposition, components, note, created_at) "
                    "VALUES(?,?,?,?,?,'',?)",
                    (rid, payload[0], payload[1], payload[2], payload[3], now),
                )
                added += 1

    execute(
        "UPDATE roots SET word_count=(SELECT COUNT(*) FROM root_words WHERE root_id=roots.id)"
    )
    print(f"例词：新增 {added}")
    total_roots = query_one("SELECT COUNT(*) AS n FROM roots")["n"]
    total_words = query_one("SELECT COUNT(*) AS n FROM root_words")["n"]
    print(f"库内现有：{total_roots} 个词根 / {total_words} 条例词")


if __name__ == "__main__":
    main()
