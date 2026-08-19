# 轻量背词网页 — 设计文档

目标：用最少依赖做完「记单词 + AI 补全词性/释义 + 填字母复查」。先做能用，不做平台。

## 1. 原则

- 单机可跑，零外部数据库服务
- 前后端各一个进程
- 依赖尽量少，能手写就不引库
- AI 只做enrich，失败不影响本地记词
- 复查逻辑全在前端，后端只存数据

## 2. 技术选型（刻意克制）

| 层 | 选 | 不选 | 原因 |
|---|---|---|---|
| 前端 | Vue 3 + Vite | Pinia / Vue Router / UI库 | 页面就 2 个，`ref` 足够 |
| 后端 | FastAPI + uvicorn | Django / Nest | 几个 REST 接口 |
| ORM | 不用 | SQLAlchemy / Alembic | 表一张，`sqlite3` 够 |
| DB | SQLite 单文件 `data/words.db` | MySQL / Redis | 个人量级 |
| HTTP | fetch | axios | 浏览器自带 |
| AI | 一个 HTTP 调用 | LangChain | 一次 JSON 补全 |

可选环境变量：

```
OPENAI_API_KEY=
OPENAI_BASE_URL=          # 可换成 Groq / 硅基流动 / 本地 Ollama
OPENAI_MODEL=gpt-4o-mini
```

无 key 时：单词仍可手动存，词性/释义可手填。

## 3. 功能范围（只做这些）

**必须**

1. 输入英文单词，写入 SQLite
2. 调用 AI 拿：词性（`n. v. adj. adv. pron. prep. conj. interj. art.` 等）+ 中文意思
3. 单词列表：查看 / 删除
4. 复查：随机抽词
   - 展示中文意思
   - 每个字母一个下划线，逐格填英文字母
   - 第一次不会：提示首字母
   - 再不会：记一次错误，展示完整答案

**明确不做（保持轻）**

- 用户系统 / 登录
- 间隔重复算法、掌握率报表
- 音标、发音、图片
- 批量导入、多语言
- Docker、CI、ORM 迁移

以后要加再加。

## 4. 目录（就这些文件）

```
vocab/
  README.md
  backend/
    main.py              # 全部后端：DB + API + AI
    requirements.txt     # fastapi, uvicorn, httpx, python-dotenv
    .env.example
  frontend/
    index.html
    package.json         # vue, vite 即可
    vite.config.js       # proxy /api -> :8000
    src/
      main.js
      App.vue            # 两个页签：记词 | 复查
      api.js             # 4~5 个 fetch
      style.css
  data/
    words.db             # 运行时自动创建
```

后端一个文件，前端一个 App。不要 `models/` `routers/` `store/` 分层。

## 5. 数据

一张表：

```sql
CREATE TABLE IF NOT EXISTS words (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  word TEXT NOT NULL UNIQUE COLLATE NOCASE,
  pos TEXT,              -- "n.; v." 纯文本即可
  meaning TEXT,          -- 中文意思
  wrong INTEGER DEFAULT 0,
  created_at TEXT DEFAULT (datetime('now'))
);
```

不存 JSON 数组，词性用分号拼字符串，读写都简单。

## 6. API（5 个）

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/api/words` | 列表 |
| POST | `/api/words` | `{word}` → 入库；有 key 则 AI 补全后返回 |
| PATCH | `/api/words/{id}` | 改 pos/meaning；或 `{wrong: +1}` |
| DELETE | `/api/words/{id}` | 删除 |
| GET | `/api/words/random` | 随机一条，供复查 |

AI 失败：仍插入单词，`pos/meaning` 为空，前端允许手补。

AI 约定只返回 JSON：

```json
{"pos": "n.; v.", "meaning": "……"}
```

提示词固定写在 `main.py` 里，十行以内。

## 7. 复查交互

1. 点「开始复查」→ `GET /api/words/random`
2. 只显示中文意思
3. 按单词长度生成空格：`_ _ _ _ _`
4. 用户逐格输入 a-z
5. 全部填完点「检查」
   - 全对：下一题
   - 不全对且未提示过：高亮错误格，显示首字母，允许再填
   - 仍错：`PATCH` 把 `wrong + 1`，展示完整单词，点「下一题」

对错比较忽略大小写。不在前端存进度。

## 8. UI

一个页面，顶部两个按钮：`添加` | `复查`。

- 添加：输入框 + 保存；下方列表（单词 / 词性 / 意思 / 删）
- 复查：中文 + 字母格 + 检查 / 下一题

原生 CSS，一栏布局，手机也能用。不引 Element / Tailwind。

## 9. 启动

```bash
# 后端
cd backend
pip install -r requirements.txt
copy .env.example .env   # 填 key，可不填
uvicorn main:app --reload --port 8000

# 前端
cd frontend
npm i
npm run dev
```

Vite 把 `/api` 代理到 `8000`。生产：`npm run build`，FastAPI 挂载 `frontend/dist`，只开一个 8000 端口。

`requirements.txt` 仅：

```
fastapi
uvicorn
httpx
python-dotenv
```

前端 `package.json` 仅：`vue`、`vite`、`@vitejs/plugin-vue`。

## 10. 实现顺序（写代码时按这个）

1. `backend/main.py`：建表 + 5 个接口（AI 先 mock 空）
2. `frontend` 能添加、列表、删除
3. 接上 AI 补全
4. 复查页：下划线、首字母、记错
5. 生产：静态文件挂到 FastAPI

预估有效代码：后端 < 200 行，前端 < 300 行。
