import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "words.db"
DIST = ROOT / "frontend" / "dist"
AI_KEY = os.getenv("OPENAI_API_KEY", "").strip()
AI_URL = os.getenv("OPENAI_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1").rstrip("/")
AI_MODEL = os.getenv("OPENAI_MODEL", "qwen3.7-flash")
PROMPT = """你是大学英语四六级词典。为给定单词生成简洁可靠的信息。
只返回 JSON 对象，格式为：
{"words":[{"word":"example","pos":"n.; v.","meaning":"中文释义","frequency":"高","example":"A simple English sentence."}]}
pos 返回该词最常用的前几个词性，仅用 n. v. adj. adv. pron. prep. conj. interj. art. 等缩写，
按常用程度排序并用分号分隔；存在多个常用词性时不得只返回一个。
frequency 只能是“高”“中”“低”，表示该词在大学英语四六级中的考频。
example 是一句简单、自然、包含该单词的英文例句。不要遗漏或增加单词。
单词列表："""

app = FastAPI()


class WordIn(BaseModel):
    word: str


class WordPatch(BaseModel):
    pos: str | None = None
    meaning: str | None = None
    wrong: int | None = None


class ReviewIn(BaseModel):
    result: Literal["correct", "hinted", "forgot"]


def conn():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def init():
    with conn() as c:
        c.execute(
            """CREATE TABLE IF NOT EXISTS words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            word TEXT NOT NULL UNIQUE COLLATE NOCASE,
            pos TEXT,
            meaning TEXT,
            frequency TEXT,
            example TEXT,
            enriched INTEGER DEFAULT 0,
            wrong INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now'))
            )"""
        )
        columns = {r[1] for r in c.execute("PRAGMA table_info(words)")}
        for name, definition in {
            "frequency": "TEXT",
            "example": "TEXT",
            "enriched": "INTEGER DEFAULT 0",
            "review_streak": "INTEGER DEFAULT 0",
            "last_reviewed_at": "TEXT",
            "next_review_at": "TEXT",
        }.items():
            if name not in columns:
                c.execute(f"ALTER TABLE words ADD COLUMN {name} {definition}")


def row(r):
    return dict(r) if r else None


def enrich(words: list[str]):
    if not AI_KEY:
        raise HTTPException(503, "请先配置 OPENAI_API_KEY")
    try:
        r = httpx.post(
            f"{AI_URL}/chat/completions",
            headers={"Authorization": f"Bearer {AI_KEY}"},
            json={
                "model": AI_MODEL,
                "messages": [{"role": "user", "content": PROMPT + json.dumps(words)}],
                "response_format": {"type": "json_object"},
                "temperature": 0.2,
            },
            timeout=60,
        )
        r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"]
        payload = json.loads(text)
        data = payload.get("words") if isinstance(payload, dict) else payload
        if not isinstance(data, list):
            raise ValueError("invalid AI response")
        return data
    except (httpx.HTTPError, KeyError, TypeError, ValueError, AttributeError, json.JSONDecodeError) as exc:
        raise HTTPException(502, f"AI 查询失败：{exc}")


@app.on_event("startup")
def startup():
    init()


@app.get("/api/words")
def list_words():
    with conn() as c:
        return [row(r) for r in c.execute("SELECT * FROM words ORDER BY id DESC")]


@app.get("/api/words/random")
def random_word():
    with conn() as c:
        r = c.execute("SELECT * FROM words ORDER BY RANDOM() LIMIT 1").fetchone()
    if not r:
        raise HTTPException(404, "empty")
    return row(r)


