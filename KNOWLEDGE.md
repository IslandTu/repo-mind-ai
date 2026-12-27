# 知识笔记 · Knowledge Notes

> 本文件是随开发过程随记的概念笔记：每一次开发动手前或开发过程中遇到的知识点，都会在这里留一份，供复习与面试准备。
> 目录按阶段组织，与 README 的「开发过程记录」一一对应。

---

## P0 地基阶段

### K1. 虚拟环境为什么存在？

一个 Python 项目要装一堆第三方库（FastAPI、SQLAlchemy……），如果全装进系统 Python，会出现两个问题：

1. **版本冲突**：项目 A 要 `fastapi==0.115`，项目 B 要 `fastapi==1.0`，装一个覆盖另一个。
2. **污染系统环境**：系统里被装了一堆不知道谁需要的东西。

**虚拟环境** = 每个项目一个独立的小房间装自己的依赖，互相看不见。`backend/.venv/` 就是这个房间。

- 以前：`python -m venv .venv` 手动建，还要 `activate` 激活。
- 现在：uv 在 `uv add` / `uv sync` 时自动管理，`uv run` 命令自动用项目的环境，**不用手动激活**。

### K2. 什么是框架（framework）？

后端程序本质只有三件事：**接收 HTTP 请求 → 处理 → 返回响应**。但自动下手做，你要手动处理端口、解析请求格式、拆参数、序列化 JSON、错误处理……这些跟你的业务毫无关系。

**框架 = 别人写好的、替你处理这些网络细节的"壳"**。你只在壳里填空（写业务函数），壳负责把请求送进你的函数、把返回值变成 HTTP 响应。

本项目两个角色：

| 组件 | 角色 | 类比 |
|---|---|---|
| **FastAPI** | 框架本体：路由、参数校验、自动生成 `/docs` | 发动机 |
| **uvicorn** | ASGI 服务器：真正监听端口、跑起来 | 点火启动器 |

### K3. FastAPI 核心概念

**① 包（package）与 `__init__.py`**

Python 里，一个带 `__init__.py` 的文件夹叫**包**。`__init__.py` 可以是空的，它只是告诉 Python「这是一个包，模块之间可以互相引用」，`from app.xxx import yyy` 才能成立。

**② 路由（route）**

HTTP 请求三要素：**方法**（GET / POST / PUT / DELETE）、**路径**（`/api/health`）、**请求体**（POST 时携带的数据）。路由 = 把「方法 + 路径」绑定到你的函数。

```python
@app.get("/api/health")  # 装饰器：登记表，GET /api/health → 调用下面这个函数
def health():
    return {"status": "ok"}
```

**③ 装饰器（decorator）**

`@app.get(...)` 是 Python 装饰器语法——在函数定义前加一行 `@xxx`，表示"给这个函数包一层额外的行为"。FastAPI 用它读取你的函数信息（路径、参数、返回类型）来注册路由、生成文档。

**④ 返回值自动变 JSON**

函数返回 Python dict，FastAPI 自动 `json.dumps` 并设置 `Content-Type: application/json`。你不需要手动序列化。

**⑤ `uvicorn app.main:app` 怎么读**

| 片段 | 含义 |
|---|---|
| `app.main` | 导入路径：`app` 包里的 `main` 模块（即 `app/main.py`） |
| `:` | 分隔符 |
| `app` | 该模块里的变量名（FastAPI 实例） |

组合：去 `app/main.py` 里找名为 `app` 的 FastAPI 实例并启动。`--reload` = 改代码自动重启。

### K4. uv 与 pip / venv 的对应

| 以前（pip + venv） | 现在（uv） | 作用 |
|---|---|---|
| `python -m venv .venv` | `uv add` 时自动创建 `.venv` | 虚拟环境照样有，不用手动管 |
| `requirements.txt` | `pyproject.toml` | 声明"我要哪些依赖" |
| 无 | `uv.lock` | 锁定每个包（含间接依赖）的精确版本，相当于前端的 `package-lock.json` |
| 手动选 Python | `.python-version` | 固定项目用哪个 Python |
| `activate` + `pip install` | `uv add` / `uv sync` / `uv run` | 无需激活，`uv run` 自动用项目环境 |

**uv 三个核心动作：**
- `uv add <包>`：添加新依赖
- `uv sync`：按 `uv.lock` 还原整个环境（新机器只需这一步）
- `uv run <命令>`：在项目 venv 里执行命令

**`uv.lock` 为什么要提交 git？** 有了它，任何机器 `uv sync` 都能装出一模一样的版本，杜绝"我机器能跑你机器跑不了"。

### K5. `requires-python` vs `.python-version`

| | `requires-python` | `.python-version` |
|---|---|---|
| 文件 | `pyproject.toml` | 独立文件 |
| 含义 | 声明项目支持的 Python 版本**范围**（随项目发布） | 指定本机实际**使用**的版本 |

例子：`requires-python = ">=3.13"` 表示 3.13/3.14 都可以；`.python-version` 写 `3.13` 表示这台机器就用 3.13。uv 会检查两者是否一致，不一致会报错（P0 踩过的坑）。

### K6. `/docs` 的 Swagger UI 为什么要去外网拉资源？怎么改成离线？

**现象**：打开 `http://127.0.0.1:8000/docs` 页面是空的/坏的，控制台报：
`GET https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css net::ERR_CONNECTION_RESET`

**为什么？** FastAPI 的 `/docs` 返回的只是一段 HTML **壳（骨架）**，真正的 Swagger UI（接口列表、可点开的 "Try it out"）是浏览器再按壳里的地址去 **CDN** 下载的：

| 默认资源地址（写死在 FastAPI 里） | 用途 |
|---|---|
| `https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css` | 样式 |
| `https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js` | Swagger UI 全部逻辑 |

**FastAPI 为什么默认走 CDN？** 历史选择——库保持轻量：不把前端那几 MB 资源打包进 `fastapi`，需要用文档时临时从 CDN 拉。代价就是：**CDN 在你网络不可达时，`/docs` 就废了**（`ERR_CONNECTION_RESET` = 域名被墙/连接被掐断）。参考项目 dev-flow-ai 也没有处理这个，它只是作者的网络恰好能连上 jsdelivr。

**两个修法：**

