# RepoMind AI

仓库的大脑。一个从零开始、亲手构建的全栈 AI Agent 项目：接入 GitHub，分析 Issue / PR / CI，给出结构化建议。

## 路线图

| 阶段 | 内容 | 状态 |
|------|------|------|
| P0 地基 | FastAPI 后端骨架：backend 结构 + uv 环境 + /docs /redoc 离线文档 | ✅ 完成 |
| P1 数据层 | SQLAlchemy + SQLite：会话三件套 + Repository 模型 + 配置中心 | ✅ 完成 |
| P2 API 层 | Pydantic schema + APIRouter + Repository CRUD 接口 | ✅ 完成 |
| P3 GitHub | httpx 拉取公开仓库 Issue：GitHubClient + Issue 模型 + upsert 同步 + 查询/同步接口 | ✅ 完成 |
| P4 LLM + 单 Agent | 接上大模型：LLM 客户端 + Issue 分析 Agent，读懂一个 Issue 并输出结构化建议 | ✅ 完成 |
| P5 结构化分析 | 分析结果落库（AnalysisResult 快照表）+ 分析历史/详情查询接口 | ✅ 完成 |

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
        │   └── models.py   # ORM 模型（Repository + Issue + AnalysisResult）
        ├── schemas/        # Pydantic：接口收发数据的"形状"
        │   ├── repos.py    # RepoCreate / RepoResponse
        │   ├── issues.py   # IssueResponse
        │   └── analyses.py # IssueAnalysisOutput / IssueDrafts（P4）+ AnalysisResultResponse / IssueAnalysisResponse（P5）
        ├── api/            # API 层
        │   └── routes/     # APIRouter 路由模块
        │       ├── repos.py    # /api/repos 增删查 + /sync 同步接口
        │       ├── issues.py   # /api/issues 查询接口 + /analyze 分析 + /analyses 历史
        │       └── analyses.py # /api/analyses/{id} 单条分析详情
        ├── services/       # 业务服务层
        │   ├── github/     # GitHub 集成
        │   │   ├── client.py   # GitHubClient：发 HTTP（P3）
        │   │   └── issues.py   # list_issues：拉取真实 Issue（P3）
        │   ├── llm/        # 大模型集成
        │   │   ├── client.py   # LLMClient：OpenAI 兼容 chat 协议（P4）
        │   │   └── prompts.py  # 系统提示词：元规则 + Issue 分析 prompt（P4）
        │   ├── agents/     # Agent 层
        │   │   ├── base.py         # BaseAgent：Agent 抽象基类（P4）
        │   │   └── issue_agent.py  # IssueAgent：Issue 分析 + 规则兜底（P4）
        │   └── repos_sync.py   # sync_repos：upsert 入库（P3-2）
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

### P3 · Day 2：把 Issue 存进数据库（外键 + upsert 同步 + 查询接口）

**背景**：P3-1 建好了取数层（GitHubClient + list_issues），但这只是把数据从 GitHub "拿到 Python 手里"，还不算"落到库里"。这一步补上"入库 + 查询"两边，让数据真正可用。

**做了什么**：

1. **`models.py` 加 `Issue` 模型**：第一个外键关系——
   - `repo_id`：`ForeignKey("repositories.id")` + `index=True`（指向所属仓库）
   - `github_issue_id`：主键（`BigInteger`），GitHub 方的"身份证"
   - `title` / `state` / `created_at` / `author`
   - Repository 里加 `issues`（relationship, back_populates），Issue 加 `repo`——双向关系
2. **`services/repos_sync.py` 加 `sync_repos()`**：核心是 **upsert**（有更新、无插入）——
   - `db.query(Issue).filter(repo_id + github_issue_id).one_or_none()`
   - 查不到 → 新建 `db.add`；查到 → 更新字段
   - 字段映射：GitHub 的 `item["created_at"]` 是字符串 `"…Z"`，用 `datetime.fromisoformat(...replace("Z","+00:00"))` 转成 datetime
