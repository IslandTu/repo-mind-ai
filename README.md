# RepoMind AI

仓库的大脑。一个从零开始、亲手构建的全栈 AI Agent 项目：接入 GitHub，分析 Issue / PR / CI，给出结构化建议。

## 路线图

| 阶段 | 内容 | 状态 |
|------|------|------|
| P0 地基 | FastAPI 后端骨架：backend 结构 + uv 环境 + /docs /redoc 离线文档 | ✅ 完成 |
| P1 数据层 | SQLAlchemy + SQLite：会话三件套 + Repository 模型 + 配置中心 | 🚧 进行中（地基已通） |

## 技术栈

- 后端：Python 3.13 + FastAPI + uvicorn + uv（环境与依赖管理）+ SQLAlchemy 2 + SQLite

## 目录结构

```
repo-mind-ai/
├── README.md          # 项目说明 + 路线图 + 技术栈 + 开发过程记录
├── KNOWLEDGE.md       # 知识笔记（开发中碰到的概念，随阶段补充）
└── backend/           # Python 后端（当前 P0）
    ├── pyproject.toml   # 项目声明：名称 / Python 版本范围 / 依赖
    ├── uv.lock          # 依赖锁定文件，保证任何机器安装结果一致
    ├── .python-version  # 固定本项目用 Python 3.13
    ├── .venv/           # 虚拟环境（uv 自动管理，不提交 git）
    └── app/             # 应用代码
        ├── __init__.py     # 包标记（空文件）
        ├── main.py         # FastAPI 入口：路由 + /static 挂载 + 离线版 /docs、/redoc
        ├── core/           # 配置
        │   └── config.py   # Settings：database_url 等（读 .env）
        ├── db/             # 数据层
        │   ├── session.py  # 三件套：engine + SessionLocal + get_db
        │   └── models.py   # ORM 模型（Repository 等）
        └── static/         # 离线文档页的静态资源
            ├── swagger-ui/ # Swagger UI 资源（bundle.js + css）
            └── redoc/      # ReDoc 资源（redoc.standalone.js）
```

## 快速开始

已有代码的新机器（或重装环境）只需一步同步依赖：

```bash
cd backend
uv sync                                  # 按 uv.lock 建 .venv 并安装全部依赖
uv run uvicorn app.main:app --reload    # 启动开发服务器（app/main.py 就绪后可用）
```

打开 http://127.0.0.1:8000 和自动生成的接口文档 http://127.0.0.1:8000/docs 。

## 开发过程记录

按阶段追加，记录"做了什么 / 装了什么 / 踩了什么坑"，保证只看本文件就能重现整个开发过程。

### P0 · Day 1：用 uv 初始化 backend

**背景**：项目按仓库拆成 backend（Python）与 frontend（Node.js）：两种语言依赖互不干扰。

**做了什么**：用 uv 替代 `venv + pip + requirements.txt`，一个工具同时管理虚拟环境、依赖安装与版本锁定。

新老工具的对应关系：

| 以前（pip + venv） | 现在（uv） | 作用 |
|---|---|---|
| `python -m venv .venv` | `uv add` 时自动创建 `.venv` | 虚拟环境照样有，只是不用手动管 |
| `requirements.txt` | `pyproject.toml` | 声明"我要哪些依赖" |
| 无 | `uv.lock` | 记录每个包（含间接依赖）的精确版本，相当于前端的 `package-lock.json` |
| 手动选 Python | `.python-version` | 固定项目用哪个 Python |
| `activate` + `pip install` | `uv add` / `uv sync` / `uv run` | 不需要激活，`uv run` 会自动用项目的 `.venv` |

**执行过的命令**：

```bash
cd backend
uv init --bare                        # 仅生成 pyproject.toml，不生成示例代码
uv python pin 3.13                    # 固定本项目使用 Python 3.13
uv add fastapi "uvicorn[standard]"    # 添加依赖并自动生成 uv.lock
```

**踩过的坑**：

- `uv init --bare` 默认按 uv 自带的 Python 3.14 生成 `requires-python = ">=3.14"`，此时 `uv python pin 3.13` 会报不兼容。
  解决：把 pyproject.toml 的 `requires-python` 改为 `>=3.13` 后再 pin。
  区别：`requires-python` 声明项目支持的版本**范围**，`.python-version` 指定本机实际**使用**的版本。

### P0 · Day 2：`/docs` 改为离线加载 Swagger UI

**现象**：`uv run uvicorn app.main:app` 打开 http://127.0.0.1:8000/docs ，页面样式/功能加载不出来，控制台报：
`GET https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css net::ERR_CONNECTION_RESET`
（FastAPI 自带的 `/docs` 默认从 jsdelivr CDN 拉 Swagger UI 资源，该域名在国内被墙。）

**做了什么**：

1. 把 Swagger UI 的两个资源下载进项目本地 `backend/app/static/swagger-ui/`（bundle.js ~1.4MB + css ~150KB）。
2. [backend/app/main.py](backend/app/main.py) 里做两件事：
   - `app.mount("/static", StaticFiles(directory=...))` 把本地静态目录挂载成"文件服务器"；
   - `FastAPI(docs_url=None)` 关掉自带 /docs，自己写 `@app.get("/docs")` 路由，用 `get_swagger_ui_html()` 把 js/css 指到 `/static/swagger-ui/`。