- **A（本阶段采用）本地托管**：把 swagger-ui 的 css/js 下载进项目自己的 `backend/app/static/swagger-ui/`，用 `app.mount("/static", StaticFiles(directory=...))` 把该目录"挂载"成我们自己的静态资源地址，再把 `swagger_js_url` / `swagger_css_url` 指向 `/static/swagger-ui/...`。效果：完全离线、随仓库走、任何机器起服务就能看。
- **B（备选）换国内镜像**：把两个 URL 换成 bootcdn / staticfile / npmmirror。一行改动，但照样依赖外网。

**顺带学到的概念：**

1. **静态资源**：不需要后端计算、原样发给浏览器的文件（js / css / 图片）。FastAPI 默认只处理接口路由，静态文件要靠 `StaticFiles` 挂载一个目录来当"文件服务器"。
2. **CDN（内容分发网络）**：把同一份资源布到全球节点，用户就近下载、快且省主站流量。本项目常见玩法就是让浏览器直接去 CDN 拿前端资源。
3. **`app.mount()`**：把一个子路径（如 `/static`）整体交给另一个 ASGI 应用处理（这里是文件服务器）。**不需要装新依赖**：`StaticFiles` 是 Starlette 自带的，随 fastapi 一起装了。
4. **路径别写死**：`uv run uvicorn app.main:app` 的当前工作目录是 `backend/`，但更稳的写法是 `Path(__file__).parent / "static"`——相对 `main.py` 自己所在位置定位，跟你在哪个目录启动无关。
5. **踩坑（实测）：`FastAPI()` 构造器不接受 `swagger_js_url` / `swagger_css_url`**！（fastapi 0.165.1 直接报 `TypeError: FastAPI.__init__() got an unexpected keyword argument 'swagger_js_url'`）这两个参数只暴露在 `fastapi.openapi.docs.get_swagger_ui_html()` 上。落地姿势：`FastAPI(docs_url=None)` 关掉自带的 /docs，自己写一条 `@app.get("/docs", include_in_schema=False)` 路由，调用 `get_swagger_ui_html(openapi_url=app.openapi_url, swagger_js_url="/static/swagger-ui/swagger-ui-bundle.js", swagger_css_url="/static/swagger-ui/swagger-ui.css")`。
6. **ReDoc 同理，而且隐藏外网依赖更多**：FastAPI 的另一个文档页 `/redoc` 默认也从 jsdelivr 加载 `redoc.standalone.js`，同时它默认加载 **Google Fonts**（`fonts.googleapis.com`，国内也不稳），favicon 还默认指向 `fastapi.tiangolo.com`。离线处理三件套：
   - `FastAPI(redoc_url=None)` 关掉默认页；
   - 自写 `/redoc` 路由调 `get_redoc_html(redoc_js_url="/static/redoc/redoc.standalone.js", with_google_fonts=False, redoc_favicon_url="")`；
   - `with_google_fonts=False` 关字体、`redoc_favicon_url=""` 清 favicon，做到 `/docs`、`/redoc` 全部零外网引用。
   - Swagger UI 侧的 favicon 同理：`swagger_favicon_url=""`。

### K7. bash / Git Bash / 命令行，到底谁是谁？

**现象源头**：下载 Swagger UI 时，同一串命令在 PowerShell 报错、在 Git Bash 里就能正常跑——为什么会有两种"命令行"？其实这里混着三个不同的东西。

**三样东西分开看：**

1. **内核 vs shell（外壳）**：操作系统底层是**内核**（管硬件、进程这些资源），内核没法被人直接打字指挥，于是有个"翻译官"程序叫 **shell**。你敲的命令由 shell 读进来、解释、翻译成内核能执行的动作。
2. **shell 有好几个，各有名字**：
   - Linux / Mac 默认 shell 叫 **bash**（Bourne Again Shell，语法最普及、免费）。
   - Windows 自带两个：**cmd.exe**（老古董）和 **PowerShell**（微软新一代，对象化、语法不同）。
   - bash 本是 Linux / Unix 世界的产物，Windows 上要装环境才能用。
3. **Git Bash = "Git 送的 bash"**：因为 Git 是 Linux / Unix 系工具，它在 Windows 上安装时**顺带打包了一个 bash**（模拟 Unix 环境，让 `ls`、`mkdir -p`、真 `curl` 这些 Unix 命令在 Windows 也能跑）。**Git Bash ≠ Git 的功能**——git 是版本控制软件，bash 是命令行解释器，两码事，只是恰好 Git 的 Windows 安装包附带了这个 bash 而已。

**命令 vs shell**：`ls`、`cd`、`curl` 是**命令**（很多还是独立的小程序）；shell 的职责是"读你敲的一行字 → 拆开 → 找到对应的程序 → 执行"。所以同一条 `curl`，在 Git Bash 是真 curl，在 PowerShell 里却被"别名"偷换成了微软的 `Invoke-WebRequest`——这就是你刚才报错的根源；加 `.exe` 写成 `curl.exe` 就是点名要那个真程序。

**"bash 脚本"又是什么？** 把一串 bash 命令按顺序写进一个以 `.sh` 结尾的文件，然后一次执行，这个文件就叫 shell 脚本（bash 脚本）。

**一句话**：bash 不是 git 的东西，也不是"脚本命令"本身。bash 是一种 **shell（命令行解释器程序）**；Git Bash 只是够着放在 Windows 上的一个 bash，方便你用 Unix 风格的命令。

### K8. `include_in_schema=False` 是干什么的？

**背景：FastAPI 会自动生成"接口清单"（OpenAPI schema）**。每写一条 `@app.get(...)` 路由，FastAPI 都会自动把它登记进 `/openapi.json`——里面记录每个接口的方法、路径、参数、返回类型等。**Swagger UI（/docs）和 ReDoc（/redoc）都是读取这份 JSON 来渲染页面的**。

**`include_in_schema=False` 的意思是"这个接口别进清单，但照样能用"**（实测：加了它的 `/docs`、`/redoc` 不在 `/openapi.json` 里，访问仍返回 200）：

- **不影响路由本身**：请求照常命中、正常返回。
- **只影响文档**：`/openapi.json`、以及 /docs、/redoc 页面里都看不到它。

**为什么我们的 `/docs` 路由自己必须排除？**
- `/docs` 路由本身也是一个接口（返回 Swagger UI 的 HTML 页面）。
- 若不加排除，清单里就会多出 `GET /docs` 这条——可 `/docs` 恰恰是拿来展示清单的页面，等于"清单把自己也登记进去了"，即噪音又是逻辑上的套娃。
- 它本质是开发期说明页，不是业务 API，不该出现在对外文档里。