3. **`schemas/issues.py` + `api/routes/issues.py`**：查 Issue 的接口
   - `GET /api/issues?repo_id=...`：列出某仓库全部 Issue
   - `GET /api/issues/{issue_id}`：按 github_issue_id 查单条，404/422
4. **`repos.py` 加 `POST /{repo_id}/sync`**：HTTP 同步入口，调 `await sync_repos(db, repo)`
5. **`main.py` 用 lifespan 自动建表**：`@asynccontextmanager` + `FastAPI(lifespan=lifespan)` 在启动时 `Base.metadata.create_all()`——不再手动建表。

**踩过的坑（本轮收获很大）**：

- **① 外键类型不匹配**：`Uuid` 列收到 Python `str` → `AttributeError: 'str' object has no attribute 'hex'`。修复：路由参数 `repo_id: UUID`，FastAPI 自动校验+转换。
- **② `PydanticSchemaGenerationError: BigInteger`**：schema 和路由参数里的类型**必须用 Python 类型**（`BigInteger → int`），不能用 SQLAlchemy 类型。models 层才保留 `BigInteger`。
- **③ `db.get` 是按主键查，不是按任意字段**：`db.get(Issue, repo_id)` 会翻译成 `WHERE github_issue_id = repo_id`——拿 UUID 匹配整数列，类型崩。列出某仓库的 Issue 该用 `db.query(Issue).filter(Issue.repo_id == repo_id).all()`。
- **④ `await db.get(...)` 报 TypeError**：`db.get` 是同步方法返回对象，不是协程，`await` 一个普通对象直接报错。数据库是同步的 → 接口用 `def`；有 `await` 的才用 `async def`。
- **⑤ `asyncio.run()` 不能嵌套**：在 FastAPI 的 async 接口里调 `asyncio.run()` → `RuntimeError: asyncio.run() cannot be called from a running event loop`。已经在一个事件循环里了，直接 `await sync_repos(db, repo)` 即可，不要再"再造跑步机"。
- **⑥ `create_all` 只建缺失表，不升级已有表**：模型结构变了（github_issue_id 从 String 改 BigInteger），旧库的表还是旧结构（`create_all` 跳过已存在表）。开发期直接删库重来（`rm repo_mind.db` 后重启自动重建）；生产期用迁移工具（Alembic）。

**验证**（`/docs` + curl 完整链路，一次性跑通）：

```
POST /api/repos {"name":"Hello-World","owner":"octocat"}  → 200, 拿到 repo id
POST /api/repos/{id}/sync                                 → 200 "同步完成"
GET  /api/issues?repo_id={id}                             → 200, 12 条真实 Issue
POST 再 sync 一次（幂等验证）                               → 条数仍 12, 不重复插入 ✅
GET  /api/issues/99999999                                 → 404
GET  /api/issues/abc                                      → 422（非法数字）
```

**知识点**：外键 relationship、upsert、async def vs def、asyncio.run 事件循环、create_all 幂等、lifespan——见 KNOWLEDGE.md K23-K26。

### P4 · Day 1：LLM 客户端——用 OpenAI 兼容协议接上大模型

**背景**：数据在库里躺着不会自己说话。P4 要接大模型做 Issue 分析 Agent；第一步先打通"发 prompt → 取回 JSON"的管道。

**装了/配了什么**：
- **没装新依赖**：httpx 在 P3 已装，LLM 调用复用它。
- `app/core/config.py` 新增三个配置：`llm_api_key`（默认 None）、`llm_base_url`、`llm_model`；`env_file=("../.env", ".env")` 让根目录和 backend 下的 `.env` 都能读到。
- 根目录 `.env`（已被 gitignore）：`LLM_API_KEY`、`LLM_BASE_URL=https://ark.cn-beijing.volces.com/api/coding/v3`、`LLM_MODEL=deepseek-v4.1-flash-1214`。

