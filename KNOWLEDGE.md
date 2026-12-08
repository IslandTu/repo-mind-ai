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

## P1 数据层（待补充）