**没装任何新依赖**：`StaticFiles` 是 Starlette 自带，随 fastapi 一起装了。

**踩过的坑**：

- `FastAPI()` 构造器**不接受** `swagger_js_url` / `swagger_css_url`（实测报 `TypeError: FastAPI.__init__() got an unexpected keyword argument 'swagger_js_url'`）。这俩参数只在 `fastapi.openapi.docs.get_swagger_ui_html()` 上提供，所以要"自写 /docs 路由"这个姿势。
- PowerShell 里 `curl` 是 `Invoke-WebRequest` 的**别名**，不认 `-fL` 参数；用真 curl 要写 `curl.exe`（或换 Git Bash）。

**验证**：`/docs` 返回的 HTML 只引用 `/static/swagger-ui/...`，无任何 `cdn.jsdelivr.net`；css / js 直接访问均 200；`/`、`/api/health` 正常；`/openapi.json` 正常。

**下载命令（Git Bash 版）**：

```bash
cd backend
mkdir -p app/static/swagger-ui
curl -fL -o app/static/swagger-ui/swagger-ui-bundle.js https://registry.npmmirror.com/swagger-ui-dist/5.17.14/files/swagger-ui-bundle.js
curl -fL -o app/static/swagger-ui/swagger-ui.css    https://registry.npmmirror.com/swagger-ui-dist/5.17.14/files/swagger-ui.css
```

> PowerShell 里把 `curl` 全部换成 `curl.exe`。镜像选国内可达的（npmmirror / bootcdn / staticfile / unpkg 均可）。

### P0 · Day 3：ReDoc 文档页也改离线

**现象**：`/redoc`（FastAPI 另一个接口文档页）和 `/docs` 一样默认从 cdn.jsdelivr.net 拉资源，而且它的 HTML 还默认加载 Google Fonts、favicon 也指向外网。

**做了什么**：[backend/app/main.py](backend/app/main.py) 里对 ReDoc 做同款处理，并加上它有而 Swagger 没有的两个隐藏外网依赖：

1. `FastAPI(redoc_url=None)` 关掉自带 /redoc，自写一条 `/redoc` 路由。
2. `get_redoc_html(redoc_js_url="/static/redoc/redoc.standalone.js", with_google_fonts=False, redoc_favicon_url="")`——本地 JS、禁 Google Fonts、清 favicon。
3. Swagger UI 侧补 `swagger_favicon_url=""`，把 favicon 这个漏网的外网引用也清掉。

**下载**：ReDoc 本体 `redoc.standalone.js`（≈907KB）来自 npmmirror：`https://registry.npmmirror.com/redoc/2.1.5/files/bundles/redoc.standalone.js`。

**验证**：`/docs` 与 `/redoc` 返回的 HTML 中**外网域名均为空**，只引用 `/static/...` 本地资源；`/api/health`、`/openapi.json` 正常。

**踩过的坑**：上一轮 8001 测试服务器没杀干净，导致本次验证打到旧进程、测出错结果（feat. 残留进程困惑）。正确做法：用 `netstat -ano | grep ":8001"` 找到真实 PID 再 `taskkill /F /PID`。

### P1 · Day 1：搭建 SQLAlchemy 数据层（SQLite）

**背景**：项目要对接 GitHub，Issue / PR / CI 数据必须落盘，先搭数据层（连接中枢 + 数据模型）。

**装了什么**：

```bash
cd backend
uv add "sqlalchemy>=2.0"      # Python 主流 ORM（操作对象代替写 SQL）
uv add "pydantic-settings"    # 配置读取（环境变量 + .env）
```

**做了什么**：

1. **`app/core/config.py`**：`Settings` 类，读 `database_url`（默认 `sqlite:///./repo_mind.db`），支持 `.env` 覆盖。项目配置的"中枢"。
2. **`app/db/session.py`**：数据层三件套——
   - `engine`：连接池（启动建一次）
   - `SessionLocal`：会话工厂（每次请求拿新会话）
   - `get_db()`：FastAPI 依赖注入，`yield db` + `finally: db.close()`，保证会话用完必关
3. **`app/db/models.py`**：第一个 ORM 模型 `Repository`（继承 `Base`）。字段：
   - `id`：UUID 主键（`Uuid(as_uuid=True)`，`default=uuid.uuid4`）
   - `name` / `owner`：字符串，带索引，非空
   - `created_at`：`server_default=func.now()`，让数据库填时间
   - `last_sync_at`：可空，还没同步过 = None

**验证**（无需 web 接口，脚本验证）：

```bash
cd backend
uv run python -c "
import app.db.models                # 先 import 模型, 建表才知道有哪些"表"
from app.db.session import engine, Base
Base.metadata.create_all(engine)    # 按已继承 Base 的模型建表
from sqlalchemy import inspect
print('已有表:', inspect(engine).get_table_names())
"
```

结果：表 `repositories` 建成；插入一条 `Repository(name='repo-mind-ai', owner='IslandTu')` 成功，`id` 自动生成为 UUID；查询能查出，`created_at` 由数据库自动填充，`last_sync_at=None`。

**知识点**：ORM、三件套、Mapped vs mapped_column、Base 继承、UUID 主键、server_default vs default——见 KNOWLEDGE.md K10-K12。