**做了什么**：

1. **`app/services/llm/client.py`** 的 `LLMClient`（复用 GitHubClient 分层思路）：
   - `__init__(api_key=None, base_url=None, model=None)`：不传就回落到 `settings`，`base_url.rstrip("/")` 防拼出双斜杠
   - `async def chat_json(system_prompt, user_payload) -> dict`：POST `{base_url}/chat/completions`，请求体含 `model` + `messages`（system/user，user 内容 `json.dumps(..., ensure_ascii=False)`）+ `response_format: {"type": "json_object"}`；从 `choices[0].message.content` 取字符串再 `json.loads`
   - `async def chat_text(system_prompt, user_message) -> str`：同上但不带 `response_format`，直接返回 content 字符串
   - 无 key 降级：`chat_json` 返回 `{}`、`chat_text` 返回 `""`；请求异常也兜底返回空

**踩过的坑**：

- **① `.env` 没被读到**：`env_file=".env"` 相对**启动时的工作目录**找，从 `backend/` 启动时根目录 `.env` 找不到（实测 `LLM_MODEL` 为 `None`）。修复：`env_file=("../.env", ".env")`。
- **② `"message"` 写成单数**：协议字段是复数 `messages`；写错服务端返 400，但外层 `try/except` 兜底返回 `{}`，症状像"没 key 降级"，容易误判。调试时可临时打印 `response.status_code` / `response.text`。
- **③ `base_url` 少了 `/v3`**：客户端固定拼 `{base_url}/chat/completions`，火山方舟 coding 套餐前缀是 `.../api/coding/v3`，少了 `/v3` 服务器返 404 空响应体。不同厂商前缀不同（OpenAI `/v1`、DeepSeek 无版本、方舟通用 `/api/v3`）。
- **④ shell 环境变量优先级高于 `.env`**：系统里导出了旧的 `LLM_BASE_URL`（不带 `/v3`），盖掉了 `.env` 的新值 → 排障时用 `env -u LLM_BASE_URL uv run ...` 或更新系统环境变量。
- **⑤ httpx 不是 SDK**：`client.post(..., json=payload)` 不是 `body=`；响应是 `Response.json()` 返回的 dict，要 `response.json()["choices"][0]["message"]["content"]`，不是 SDK 对象属性 `response.choices[0].message.content`。
- **⑥ `dict[str:Any]` 是切片不是泛型**：冒号写成 `:` 不报错但类型变成 `dict[slice(...)]`，应写逗号 `dict[str, Any]`。

**验证**（脚本实测）：

```
chat_json  -> {'category': 'bug'}    # 返回 dict
chat_text  -> '1+1等于2。'
无 key：chat_json -> {}，chat_text -> ''，不抛异常
```

**知识点**：Chat Completions 协议、结构化输出、密钥安全与无 key 降级——见 KNOWLEDGE.md K27-K32。

### P4 · Day 2：Issue 分析 Agent——把一次 LLM 调用封装成"有规矩的岗位"

**背景**：Day 1 只打通了 LLM 管道。Day 2 把它封装成 Agent：定身份、给 schema、校验输出、坏了有规则兜底，并开放接口调用。

**装了/配了什么**：没装新依赖。

**做了什么**：

