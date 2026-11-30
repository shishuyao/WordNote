"""词根记忆法：词根/词缀浏览与查询（只读 + 可增改，不进复习队列）。"""

from __future__ import annotations

import json
import re
import time

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..db import execute, query, query_one
from ..security import current_user
from ..services.ecdict import lookup_local

router = APIRouter(prefix="/api/roots", tags=["roots"])

LETTER_RE = re.compile(r"^[a-zA-Z]$")


class RootIn(BaseModel):
    root: str = Field(min_length=1, max_length=40)
    kind: str = Field(default="root", pattern="^(root|prefix|suffix)$")
    gloss: str = ""
    explain: str = ""
    note: str = ""


class RootPatch(BaseModel):
    kind: str | None = Field(default=None, pattern="^(root|prefix|suffix)$")
    gloss: str | None = None
    explain: str | None = None
    note: str | None = None


class WordIn(BaseModel):
    word: str = Field(min_length=1, max_length=80)
    meaning_zh: str = ""
    decomposition: str = ""
    note: str = ""


def _components(raw) -> list:
    """components 字段偶有脏数据（早期导入写错），坏的就当空列表。"""
    if not raw:
        return []
    if isinstance(raw, list):
        return raw
    try:
        val = json.loads(raw)
        return val if isinstance(val, list) else []
    except (ValueError, TypeError):
        return []


def _dict_brief(word: str) -> dict:
    """本地 ECDICT 里的音标/词性/简义（查不到就留空）。"""
    try:
        data = lookup_local(word)
    except Exception:  # noqa: BLE001
        return {}
    if not data:
        return {}
    senses = data.get("senses") or []
    defs: list[str] = []
    pos = ""
    for s in senses[:2]:
        if not pos:
            pos = (s.get("pos") or "").strip()
        defs.extend([str(d) for d in (s.get("defs") or [])[:2]])
    return {
        "phonetic": (data.get("phonetic_uk") or "").strip(),
        "pos": pos[:24],
        "dict_meaning": "；".join(defs)[:200],
    }


def _root_dict(row) -> dict:
    return {
        "id": row["id"],
        "root": row["root"],
        "kind": row["kind"],
        "gloss": row["gloss"],
        "explain": row["explain"],
        "word_count": row["word_count"],
        "note": row["note"],
        "source": row["source"],
        "letter": (row["root"] or "?")[0].lower(),
    }


@router.get("")
def list_roots(
    q: str = Query(default="", max_length=40),
    letter: str = Query(default="", max_length=1),
    kind: str = Query(default="", pattern="^(|root|prefix|suffix)$"),
    limit: int = Query(default=400, ge=1, le=1000),
    user: dict = Depends(current_user),
) -> dict:
    where, params = ["1=1"], []
    if q:
        where.append("(root LIKE ? OR gloss LIKE ? OR explain LIKE ?)")
        like = f"%{q.strip()}%"
        params += [like, like, like]
    if letter and LETTER_RE.match(letter):
        where.append("lower(substr(root,1,1)) = ?")
        params.append(letter.lower())
    if kind:
        where.append("kind = ?")
        params.append(kind)
    rows = query(
        f"SELECT * FROM roots WHERE {' AND '.join(where)} ORDER BY lower(root) LIMIT ?",
        (*params, limit),
    )
    letters: dict[str, int] = {}
    for r in query("SELECT lower(substr(root,1,1)) AS ch, COUNT(*) AS n FROM roots GROUP BY ch ORDER BY ch"):
        letters[r["ch"]] = r["n"]
    return {"items": [_root_dict(r) for r in rows], "letters": letters}


@router.get("/{rid}")
def get_root(rid: int, user: dict = Depends(current_user)) -> dict:
    row = query_one("SELECT * FROM roots WHERE id=?", (rid,))
    if not row:
        raise HTTPException(status_code=404, detail="词根不存在")
    words = []
    for w in query("SELECT * FROM root_words WHERE root_id=? ORDER BY word", (rid,)):
        item = {
            "id": w["id"],
            "word": w["word"],
            "meaning_zh": w["meaning_zh"],
            "decomposition": w["decomposition"],
            "components": _components(w["components"]),
            "note": w["note"],
            "phonetic": "",
            "pos": "",
            "dict_meaning": "",
        }
        item.update(_dict_brief(w["word"]))
        words.append(item)
    data = _root_dict(row)
    data["words"] = words
    return {"item": data}


