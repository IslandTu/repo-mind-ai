# RepoMind AI

仓库的大脑。一个从零开始、亲手构建的全栈 AI Agent 项目：接入 GitHub，分析 Issue / PR / CI，给出结构化建议。

## 路线图

| 阶段 | 内容 | 状态 |
|------|------|------|
| P0 地基 | FastAPI 后端骨架：backend 结构 + uv 环境 + /docs /redoc 离线文档 | ✅ 完成 |
| P1 数据层 | SQLAlchemy + SQLite：会话三件套 + Repository 模型 + 配置中心 | ✅ 完成 |
| P2 API 层 | Pydantic schema + APIRouter + Repository CRUD 接口 | ✅ 完成 |
| P3 GitHub | httpx 拉取公开仓库 Issue（GitHubClient + list_issues） | 🚧 进行中（P3-1 已通） |

## 技术栈

- 后端：Python 3.13 + FastAPI + uvicorn + uv（环境与依赖管理）+ SQLAlchemy 2 + SQLite + httpx（GitHub API）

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
        ├── main.py         # FastAPI 入口：路由挂载 + /static 挂载 + 离线文档
        ├── core/           # 配置
        │   └── config.py   # Settings：database_url 等（读 .env）
        ├── db/             # 数据层
        │   ├── session.py  # 三件套：engine + SessionLocal + get_db
        │   └── models.py   # ORM 模型（Repository 等）
        ├── schemas/        # Pydantic：接口收发数据的"形状"
        │   └── repos.py    # RepoCreate（请求）/ RepoResponse（响应）
        ├── api/            # API 层
        │   └── routes/     # APIRouter 路由模块
        │       └── repos.py    # /api/repos 增删查接口
        ├── services/       # 业务服务层
        │   └── github/     # GitHub 集成
        │       ├── client.py   # GitHubClient：发 HTTP（P3）
        │       └── issues.py   # list_issues：拉取真实 Issue（P3）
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

### P2 · Day 1：API 层——Repository 的 CRUD 接口

**背景**：数据层建好了，现在给它套一层 HTTP 接口，让前端能增删查仓库。

**做了什么**：新增三个文件/改动，把"请求 → 注入会话 → 查库 → Pydantic 序列化 → 返回 JSON"全链路打通：

1. **`app/schemas/repos.py`**：Pydantic 模型两个——`RepoCreate`（请求：name/owner）+ `RepoResponse`（响应：id/name/owner/created_at/last_sync_at，`model_config={"from_attributes": True}` 允许从 ORM 对象构造）。
2. **`app/api/routes/repos.py`**：`router = APIRouter()`，四个接口——
   - `POST ""`：接收 `RepoCreate` → 转成 `Repository` → 入库存 U 后返回
   - `GET ""`：查全部仓库
   - `GET "/{repo_id}"`：按 UUID 查单个，找不到 404
   - `DELETE "/{repo_id}"`：删除（`status_code=204`），找不到 404
3. **`app/main.py`**：`app.include_router(repos.router, prefix="/api/repos", tags=["repos"])`。

**没装新依赖**：APIRouter / Depends / pydantic 都随 FastAPI 自带。

**踩过的 6 个坑（本轮核心收获）**：

- **① 路径重复**：router 内路径 + `prefix` 会拼成「前缀 + 每条路径」→ 我在 router 里写了 `/api/repos`、main 里又加 `prefix="/api/repos"`，实际 URL 变成 `/api/repos/api/repos`。修复：router 内写相对路径 `""` / `"/{repo_id}"`。
- **② `db.add(payload)` 崩**：`UnmappedInstanceError: 'RepoCreate' is not mapped`——payload 是 Pydantic 模型不是 ORM 模型，需要先转 `Repository(name=payload.name, ...)` 再 add。
- **③ 没写 return**：create_repo 没有 `return repo`，Python 缺省返回 None → 接口返回 200 null。
- **④ `db.refresh()` 缺参**：必须传实例 `db.refresh(repo)`，不传直接 TypeError（DELETE 里传了都没用，删除后无物可刷，直接删掉该行）。
- **⑤ `filter()` 不是结果**：`.filter()` 返回 Query 对象不是记录，得 `.first()`；`if not repo` 对 Query 永远 truthy → 404 失效。改用更简洁的 `db.get(Repository, repo_id)`（2.0 按主键查）。
- **⑥ `repo_id` 没写类型**：FastAPI 把它当字符串传给 `Uuid` 列 → `AttributeError: 'str' object has no attribute 'hex'`。加 `repo_id: UUID` 注解后，FastAPI 自动校验（非法 UUID 返回 422）。