**常见用途**：把**不属于业务接口**的东西藏出文档——文档页本身（`/docs`、`/redoc`、`/openapi.json`）、内部健康检查、调试接口。对比区分：
- `include_in_schema=False` = 单个接口不入清单，但还能访问；
- `docs_url=None` = 整页关闭自带的 /docs（我们配了它来自写 /docs 路由，K6）。
- 两者是**不同维度**：一个管"进不进清单"，一个管"开不开整页"。

### K9. `@app.get()` 与 `app.mount()`：两种"路由"有什么不同？

两个都注册进了 `app.routes`（打印路由列表时能看到 `/static` 也躺在里面），但它们是**两种不同的路由类型**：

| | `@app.get("/api/health")` | `app.mount("/static", StaticFiles(...))` |
|---|---|---|
| 类型 | **路径操作**（path operation） | **挂载子应用**（mounted sub-app） |
| 背后是什么 | 绑定你的一个 Python 函数 | 把整个 `/static` 前缀整体交给**另一个 App** 处理 |
| 出现在 OpenAPI 清单？ | ✅ | ❌（K8 那套文档逻辑不适用） |
| 参数校验 / 依赖注入 / JSON 序列化 | ✅ 有 | ❌ 没有（原样发文件） |
| 方法 | 明确区分（GET/POST/...） | 不区分，任何方法都交给子应用 |
| URL | 固定的一条路径 | `/static` 后面可以接**任意子路径** |

**为什么这么设计？** 接口路由做的是"业务逻辑"：收到请求 → 校验 → 算 → 返回，所以需要函数、校验、序列化这套。挂载做的是"整段转交"：把一个 URL 前缀整体租给另一个应用（`StaticFiles` 是个文件服务器小应用），让它自己处理剩余路径。FastAPI 本身也是 ASGI 应用，理论上也能 `app.mount("/sub", another_fastapi_app)`——嵌套 API / 微服务才用得上，先知道有这回事。

---

## P1 数据层

### K10. 为什么要用 ORM？SQLAlchemy 是什么？

数据库里存的是**表、行、列**；Python 代码里是**类、对象、属性**。这两套世界是脱节的——数据库不认识你的 Python 对象，你也不想手写 SQL 字符串。

**ORM（Object-Relational Mapping，对象关系映射）= 中间的翻译官**：

| 数据库 | Python ORM | 例子 |
|---|---|---|
| 表（table） | 类（class） | `class Repository` |
| 行（row） | 对象实例 | `repo = Repository(name="...")` |
| 列（column） | 类属性 | `id: Mapped[int]` |
| 主键 / 唯一 / 索引 | `mapped_column` 参数 | `primary_key=True` |

好处：操作数据库时**操作对象而不是写 SQL**；换数据库不用改业务代码（同一套代码连 SQLite / PostgreSQL 都行）。

**SQLAlchemy 是整个数据层的最底层组件**：它负责"Python 对象 ↔ 数据库行"的翻译，以及连接管理。本项目用它 + SQLite。

### K11. SQLAlchemy 三件套：engine / SessionLocal / get_db

| 组件 | 是什么 | 何时用 |
|---|---|---|
| **engine** | 连接池：应用跟数据库对话的入口 | 启动时创建**一次**，管理连接 |
| **SessionLocal** | 会话工厂（不是会话本身） | 每次请求调 `SessionLocal()` 拿**一个新会话** |
| **get_db()** | FastAPI 的依赖注入函数 | 路由里 `db: Session = Depends(get_db)` |

**为什么 Session 不能全局共用？** Session 内部有"脏跟踪"（记录你改过哪些对象，提交时一起刷进库）。如果多个请求共用一个，一个请求的改动会串到另一个请求——所以每次请求都要新建。

**`get_db()` 为什么是个生成器、还要 try/finally？**

```python
def get_db():
    db = SessionLocal()
    try:
        yield db        # 把"唯一一个会话"交给路由用
    finally:
        db.close()      # 路由用完(或抛异常)必然执行——保证连接不泄漏
```

`finally` 的妙处：**无论路由正常返回还是中途抛异常，会话都会被关掉**。FastAPI 的 `Depends(get_db)` 会自动调用 `next()` 拿 yield 出的 db、用完后再让生成器走完 finally。这就是"路由不需要记着关数据库"的秘诀。

### K12. `Mapped[...]` vs `mapped_column(...)`，以及 Base 继承

**`Mapped[...]` 是类型标注，`mapped_column(...)` 是列定义**——两回事：

```python
id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
#    ^^^^^^^^^^^^^^^^   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#   ① 类型标注(说这列是啥，给人和工具看的)      ② 列定义(设主键/默认值/约束/索引，给数据库看的)
```

- `Mapped[str]`：告诉 Python（和 SQLAlchemy）这列的类型。SQLAlchemy 用它推断该用 `String`、`Integer` 还是别的。给 IDE 的类型提示用。
- `mapped_column(...)`：真正的数据库列设置——主键、可空、唯一、索引、默认值。可以只写 `Mapped[str]` 不写 `mapped_column`，SQLAlchemy 会推断默认列设置；但想设主键/约束就必须配上它。

**补充细节（2026-12-24 再问时补全）：**

- **可空性也能从标注推断**：`Mapped[str]` 默认 `nullable=False`，`Mapped[str | None]` 默认 `nullable=True`；显式写 `nullable=True/False` 会覆盖推断值。
- **省略的后果**：
  - 只写 `name: Mapped[str]` → 自动推断成普通 `String` 列（无主键/索引/默认值）。
  - 两个都不写 → 该属性不会成为表的一列，SQLAlchemy 直接忽略。
  - 只写 `mapped_column(...)` 不写 `Mapped[...]` → 老式风格，丢失类型安全，2.0 不推荐。
- **`Mapped` 是 SQLAlchemy 2.0 typed declarative 的写法**，老写法 `Column(Integer, primary_key=True)` 没有类型标注，IDE 不知道 `repo.id` 的类型。运行时 `Repository.id` 访问到的是 `InstrumentedAttribute`，而类型检查器把它当 `Mapped[uuid.UUID]`，所以 `repo.id` 被推断为 `uuid.UUID`。
- **与 `relationship` 对比**：`issues: Mapped[list["Issue"]] = relationship(...)`——左边仍是 `Mapped` 类型标注，右边是 `relationship` 而不是 `mapped_column`，因为它定义的是表之间的关系、不是列。印证了分工：`Mapped` 只说类型，右边说"这东西是什么"。