@router.post("")
def create_root(payload: RootIn, user: dict = Depends(current_user)) -> dict:
    root = payload.root.strip()
    if not root:
        raise HTTPException(status_code=400, detail="词根不能为空")
    if query_one("SELECT id FROM roots WHERE root=?", (root,)):
        raise HTTPException(status_code=409, detail="词根已存在")
    now = int(time.time())
    rid = execute(
        "INSERT INTO roots(root, kind, gloss, explain, word_count, note, source, created_at) "
        "VALUES(?,?,?,?,0,?,'manual',?)",
        (root, payload.kind, payload.gloss.strip(), payload.explain.strip(), payload.note.strip(), now),
    )
    return {"item": _root_dict(query_one("SELECT * FROM roots WHERE id=?", (rid,)))}


@router.patch("/{rid}")
def patch_root(rid: int, payload: RootPatch, user: dict = Depends(current_user)) -> dict:
    if not query_one("SELECT id FROM roots WHERE id=?", (rid,)):
        raise HTTPException(status_code=404, detail="词根不存在")
    fields, params = [], []
    for name in ("kind", "gloss", "explain", "note"):
        value = getattr(payload, name)
        if value is not None:
            fields.append(f"{name}=?")
            params.append(value.strip())
    if fields:
        params.append(rid)
        execute(f"UPDATE roots SET {', '.join(fields)} WHERE id=?", params)
    return {"item": _root_dict(query_one("SELECT * FROM roots WHERE id=?", (rid,)))}


@router.delete("/{rid}")
def delete_root(rid: int, user: dict = Depends(current_user)) -> dict:
    if not query_one("SELECT id FROM roots WHERE id=?", (rid,)):
        raise HTTPException(status_code=404, detail="词根不存在")
    execute("DELETE FROM roots WHERE id=?", (rid,))
    return {"ok": True}


@router.post("/{rid}/words")
def add_word(rid: int, payload: WordIn, user: dict = Depends(current_user)) -> dict:
    if not query_one("SELECT id FROM roots WHERE id=?", (rid,)):
        raise HTTPException(status_code=404, detail="词根不存在")
    word = payload.word.strip()
    if not word:
        raise HTTPException(status_code=400, detail="单词不能为空")
    if query_one("SELECT id FROM root_words WHERE root_id=? AND word=?", (rid, word)):
        raise HTTPException(status_code=409, detail="该词已在这个词根下")
    now = int(time.time())
    components = [{"morpheme": word, "hint": payload.meaning_zh.strip()}] if not payload.decomposition else []
    wid = execute(
        "INSERT INTO root_words(root_id, word, meaning_zh, decomposition, components, note, created_at) "
        "VALUES(?,?,?,?,?,?,?)",
        (rid, word, payload.meaning_zh.strip(), payload.decomposition.strip(),
         json.dumps(components, ensure_ascii=False), payload.note.strip(), now),
    )
    execute(
        "UPDATE roots SET word_count=(SELECT COUNT(*) FROM root_words WHERE root_id=?) WHERE id=?",
        (rid, rid),
    )
    row = query_one("SELECT * FROM root_words WHERE id=?", (wid,))
    item = dict(row)
    item["components"] = _components(item["components"])
    return {"item": item}


@router.delete("/{rid}/words/{wid}")
def delete_root_word(rid: int, wid: int, user: dict = Depends(current_user)) -> dict:
    execute("DELETE FROM root_words WHERE id=? AND root_id=?", (wid, rid))
    execute(
        "UPDATE roots SET word_count=(SELECT COUNT(*) FROM root_words WHERE root_id=?) WHERE id=?",
        (rid, rid),
    )
    return {"ok": True}