**验证**（curl 实测，全部通过）：

```
GET  /api/repos                          → 200  空列表/已有数据
POST /api/repos {"name":"hello","owner":"me"} → 200  返回含 id/created_at
GET  /api/repos/{id}                     → 200  查到记录
DELETE /api/repos/{id}                   → 204  删除成功（无响应体）
再 GET 同 id                             → 404  {"detail":"仓库不存在"}
非法 UUID /api/repos/not-a-uuid          → 422  参数校验失败
```

**知识点**：APIRouter 三层分层、schemas vs models、db.get vs query、422/404、status_code——见 KNOWLEDGE.md K16-K18。

### P3 · Day 1：GitHub 集成第一步——GitHubClient + 拉取真实 Issue

**背景**：项目要接入 GitHub 数据。先建"取数地基"——一个能发 HTTP 请求到 GitHub API 的客户端，以及一个能拉真实 Issue 的加载器。这步只**取数**，入库在 P3-2 做。

**装了什么**：

```bash
cd backend
uv add httpx    # 类似 requests，但支持 async/await（FastAPI 项目必选）
```

**做了什么**：

1. **`app/services/github/client.py`**：`GitHubClient` 类——
   - `_headers()`：拼装请求头（`Accept` + `X-GitHub-Api-Version`，有 token 才加 `Authorization`）
   - `async def get(path, params)`：封装 httpx GET，`raise_for_status()` + `.json()`
2. **`app/services/github/issues.py`**：`list_issues(owner, repo, token, limit)`——调 client 拉 `/repos/{owner}/{repo}/issues`，**过滤掉混进来的 PR**（GitHub 把 PR 实现成特殊 Issue，会在/ issues 返回里混入，用 `"pull_request" not in i` 剔除）。

**踩过的坑**：

- **① `params={limit}` 是集合不是字典**：Python 的 `{}` 里单个裸表达式是 set，不是 dict，httpx 会报 TypeError。正确是 `params={"state": "all", "per_page": limit}`。
- **② `_headers()` 写成 `{Authorization: Authorization}`**：dict 冒号左是 key，你要的 header 名是字符串 `"Authorization"`，不是变量名。正确写法 `headers = {...}; if self.token: headers["Authorization"] = f"Bearer {self.token}"`——顺便覆盖了"有/无 token 两种场景"。
- **③ import 路径**：`GitHubClient` 定义在 `client.py`，要用 `from app.services.github.client import GitHubClient`，不能写 `from app.services.github import ...`（除非在 `__init__.py` 里 re-export）。
- **④ 认识真实世界陷阱**：`octocat/Hello-World` 最近 5 条"issues"里有 3 条其实是 PR——这正是 P3 过滤器存在的意义。

**验证**（脚本 + 真实网络）：

- 无 token headers：`{'Accept': ..., 'X-GitHub-Api-Version': ...}`（2 项）
- 有 token headers：多一行 `'Authorization': 'Bearer x'`
- `list_issues('octocat','Hello-World', limit=5)` → 拉到真实 Issue（`#11911 open`），`number/state/title/created_at/user.login` 字段齐全
- 混入的 PR 条数 = `0`

**知识点**：httpx vs requests、GitHub REST API、GitHubClient 三层设计——见 KNOWLEDGE.md K20-K22。