**为什么要 `class Repository(Base):`？**

`Base(DeclarativeBase)` 是 SQLAlchemy 的"登记处"。它用**元类（metaclass）魔法**：当你定义一个继承它的子类时，自动扫描类属性，发现 `Mapped[...]` 就注册成一张表的列。最后 `Base.metadata.create_all(engine)` 就知道要建哪些表。

不继承 `Base` 的类对 SQLAlchemy 来说只是普通 Python 类——不会被建表。

### K13. `uuid.uuid4`（函数体）vs `uuid.uuid4()`（调用）——可怕的默认值坑

```python
id: Mapped[uuid.UUID] = mapped_column(... , default=uuid.uuid4)      # ✅ 每次插入都重新生成
id: Mapped[uuid.UUID] = mapped_column(... , default=uuid.uuid4())    # ❌ 只求值一次, 所有行同一 id
```

- `default=uuid.uuid4`（不带括号）：传的是**函数本身**，SQLAlchemy 在每次插入新行时才调用它 → 每行一个不同 UUID。
- `default=uuid.uuid4()`（带括号）：在**定义模型时**就调用了，产出一个固定的 UUID 对象 → 所有行都是同一个 id！这是经典的"可变默认值"坑（Python 函数默认参数的兄弟问题）。

> 延伸：如果默认值是可变对象（比如 `list`），直接写 `default=[]`（空列表对象）比 `default=list`（工厂）也更危险——同理会共享同一个对象。规则：**默认值传"能产生值的工厂函数"，而不是值本身**。

### K14. `server_default` vs `default`（default 各种变体的区分）

| 写法 | 什么时候取值 | 谁填的 |
|---|---|---|
| `default=func.now()` | Python 端插入时 | ORM 生成 SQL 前调用 |
| `server_default=func.now()` | 数据库端 | 建表 DDL 里带 DEFAULT，落库时数据库填 |
| `onupdate=func.now()` | 更新行时 | ORM 生成 UPDATE SQL 时 |

本项目 `created_at` 用了 `server_default`：让数据库管时间，即使绕过 ORM 直接插 SQL，时间也会自动填上。

### K15. UUID vs 自增整数做主键

| | 自增整数（`id: Mapped[int]`） | UUID（`id: Mapped[uuid.UUID]`） |
|---|---|---|
| 优势 | 小、快、可预测 | 全局唯一、分布式友好、不会暴露记录数 |
| 劣势 | 跨库合并会撞、暴露记录条数 | 大一点、不可预测、调试不便 |
| 本项目 | — | ✅ 同参考项目，预留给跨系统合并 |

面试常问"你为什么不用自增整数？"——答：微服务/跨系统场景，自增整数在多个服务各自计数时会产生重复 id，而 UUID 全局唯一，天然适合分布式的数据合并。

---

## P2 API 层

### K16. 三层分层：models / schemas / routes 各干各的

参考项目把"数据"拆成三层文件，职责完全分离：

| 层 | 文件 | 管什么 | 类比 |
|---|---|---|---|
| **models** | `app/db/models.py` | 数据库表**怎么存**（列/主键/索引） | 仓库的账本 |
| **schemas** | `app/schemas/*.py` | 接口收发数据的**形状**（校验入参/过滤出参） | 门卫查身份证 |
| **routes** | `app/api/routes/*.py` | URL 对应什么**逻辑**（路由绑定函数） | 前台接待员 |

**核心教训（P2 实际踩的坑）**：`schemas` 和 `models` 是两个世界，`db.add()` 只认识 models（ORM 对象），不认识 schemas（Pydantic 对象）。中间必须做一次转换：

```python
# 请求进来了 — payload 是 RepoCreate（Pydantic）
repo = Repository(name=payload.name, owner=payload.owner)  # 快递单 → 入库对象
db.add(repo)   # 现在 add 的是 ORM 对象，OK
```

**为什么分开？** ORM 对象塞满了数据库细节（`id`、`created_at`），不想全部吐给前端；前端传来的字段也不想全存进库。中间加一层"翻译"，两边各管各的。

### K17. `APIRouter` vs `FastAPI`：为什么每个模块都用 `router = APIRouter()`

| | `FastAPI()` | `APIRouter()` |
|---|---|---|
| 是什么 | 整个应用 | 一个"路由组件" |
| 放哪 | `main.py` 一个 | 每个业务模块一个 |
| 能不能 include | 启动入口 | 被 `app.include_router()` 挂载 |

```python
# 每个路由模块开头：
router = APIRouter()

@router.post("")            # 注意：空字符串路径
def create_repo(...): ...

# main.py 统一挂载：
app.include_router(repos.router, prefix="/api/repos", tags=["repos"])
```

**P2 踩的坑**：`prefix` 会自动拼在 router 内**每条**路径前面。我如果 router 内写死 `/api/repos`，实际 URL 就变 `/api/repos/api/repos`。所以 router 内要写**相对 prefix 的路径**：
- 对应前缀本身（列表/创建）→ `""`（空字符串）
- 对应前缀之下（单个操作）→ `"/{repo_id}"`

**`prefix` / `tags` 各管什么**：prefix 统一加 URL 前缀；tags 在 /docs 里按标签分组显示（`repos`、`issues`…）。

### K18. `db.get()` vs `db.query().filter()`：查单个记录的正解

P2 最隐蔽的坑——**`.filter()` 返回的不是记录，是 Query 对象**：

```python
repo = db.query(Repository).filter(Repository.id == repo_id)  # ← 错！这是"还没执行的查询"
if not repo:   # ← Query 对象永远 truthy, 这个 404 永远不触发
```

正确写法两选一：

```python
# 写法一（SQLAlchemy 2.0 推荐·最简洁）：按主键查
repo = db.get(Repository, repo_id)

# 写法二（等价的"传统 QR"）：必须 .first() 才拿记录
repo = db.query(Repository).filter(Repository.id == repo_id).first()

if repo is None:              # 意识到"可能查不到"用 None 判断
    raise HTTPException(status_code=404, detail="仓库不存在")
```

**一个连锁坑**：`repo_id` 不写类型注解 `repo_id: UUID` 时，FastAPI 把它当**字符串**传进来 → 喂给 `Uuid` 列 → `AttributeError: 'str' object has no attribute 'hex'`。写上 `: UUID` 注解后，FastAPI 自动校验（非法 UUID 返回 422）并转成 UUID 类型。

### K19. 状态码速查：HTTPException 与 status_code