1. **`app/schemas/analyses.py`**：`IssueAnalysisOutput`（summary / conclusion / conclusion_reason / category / priority / complexity / suggested_owner / owner_reason / checklist / drafts / confidence，枚举用 `Literal`、置信度 `Field(ge=0, le=1)`）+ `IssueDrafts`。
2. **`app/services/llm/prompts.py`**：`AI_META_RULES_PROMPT`（共用元规则：先结论后 WHY、缺前提降 confidence、不编造、外部写入等人工确认）+ `ISSUE_ANALYSIS_PROMPT`（身份 + 枚举约束 + **完整 JSON 字段结构**）。
3. **`app/services/agents/base.py`**：`BaseAgent(ABC)`，抽象 `async def run(input_data, context) -> dict`，通用 `handle_error`。子类不实现 `run` 实例化即报 `TypeError`。
4. **`app/services/agents/issue_agent.py`**：`IssueAgent(BaseAgent)`——`run` 先算规则兜底，再调 `llm.chat_json`，非空则 `IssueAnalysisOutput.model_validate(...).model_dump()`，空或校验失败/异常 → 返回 fallback；规则版 `_fallback_analysis`（关键词分类/优先级/复杂度、按 state 判结论、模板 checklist、低 confidence 0.4）。
5. **`app/api/routes/issues.py`**：新增 `POST /api/issues/{issue_id}/analyze`（`async def` + 404 判断），把 Issue 字段与 `owner/name` 组装成 input/context 交给 Agent。

**踩过的坑**：

- **① LLM 看不到你的 Pydantic 类**：prompt 只写"返回符合 IssueAnalysisOutput 的结构"，模型没这知识——实测漏了 `summary/suggested_owner/owner_reason`，`drafts.task_breakdown` 还给了数组 → `ValidationError` 被 `except` 吞掉，静默走 fallback。修复：prompt 里写明**所有字段名 + 类型 + 枚举**（附 JSON 样例）。
- **② f-string 里 JSON 花括号**：`f"""... { "summary": ...} ..."""` 中 `{}` 会被当替换字段 → `ValueError: Invalid format specifier`。改为字符串拼接（不用 f-string），或双花括号 `{{ }}` 转义。
- **③ `any()` 参数是 bool**：`any(text.strip() in {...})` → `TypeError: 'bool' object is not iterable`，`in` 已是 bool 直接判断即可。
- **④ 路由 404 漏判**：`db.get(Issue, issue_id)` 找不到时 `issue` 为 None，后续 `issue.repo_id` 会 500 → 先判 None 抛 404。
- **⑤ 字段名不一致**：`_build_drafts` 取 `input_data.get("number")`，但我们的 Issue 没有 number，只有 `github_issue_id` → 输出 "Issue #None"。统一用 `github_issue_id`。
- **⑥ 诊断 LLM 是否真的生效**：不能只看 `confidence`（LLM 自己也可能给 0.4）；看 `summary` 是不是"规则兜底分析结果"格式 / `conclusion_reason` 是否长文。

**验证**（TestClient + 真实网络）：

```
POST /api/repos {"owner":"octocat","name":"Hello-World"} → 200
POST /api/repos/{id}/sync → 200，同步到 21 条 Issue
POST /api/issues/{id}/analyze → 200
  返回 11 个字段齐全：conclusion=关闭 category=Test priority=P3 complexity=S confidence=0.72
  summary 为 LLM 生成的自然语言（非兜底模板）
无 key 模拟（api_key=None）→ 返回规则兜底 dict，字段齐全、confidence=0.4，不抛异常
POST /api/issues/99999999/analyze → 404
POST /api/issues/abc/analyze → 422
```

**知识点**：Agent 四要素、ABC/@abstractmethod、prompt 与 schema 双保险、降级兜底、f-string 花括号——见 KNOWLEDGE.md K33-K36。

### P5 · Day 1：分析结果持久化 + 分析历史接口

**背景**：P4 的 `/analyze` 调完 LLM 就返回，结果不落库——刷新就丢、无法追溯/对比/审计。P5 把每次分析存成一条快照，并开放历史查询。

**没装新依赖**：`JSON` 列类型是 SQLAlchemy 自带；新增一张表对 `create_all` 安全（不用删库）。

**做了什么**：

