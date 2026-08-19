# 轻量背词

一个单机优先的轻量背词网页。Vue 3 负责词库、详情和复查交互，FastAPI 使用 SQLite 存储数据，并通过兼容 OpenAI Chat Completions 的接口批量补全单词信息。

## 功能

- 保存英文单词，按需批量查询未补全单词
- AI 生成常用词性、中文释义、四六级考频和简单例句
- 搜索词库，按加入时间、考频或错误次数排序
- 单词详情页展示词性和考频标签
- 看中文写英文：自动判定、首字母提示、粘贴和退格跳格
- 单词卡片：例句提示、会、忘记了和键盘快捷键
- 本轮随机且不重复，记录错误次数

## 技术栈

- 前端：Vue 3、Vue Router、Vite
- 后端：FastAPI、Uvicorn、HTTPX
- 数据库：Python 内置 `sqlite3`
- AI：OpenAI 兼容接口，默认模型 `qwen3.7-flash`

项目不使用 ORM、状态库、UI 组件库或外部数据库服务。

## 目录

```text
Vacal/
  backend/
    main.py
    requirements.txt
    .env.example
  frontend/
    src/
    package.json
    vite.config.js
  data/
    words.db          # 首次运行后自动创建
  README.md
```

## 环境要求

- Python 3.11 或更高版本
- Node.js 18 或更高版本
- npm
- 可选：Conda

## 本地开发

### 1. 创建 Python 环境

使用 Conda：

```powershell
conda create -n Vocal python=3.11 -y
conda activate Vocal
```

也可以使用系统 Python 或其他虚拟环境。

### 2. 配置并启动后端

```powershell
cd E:\test\Vacal\backend
pip install -r requirements.txt
Copy-Item .env.example .env
```

编辑 `backend/.env`：

```env
OPENAI_API_KEY=your-api-key
OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
OPENAI_MODEL=qwen3.7-flash
```

启动后端：

```powershell
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

接口文档：<http://127.0.0.1:8000/docs>

未配置 `OPENAI_API_KEY` 时仍可保存、查看和复查已有单词，但不能执行 AI 批量查询。

### 3. 启动前端

另开一个终端：

```powershell
cd E:\test\Vacal\frontend
npm install
npm run dev
```

访问 <http://127.0.0.1:5173>。Vite 会把 `/api` 请求代理到 `127.0.0.1:8000`。

## 生产部署

生产环境采用单进程部署：先构建前端，再由 FastAPI 同时提供静态页面和 API。

### 1. 获取代码并安装依赖

```powershell
cd E:\test\Vacal
conda create -n Vocal python=3.11 -y
conda activate Vocal
pip install -r backend\requirements.txt

cd frontend
npm ci
```

如果没有 `package-lock.json`，使用 `npm install`。

### 2. 构建前端

```powershell
cd E:\test\Vacal\frontend
npm run build
```

构建产物位于 `frontend/dist/`。后端启动时会自动检测该目录，并支持 `/words/:id` 等 Vue Router 路由直接刷新。

### 3. 配置环境变量

```powershell
cd E:\test\Vacal\backend
Copy-Item .env.example .env
```

在 `.env` 中填写真实 API Key。不要提交 `.env` 或把 Key 写入前端代码。

### 4. 启动生产服务

```powershell
cd E:\test\Vacal\backend
conda activate Vocal
uvicorn main:app --host 0.0.0.0 --port 8000
```

访问 `http://服务器地址:8000`。如果仅供本机使用，将 `--host 0.0.0.0` 改为 `--host 127.0.0.1`。

Windows 后台长期运行可使用 NSSM 或任务计划程序托管上述命令。Linux 可使用 systemd：

```ini
[Unit]
Description=Vacal vocabulary app
After=network.target

[Service]
Type=simple
User=vacal
WorkingDirectory=/opt/vacal/backend
EnvironmentFile=/opt/vacal/backend/.env
ExecStart=/opt/vacal/.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

保存为 `/etc/systemd/system/vacal.service` 后执行：

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now vacal
```

### 5. 可选：Nginx 和 HTTPS

公网部署建议让 Uvicorn 仅监听 `127.0.0.1:8000`，由 Nginx 提供域名和 HTTPS：

```nginx
server {
    listen 80;
    server_name vocab.example.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

配置完成后可使用 Certbot 申请 HTTPS 证书。

## 数据和备份

SQLite 数据保存在：

```text
data/words.db
```

部署时必须保证运行后端的用户对 `data/` 有读写权限。备份时停止服务或使用 SQLite 在线备份命令：

```bash
sqlite3 data/words.db ".backup 'words-backup.db'"
```

升级或重新部署时保留 `data/words.db`。后端会自动创建表并补充新增字段，不需要手动执行迁移脚本。

## 常用命令

前端生产构建：

```powershell
cd frontend
npm run build
```

检查后端语法：

```powershell
conda run -n Vocal python -m py_compile backend\main.py
```

开发模式启动后端：

```powershell
cd backend
uvicorn main:app --reload --port 8000
```

## 故障排查

- AI 查询提示未配置 Key：检查 `backend/.env` 中的 `OPENAI_API_KEY`。
- AI 查询失败：确认 `OPENAI_BASE_URL` 提供 OpenAI 兼容的 `/chat/completions` 接口，并支持所配置模型。
- 页面能打开但 API 失败：开发环境确认后端运行在 `8000` 端口；生产环境确认已构建 `frontend/dist`。
- 详情页刷新后 404：重新执行 `npm run build` 并重启后端。
- 数据库只读：给服务用户授予 `data/` 目录写权限。