P2 里我们自己抛了 404，FastAPI 自动抛了 422，DELETE 指定了 204——三个状态码都值得记住：

| 状态码 | 含义 | 谁抛的 | 什么时候 |
|---|---|---|---|
| **200** | 成功，带响应体 | 默认 | GET/POST 成功 |
| **204** | 成功，**无**响应体 | `status_code=204` | 删除成功（Rest 惯例） |
| **404** | 找不到资源 | `raise HTTPException(404, ...)` | 查 id 不存在 |
| **422** | 参数校验失败 | FastAPI 自动 | 类型不匹配、缺字段（如非法 UUID） |

`HTTPException` 是什么：FastAPI 内置的"中断请求 + 返回标准错误"机制。`raise` 它后面的代码不执行，响应体统一为 `{"detail": "...你写的文案"}`。这是 FastAPI 推荐的错误处理姿势，不用自己拼 JSON。

---

## P3 GitHub 集成

### K20. httpx vs requests：为什么异步项目选 httpx

`requests` 是全 Python 世界最常用的 HTTP 库，但它有个致命短板——**同步**。发一个请求时整个线程卡住等响应，期间啥也干不了。而 FastAPI 是 async 应用，一个接口里慢慢等 GitHub 响应时，其他请求需要继续被处理。

**httpx 是 requests 的"异步孪生兄弟"**：API 几乎一样，但支持 `async/await`。选型的核心思维：**你的应用是异步的，HTTP 客户端也要是异步的**，否则一个慢请求会阻塞整条事件循环（事件循环 = 应用处理请求的主线程，卡住 = 所有人排队）。

```python
# 同步（requests，阻塞）
response = requests.get(url)          # 这行不返回，后面全部停滞

# 异步（httpx，后台等待）
async with httpx.AsyncClient() as client:     # 自动管理连接池
    response = await client.get(url, params={...})   # 等的时候其他请求照常处理
```

`async with`：请求结束自动释放连接，不会泄漏。`response.raise_for_status()`：4xx/5xx 直接抛异常，不用调用方自己 if 判断。

### K21. GitHub REST API：URL 就是资源的地址

GitHub 对公开仓库开放 REST API，核心心智：**"URL 描述资源，方法描述操作"**。

| URL | 返回 |
|---|---|
| `GET /repos/{owner}/{repo}/issues` | Issue 列表 |
| `GET /repos/{owner}/{repo}/pulls` | PR 列表 |
| `GET /repos/{owner}/{repo}/actions/runs` | CI 记录 |

**最经典的坑（P3 实测）**：GitHub 把 **PR 实现成一种"特殊的 Issue"**（内部共享同一套编号），所以 `/issues` 返回的列表里**混进 PR**。判断方法：PR 条目身上会带 `pull_request` 字段，真 Issue 没有。

```python
return [i for i in items if "pull_request" not in i]  # 过滤掉 PR，只留真 Issue
```

### K22. GitHubClient 的"三件式"设计

参考项目和我们的 `client.py` 都遵循一个"三层分离"：

| 层 | 文件 | 只管一件事 | 类比 |
|---|---|---|---|
| 客户端 | `github/client.py` | 发 HTTP（拼 URL、带头、取 JSON） | 快递员 |
| 加载器 | `github/issues.py` | 组织参数、调用 client、过滤结果 | 采购员 |
| 同步服务 | `repos_sync.py` | 连数据库，upsert 入库 | 仓库管理员 |

**请求头的三件事**（`_headers()` 里那三行都是干什么的）：

1. `Accept: application/vnd.github+json` — 声明"我要官方 JSON 格式"。
2. `X-GitHub-Api-Version: 2022-11-28` — 锁定 API 版本。GitHub API 会演进，不锁将来行为可能变；锁了保证稳定性。
3. `Authorization: Bearer <token>` — 私有仓库认证。公开仓库可选，但要 `if self.token` 判断后再加，别传 None。

核心思想：**"网络"和"业务"解耦**——以后要接 Gitee / 企业版 GitHub，只需要换 client 的 base_url 或实现一个新 client，上层 loader 不用动。

### K23. 外键（ForeignKey）+ relationship：让两张表"有关系"

**外键** = 在子表存一列(父表的主键)，表示"这条记录属于哪条"。`Issue` 属于某个 `Repository`：

```python
class Issue(Base):
    repo_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("repositories.id"),  # 指向 repositories 表的 id 列
        index=True,                      # 按 repo 查 issue 很频繁，建索引
    )
```

- 数据库层面：`repo_id` 的值必须是 `repositories` 里真实存在的某行 id，否则数据库拒绝（引用完整性）。
- **只有外键列还不够**——要真正"方便地拿关系"，加 `relationship()`：

```python
# Repository 类内:
issues: Mapped[list["Issue"]] = relationship(back_populates="repo")
# Issue 类内:
repo: Mapped["Repository"] = relationship(back_populates="issues")
```

`back_populates` 建立"双向关系"：`repo.issues` 拿到这个仓库的所有 Issue，`issue.repo` 拿所属仓库。字符串 `"Issue"` / `"Repository"` 是"延迟引用"（类还没定义完也能写）。

### K24. upsert（有更新、无插入）：GitHub 同步的核心模式

GitHub 上的 Issue 会变（标题改、状态改、评论涨）。同步不能每次都"删了重建"（丢数据），也不能每次都"重复插入"（全是重复）。正确做法是 upsert：

```python
# ① 先按"同一把钥匙"查本地有没有：repo_id + github_issue_id
issue = db.query(Issue).filter(
    Issue.repo_id == repo.id,
    Issue.github_issue_id == item.get("id"),   # GitHub 方的身份证
).one_or_none()  # 找到 1 条返回, 0 条返回 None, 多条抛异常

if issue is None:        # ② 没有 → Insert（新建）
    issue = Issue(...);  db.add(issue)
else:                    # ③ 有 → Update（更新字段）
    issue.title = item.get("title")
    issue.state = item.get("state")
```

**识别"同一条"的钥匙**：不要用本地 UUID `id`（每次生成不同），要用**远端稳定 id** `github_issue_id`（GitHub 世界的身份证，跨次同步不变）。

**验证 upsert 写对没**：同步两次，第二次条数不应变——"有的更新、没的插入"，绝不重复。我们的实测：两次同步都是 12 条 ✅。

### K25. `async def` vs `def`：为什么数据库接口用 `def`

FastAPI 接口用 `def` 还是 `async def`，取决于**函数里的操作是同步还是异步**：