1. **`app/db/models.py` 新增 `AnalysisResult`**（表 `analysis_results`）：
   - `id`：UUID 主键（`default=uuid.uuid4`）
   - `target_type` / `target_id` / `analysis_type`：多态关联字段，分别建索引（本阶段 `"issue"` / `str(github_issue_id)` / `"issue_analysis"`）
   - `input_snapshot` / `result_json`：`JSON` 列，存当时喂给 Agent 的输入+上下文、以及分析结果 dict
   - `model_name`：当时用的模型名（`issue_agent.llm.model`）
   - `created_at`：`server_default=func.now()`
2. **`app/schemas/analyses.py`**（原 `analysis.py` 改名）：保留 `IssueDrafts` / `IssueAnalysisOutput`，新增 `AnalysisResultResponse`（`from_attributes=True`）和 `IssueAnalysisResponse(analysis_id, result)`。
3. **`app/api/routes/issues.py`**：
   - `POST /{issue_id}/analyze`：拿到 Agent 结果后构造 `AnalysisResult` 落库（`db.add → commit → refresh`），返回 `IssueAnalysisResponse(analysis_id, result)`——响应多了 `analysis_id` 一层（破坏性变更）
   - `GET /{issue_id}/analyses`：按 `target_type == "issue"` + `target_id == str(issue_id)` 过滤、`created_at` 倒序，返回 `list[AnalysisResultResponse]`
4. **`app/api/routes/analyses.py`（新建）**：`GET /{analysis_id}` 按 UUID 主键查单条分析详情，不存在 404；在 `main.py` 以 `prefix="/api/analyses"` 注册 `analyses.router`。

**踩过的坑**：

- **① SQLAlchemy `.filter()` 里不能用 Python 的 `and`**：`A == "issue" and B == x` 会先对表达式求 `bool()` → `TypeError: Boolean value of this clause is not defined`（历史接口 500）。多条件用逗号分隔 `.filter(cond1, cond2)` 或 `and_()`。
- **② 落库漏传字段静默变空**：`AnalysisResult(...)` 没传 `result_json` 时走 `default=dict` 存成 `{}`，`model_name` 是 `None`；历史接口再拿 `{}` 去校验 `IssueAnalysisOutput` 会 `ResponseValidationError`。构造时字段要传齐。
- **③ `JSON` 列读出已是 dict**：对 `result_analysis.result_json` 再 `json.loads()` 会 `TypeError`；直接用即可（ORM 对象靠 `from_attributes` 返回）。
- **④ 注册 router 写错对象**：`main.py` 写成 `include_router(issues.router, prefix="/api/analyses")`，导致 `analyses.py` 的路由没挂上，`/api/analyses/{uuid}` 落到 issues 的 `int` 路由返回 422。
- **⑤ 返回注解和 `response_model` 不一致**：历史接口 `response_model=list[AnalysisResultResponse]`，返回类型注解却写成 `list[IssueAnalysisResponse]`——运行时以 `response_model` 为准能跑，但类型提示会误导，应保持一致。

**验证**（TestClient + 真实 LLM / 无 key 兜底）：

```
POST /api/issues/{id}/analyze 两次 → 200，返回 {analysis_id, result}，两次 analysis_id 不同
GET  /api/issues/{id}/analyses   → 200，2 条倒序（最新在前），含 id/target_type/target_id/
                                   analysis_type/input_snapshot/result_json/model_name/created_at
                                   result_json 是 dict，model_name=deepseek-v4.1-flash-1214
GET  /api/analyses/{analysis_id} → 200，id 匹配
GET  /api/analyses/not-a-uuid    → 422
GET  /api/analyses/{不存在的uuid} → 404
POST /api/issues/99999999/analyze → 404；GET 同 /analyses → 404；GET /api/issues/abc/analyses → 422
无 key（去掉 LLM_API_KEY）→ 兜底结果（confidence=0.4）同样落库、历史可查
```

**知识点**：持久化快照、JSON 列、快照+model_name、append-only vs upsert、多态关联、资源化响应——见 KNOWLEDGE.md K37-K43。