@app.post("/api/words/enrich")
def enrich_words():
    with conn() as c:
        pending = c.execute(
            "SELECT id, word FROM words WHERE enriched = 0 ORDER BY id"
        ).fetchall()
    if not pending:
        return {"updated": 0, "total": 0, "words": []}

    result = enrich([r["word"] for r in pending])
    ids = {r["word"].lower(): r["id"] for r in pending}
    updated = []
    with conn() as c:
        for item in result:
            word = str(item.get("word") or "").strip()
            wid = ids.get(word.lower())
            frequency = str(item.get("frequency") or "")
            if not wid or frequency not in {"高", "中", "低"}:
                continue
            values = (
                str(item.get("pos") or ""),
                str(item.get("meaning") or ""),
                frequency,
                str(item.get("example") or ""),
                wid,
            )
            c.execute(
                "UPDATE words SET pos = ?, meaning = ?, frequency = ?, example = ?, enriched = 1 WHERE id = ?",
                values,
            )
            updated.append(row(c.execute("SELECT * FROM words WHERE id = ?", (wid,)).fetchone()))
    return {"updated": len(updated), "total": len(pending), "words": updated}


@app.get("/api/words/{wid}")
def get_word(wid: int):
    with conn() as c:
        r = c.execute("SELECT * FROM words WHERE id = ?", (wid,)).fetchone()
    if not r:
        raise HTTPException(404, "not found")
    return row(r)


@app.post("/api/words")
def add_word(body: WordIn):
    word = body.word.strip()
    if not word:
        raise HTTPException(400, "word required")
    try:
        with conn() as c:
            cur = c.execute("INSERT INTO words (word) VALUES (?)", (word,))
            r = c.execute("SELECT * FROM words WHERE id = ?", (cur.lastrowid,)).fetchone()
        return row(r)
    except sqlite3.IntegrityError:
        raise HTTPException(409, "already exists")


@app.patch("/api/words/{wid}")
def patch_word(wid: int, body: WordPatch):
    with conn() as c:
        r = c.execute("SELECT * FROM words WHERE id = ?", (wid,)).fetchone()
        if not r:
            raise HTTPException(404, "not found")
        pos = body.pos if body.pos is not None else r["pos"]
        meaning = body.meaning if body.meaning is not None else r["meaning"]
        wrong = r["wrong"] + 1 if body.wrong is not None else r["wrong"]
        c.execute(
            "UPDATE words SET pos = ?, meaning = ?, wrong = ? WHERE id = ?",
            (pos, meaning, wrong, wid),
        )
        return row(c.execute("SELECT * FROM words WHERE id = ?", (wid,)).fetchone())


@app.post("/api/words/{wid}/review")
def review_word(wid: int, body: ReviewIn):
    with conn() as c:
        r = c.execute("SELECT * FROM words WHERE id = ?", (wid,)).fetchone()
        if not r:
            raise HTTPException(404, "not found")

        now = datetime.now(timezone.utc)
        wrong = r["wrong"]
        if body.result == "forgot":
            streak = 0
            interval = 1
            wrong += 1
        elif body.result == "hinted":
            streak = 1
            interval = 2
        else:
            streak = r["review_streak"] + 1
            interval = (1, 3, 7, 14, 30)[min(streak, 5) - 1]

        c.execute(
            """UPDATE words
            SET wrong = ?, review_streak = ?, last_reviewed_at = ?, next_review_at = ?
            WHERE id = ?""",
            (
                wrong,
                streak,
                now.strftime("%Y-%m-%d %H:%M:%S"),
                (now + timedelta(days=interval)).strftime("%Y-%m-%d %H:%M:%S"),
                wid,
            ),
        )
        return row(c.execute("SELECT * FROM words WHERE id = ?", (wid,)).fetchone())


@app.delete("/api/words/{wid}")
def delete_word(wid: int):
    with conn() as c:
        cur = c.execute("DELETE FROM words WHERE id = ?", (wid,))
        if cur.rowcount == 0:
            raise HTTPException(404, "not found")
    return None


if DIST.is_dir():
    @app.get("/{path:path}")
    def frontend(path: str):
        requested = (DIST / path).resolve()
        if requested.is_file() and DIST.resolve() in requested.parents:
            return FileResponse(requested)
        return FileResponse(DIST / "index.html")