| 函数里的操作 | 该用 | 原因 |
|---|---|---|
| 调 `db.query` / `db.get`（同步数据库） | `def` | SQLAlchemy Session 是同步的，没有 `await` |
| 调 `httpx` async 客户端 | `async def` | 需要 `await client.get(...)` 等网络 |
| 两者混在一起 | `async def` | 有 `await` 就必须 async；同步部分直接调用即可 |

**判断法则**：有 `await` 就必须 `async def`；全是同步操作就 `def`。

- `def` 接口：FastAPI 放进**线程池**并发执行，不阻塞事件循环。
- `async def` 接口：直接在事件循环上跑，适合 IO-bound 的真正异步代码。

**`sync_repos` 为什么是 async**：它内部 `await list_issues`（httpx 网络调用）→ 必须 async。路由接口调它 → 也得 async → `await sync_repos(db, repo)`。

> 小坑：我们早期把接口误写成 `async def` 却对同步的 `db.get` 用 `await`，运行时报 `TypeError: object Repository can't be used in 'await' expression`——因为 `db.get` 返回的是对象不是协程。

### K26. `asyncio.run()` 与事件循环：别在"跑步机上再造跑步机"

`asyncio.run()` 是**入口函数**，职责：创建新事件循环 → 跑协程到结束 → 关闭循环。它**只能从最外层调用**（通常 `if __name__ == "__main__": asyncio.run(main())`）。

**致命错误**：在 FastAPI 的 `async def` 接口内部调 `asyncio.run(...)`——因为 FastAPI/uvicorn **启动时就已经建好了一个事件循环**，你的 `async def` 函数正在那个循环上跑，再调 `asyncio.run` 就是在"运行中的事件循环里再开跑步机"，直接报：

```
RuntimeError: asyncio.run() cannot be called from a running event loop
```

**正确姿势**：既然已经在事件循环里了，**直接 `await` 协程**就够了，不要再造跑步机：

```python
await sync_repos(db, repo)   # ✅ 已经在事件循环里
# asyncio.run(sync_repos(db, repo))  # ❌ 再造事件循环, 崩
```

**口诀**：`asyncio.run` 只在程序最外层用一次；在异步函数内部想等一个协程，就用 `await`——它才是"在已有跑步机上等结果"的方式。

---

## P4 LLM 与单 Agent

### K27. LLM 的统一接口：OpenAI 兼容的 /chat/completions

几乎所有大模型厂商都实现了同一套 HTTP 协议，叫 **Chat Completions**：

```
POST {base_url}/chat/completions
Body: {
  "model": "模型名",
  "messages": [
    {"role": "system", "content": "定义身份与规则"},
    {"role": "user",   "content": "给模型的数据/问题"},
  ],
}
响应: { "choices": [ { "message": { "content": "模型回复文本" } } ] }
```

**这招的价值**：只要实现 OpenAI 兼容协议，换厂商只改三个值——`base_url` / `api_key` / `model`（DeepSeek、OpenAI、智谱、Kimi、Ollama 都长同一个"插头"）。所以 LLM 配置一定是三个独立字段，而不是写死一个厂商。

**messages 里三个角色**：
- `system`：定义模型身份和规则（"你是 Issue 分析 Agent，只输出 JSON"）。
- `user`：放真实数据/问题。
- `assistant`：多轮对话里历史回复（Agent 单次分析用不到）。

### K28. 结构化输出：让 LLM 返回"程序能判定的数据"

模型默认输出自然语言，答案藏在散文里没法直接 else 判断。要数据，两招并用：

1. 请求体加 `"response_format": {"type": "json_object"}`——要求模型只输出合法 JSON。
2. **system prompt 里强调约束**：只返回符合某结构的 JSON、不要 Markdown、不要代码块包裹、不要多余解释。

数据怎么送给它：把字典 `json.dumps(payload, ensure_ascii=False)` 成字符串塞进 user（`ensure_ascii=False` 保住中文）。

拿到响应后 `json.dumps` 出的字符串 `json.loads()` 回 dict → 再用 Pydantic 校验（Day 2 的 `IssueAnalysisOutput`）。这条链路就是"**结构化输出**"：模型的自由文本 → 程序可判定的数据结构。

### K29. 密钥安全三层：settings 读配置（复习 P1/P3）

- 密钥绝不写死在代码里。pydantic-settings 按 **环境变量 > .env > 代码默认值** 三层取。
- `.env` 已在仓库 `.gitignore` 忽略（`.env`、`.env.*`），放心把 key 放进去。
- **无 key 也要能跑**：LLM 客户端在没配 key 时优雅降级（`chat_json` 返回 `{}`、`chat_text` 返回 `""`），代码逻辑不炸，方便没 key 的机器开发和测试。

### K30. "一次 LLM 调用"就是一次 HTTP 往返（复用 P3）

LLM 客户端和 GitHubClient 本质一模一样：

```python
async with httpx.AsyncClient(timeout=60) as client:
    response = await client.post(url, headers={"Authorization": f"Bearer {key}"}, json=payload)
    response.raise_for_status()
    return json.loads(response.json()["choices"][0]["message"]["content"])
```

区别只在于：请求体固定为 `/chat/completions` 协议（model/messages），响应落在 `choices[0].message.content` 里。核心思维没变——**async 环境不能阻塞事件循环（K20），网络与业务解耦（K22）**。

### K31. base_url 是"固定路径之前的前缀"——各厂商怎么写

客户端固定拼 `{base_url}/chat/completions`，所以 `base_url` 必须包含平台文档里的完整前缀（常带版本段）：

| 厂商 | base_url |
|---|---|
| OpenAI | `https://api.openai.com/v1` |
| DeepSeek | `https://api.deepseek.com`（也接受 `/v1`） |
| 火山方舟通用 | `https://ark.cn-beijing.volces.com/api/v3` |
| 火山方舟 coding 套餐 | `https://ark.cn-beijing.volces.com/api/coding/v3` |

少写 `/v3` 会得到 **404 + 空响应体**（路由不存在）。另外协议字段是 **`messages`**（复数），写成 `message` 会 400。

### K32. 配置排障与"兜底静默"的坑

这次实测踩到的三个配置细节：

1. **`env_file=".env"` 相对启动目录**：从 `backend/` 启动时根目录 `.env` 读不到。解决：`env_file=("../.env", ".env")`（pydantic-settings 支持多路径，后者覆盖前者）。
2. **shell 环境变量优先级最高**：系统里旧的 `LLM_BASE_URL` 会盖掉 `.env` 的新值（三层优先级：环境变量 > .env > 代码默认值）。排障时可用 `env -u LLM_BASE_URL uv run ...` 临时去掉某个变量验证；或更新系统环境变量。
3. **宽泛 try/except 会吞掉报错**：`chat_json` 兜底 `return {}` 让 400/404/拼写错都伪装成"没 key 降级"，排查时应临时打印 `response.status_code` / `response.text`，定位后再恢复兜底。

另复习：`httpx` 不是 OpenAI SDK——传请求体用 `json=`（不是 `body=`），响应要从 `response.json()["choices"][0]["message"]["content"]` 取，不是对象属性。类型注解 `dict[str, Any]` 用逗号，写成冒号 `dict[str:Any]` 是切片且不报错。

### K33. Agent 是什么？= 围绕一次 LLM 调用的"完整岗位封装"

裸调 LLM 只是"会说话的翻译官"；Agent 多了四样东西：

| 组成 | 作用 | 本项目落点 |
|---|---|---|
| 身份/规则 | system prompt 定义角色、约束、输出格式 | `services/llm/prompts.py` |
| 统一入口 | 只暴露 `run(input_data, context) -> dict` | `BaseAgent` / `IssueAgent.run` |
| 结构化校验 | LLM 返回 dict 用 Pydantic 校验（Literal 枚举、范围） | `IssueAnalysisOutput.model_validate` |
| 降级兜底 | LLM 没 key/超时/输出乱 → 规则引擎给合法结果 | `_fallback_analysis` |

为什么收成一个类：P7 多 Agent 时 PR/CI/周报 Agent 都长同一张脸（继承 `BaseAgent`），调度器可统一调用。

### K34. 抽象基类 ABC + @abstractmethod

```python
class BaseAgent(ABC):
    name: str
    description: str
    available_tools: list[str]

    @abstractmethod
    async def run(self, input_data: dict, context: dict) -> dict: ...
```

- `@abstractmethod` 强制子类实现 `run`；忘了写，`IssueAgent()` 实例化时直接 `TypeError: Can't instantiate abstract class`——错误提前到"一出生"。
- 子类记得给类属性赋值（`name` / `description` / `available_tools`），否则 `handle_error` 里 `self.name` 会 AttributeError。

### K35. 双保险：Prompt 描述 schema + Pydantic 校验

**关键认知：LLM 看不到你的 Pydantic 类**。prompt 里只写"返回符合 IssueAnalysisOutput 的结构"没用——模型只认 prompt 里写出来的字。实测模型漏了 `summary/suggested_owner/owner_reason`，还把 `drafts.task_breakdown` 给了数组类型 → `ValidationError` → 被兜底吞掉（症状像"没 key"）。

正确做法：
1. prompt 里明确写出**完整字段名、类型、枚举、是否必填**（给一个 JSON 示例骨架）；
2. Pydantic 用 `Literal` / `Field(ge=0, le=1)` 在出口拦住仍然填错/缺失的输出；
3. 校验失败 → 回落 fallback，接口不崩。

排查"LLM 是否真生效"：别只看 `confidence`（模型也可能给 0.4）；看 `summary` 是否落兜底模板（"规则兜底分析结果"）、`conclusion_reason` 是否长文。

### K36. 降级兜底 + 几个 Python 小坑

**兜底策略**：`run` 先算规则版 fallback，再尝试 LLM；`if not llm_output` 或 `model_validate` 抛异常 → 返回 fallback。规则版基于标题关键词分类、按 state 判结论、模板 checklist、confidence 固定低分。**"LLM 是增强，不是命脉"**——AI 功能要优雅降级，不把外部服务当单点依赖。

小坑：

1. **f-string 里的 `{}`**：`f"""... {"summary": ...} ..."""` 会把花括号当替换字段 → `ValueError: Invalid format specifier`。含 JSON 示例的 prompt 别用 f-string，用 `AI_META_RULES_PROMPT + """..."""` 拼接（或 `{{ }}` 转义）。
2. **`any()` 要可迭代**：`any(x in {...})` 里 `in` 已是 bool，`any(bool)` → `TypeError: 'bool' object is not iterable`；直接写 `x in {...}`。
3. **`dict.get` 字段名对齐**：input_data 用 `github_issue_id`，代码里却取 `number` → 拼出 "Issue #None"。

---

## P5 结构化分析（持久化与分析历史）

### K37. 为什么要持久化分析结果？

P4 的 `/analyze` 是"一次性"的：调一次 LLM，把 JSON 返回给客户端，**什么都没留下**。问题：

- **贵且慢**：每次都重新调模型（token 花钱、等几秒），刷新页面就丢了；
- **不可追溯**：昨天分析出的结论是什么？当时为什么这么判？无从查证；
- **不可对比**：换了 prompt / 换了模型 / 换了 Issue 内容，无法比较前后差异；
- **不可审计**：AI 给出的建议进了团队流程，总得留个"谁在什么输入下说了什么"的底。

**持久化的本质是把一次分析变成一条"快照记录"**：调用一次 = 往 `analysis_results` 表插一行。之后的查询、历史、对比、评测都建立在这张表上（P9 评测也会读它）。

### K38. JSON 列：把"会变的结构化数据"存进关系库

`result_json`（模型输出）和 `input_snapshot`（输入快照）都是**嵌套 dict**，字段还会随 prompt/schema 演进（比如以后加 `evidence`）。如果拆成 15 个普通列：

- 每改一次 schema 就要改表结构（SQLite 改列很麻烦，`create_all` 也不会升级旧表，K 第 300 行踩过的坑）；
- 很多字段是可选/嵌套列表，拆列既丑又松。

所以用 SQLAlchemy 的 **`JSON` 列类型**：

```python
from sqlalchemy import JSON
result_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
```

- 写入时 SQLAlchemy 自动把 dict `json.dumps` 成文本；读出时自动 `json.loads` 回 dict，Python 侧始终拿到 dict；
- SQLite 没有原生 JSON 类型，实际存成 TEXT，但行为一致；以后换 PostgreSQL 就是真正的 JSONB。

**权衡**：schema 校验交给应用层的 Pydantic（写入前已经校验过），数据库不保证 JSON 内部字段；想按 JSON 内部字段高效查询/建索引也更麻烦。所以这张表只把**需要按列查询/过滤的字段**（target_type、target_id、analysis_type、created_at）提升为普通列，其余塞进 JSON。

### K39. 快照（snapshot）+ model_name：可复现与可审计

- `input_snapshot`：**把当时真正喂给 Agent 的 `input_data + context` 原样存下来**。因为 Issue 的标题/状态以后可能被改、被同步覆盖，事后再看数据库里的 Issue 已经不是当时的输入了；而且排查"为什么模型这么判"必须看当时的输入。
- `result_json`：当时模型的输出（或规则兜底结果），原样存。
- `model_name`：当时用的模型名（`llm.model`），以后换模型可对比效果。
- `created_at`：`server_default=func.now()`，数据库落库时填时间（复习 K14）。

这三个字段合起来回答一个问题：**"在什么输入、用什么模型、在什么时间，得出了什么结论"**——这就是可复现、可审计。

> 已知简化：本阶段 `model_name` 记的是配置的模型名；如果实际走了规则兜底，目前没单独标记（要标记需让 Agent 返回"来源"信息，后续可加）。

### K40. 追加写（append-only）vs 覆盖更新（upsert）

P3 同步 GitHub Issue 用的是 **upsert**（同一条更新、没有才插入，K24）——因为 Issue 是"实体"，只关心最新状态。

分析结果相反，用 **append-only**：每分析一次就**新插一行**，永不覆盖。因为每条分析是"一次事件/一次快照"，历史本身就是价值。

- 想拿"最新一次分析"？`order_by(AnalysisResult.created_at.desc()).first()`（或 `.limit(1)`）；
- 想做"分析历史"？`order_by(...desc()).all()` 返回列表；
- 不要试图把"最新分析"塞回 Issue 表的一列——那就丢掉了历史，也和 upsert 语义打架。

### K41. 多态关联：target_type + target_id

一张 `analysis_results` 表要同时服务未来的 Issue、PR、CI 分析（P7 多 Agent 都会产出分析结果），但不能给每类对象建一张表（`issue_analyses`、`pr_analyses`……）。参照项目的做法：

| 字段 | 作用 |
|---|---|
| `target_type` | 分析对象类型：`"issue"` / 未来 `"pull_request"` / `"workflow_run"` |
| `target_id` | 分析对象 id（本阶段存 `str(issue.github_issue_id)`） |
| `analysis_type` | 分析种类：`"issue_analysis"` / 未来 `"pr_review"` …（方便同一对象有多种分析） |

- **为什么 target_id 用字符串**：多态关联要求它能装下不同对象的 id（Issue 是整数、以后 PR/CI 可能是 UUID），字符串最通用，也避免"UUID 列收到 str/int"的类型坑（K 第 295 行）。
- **代价**：没有数据库级外键（`ForeignKey` 指向不了"好几张表"），对象删除后孤儿记录要应用层清理（参照项目删除仓库时手动删）。这是"一张通用表 vs 强约束"的经典取舍。
- 查询某 Issue 的历史必须**两个条件都带**：`target_type == "issue"` 且 `target_id == str(issue_id)`，只按 target_id 可能撞到别的类型。

### K42. 资源化的响应：返回 `analysis_id`

`POST /api/issues/{issue_id}/analyze` 原来是直接返回分析结果 dict；P5 改成：

```json
{ "analysis_id": "uuid", "result": { ...原 IssueAnalysisOutput... } }
```

- 这是 REST 的常见习惯：**创建了一个资源，就把它的 id 返回**，客户端之后能用它查详情、做跳转、引用（类似 POST /repos 返回仓库 id）。
- 响应 schema 用 `IssueAnalysisResponse(analysis_id, result: IssueAnalysisOutput)` 表达；`result` 虽然库里是 JSON dict，返回时仍用 Pydantic 校验一遍，保证接口契约不变。
- 注意这是**破坏性变更**：P4 的返回是平铺的 11 个字段，现在多包了一层；相关验证脚本/前端要跟着改。

另：**新增一张表是 `create_all` 安全的**——启动时只建缺失的表，不会动已有 `repositories` / `issues`（只有"改已有表的列"才需要删库重来或 Alembic，见 P3 的踩坑）。

### K43. P5 实战踩坑：SQLAlchemy filter 的 `and`、JSON 列、router 注册

1. **`.filter()` 里不能写 Python `and`**：
   ```python
   # 错：A == "issue" 返回 BinaryExpression，Python 的 and 会先 bool() 它
   .filter(AnalysisResult.target_type == "issue" and AnalysisResult.target_id == str(issue_id))
   # 对：多条件用逗号分隔（SQLAlchemy 自动 AND），或 from sqlalchemy import and_
   .filter(AnalysisResult.target_type == "issue", AnalysisResult.target_id == str(issue_id))
   ```
   报错：`TypeError: Boolean value of this clause is not defined`。原因：`==` 被 SQLAlchemy 重载成"生成 SQL 表达式"，表达式对象**故意不支持 `__bool__`**，防止你把 Python 逻辑和 SQL 逻辑混用。`or` 不能用逗号，要写 `or_(cond1, cond2)`。

2. **`default=dict` 只兜底不报错**：构造 `AnalysisResult(...)` 漏传 `result_json`，SQLAlchemy 插入时自动填 `{}`、`model_name` 填 `None`——接口 200 看似成功，但数据是空的；历史接口拿 `{}` 去校验 `IssueAnalysisOutput` 才会炸 `ResponseValidationError`。ORM 字段该传的要传齐（`result_json=analysis`、`model_name=issue_agent.llm.model`）。

3. **`JSON` 列读出就是 dict**：SQLAlchemy 已自动 `json.loads`，再手写 `json.loads(obj.result_json)` 会对 dict 调 `json.loads` → `TypeError`；直接返回 ORM 对象、靠 `AnalysisResultResponse(from_attributes=True)` 序列化即可。

4. **router 注册要对上对象**：`app.include_router(analyses.router, prefix="/api/analyses")` 别写成 `issues.router`——写错不会报错，只是新路由没挂上，请求会落到别的前缀相同的路由上（如 `/api/analyses/{uuid}` 撞到 issues 的 `int` 参数路由 → 422）。

5. **类型注解 vs `response_model`**：运行时 FastAPI 用 `response_model` 校验/序列化，函数返回注解写错不报错，但会误导阅读者与类型检查器——两处保持一致。

6. **`target_id` 统一 `str(...)`**：模型声明 `Mapped[str]`，写库/过滤都用 `str(issue.github_issue_id)`，别混 int（SQLite 动态类型可能"碰巧能用"，换 PostgreSQL 就报类型错）。