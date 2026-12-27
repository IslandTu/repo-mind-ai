"""
应用入口：创建 FastAPI 实例，挂载静态资源，注册业务路由。

启动方式：`uv run uvicorn app.main:app --reload`（见 K3 的 uvicorn 语法解读）。
分为三类路由：
1. 文档类（/docs、/redoc）：离线版 API 文档页，见 K6。
2. 静态资源（/static）：Swagger/ReDoc 的 js/css 文件服务器，见 K9。
3. 业务类（/、/api/health）：真正的接口，后续的 GitHub/分析接口都挂在这里。
"""

from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
from fastapi.staticfiles import StaticFiles
from app.db.session import Base, engine
import app.db.models


from app.api.routes import repos, issues, analyses


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


# 静态资源目录：相对本文件（app/main.py）定位，
# 无论从哪个目录启动 uvicorn 都能找到，不依赖"当前工作目录"（见 K6）
STATIC_DIR = Path(__file__).resolve().parent / "static"

# docs_url=None / redoc_url=None：关闭 FastAPI 自带的两个文档页。
# 它们默认都从外网 CDN（cdn.jsdelivr.net）拉前端资源，国内被墙会坏；
# 所以我们自己写 /docs、/redoc 两条路由，全部用本地资源（见 K6 笔记）
app = FastAPI(docs_url=None, redoc_url=None, lifespan=lifespan)

# 挂载"文件服务器"：网址 /static/xxx -> 磁盘上的 app/static/xxx。
# 静态文件（js / css / 图片）不需要后端计算，原样发给浏览器即可
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(repos.router, prefix="/api/repos", tags=["repos"])
app.include_router(issues.router, prefix="/api/issues", tags=["issues"])
app.include_router(analyses.router, prefix="/api/analyses", tags=["analyses"])


@app.get("/docs", include_in_schema=False)
def custom_swagger_ui_html():
    # get_swagger_ui_html：生成 Swagger UI 的 HTML 壳。
    # swagger_js_url / swagger_css_url 只在这个函数上提供（FastAPI 构造器里没有），
    # 指到我们自己的 /static 就实现了官方自带 /docs 做不到的离线加载
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title="RepoMind AI - Swagger UI",
        swagger_js_url="/static/swagger-ui/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui/swagger-ui.css",
        # 默认 favicon 也在外网（fastapi.tiangolo.com），置空让浏览器不再去拉，保证零外网
        swagger_favicon_url="",
    )


@app.get("/redoc", include_in_schema=False)
def custom_redoc_html():
    # get_redoc_html：生成 ReDoc 的 HTML 壳，js 指到本地资源。
    # with_google_fonts=False：默认它还会去拉 Google Fonts（国内也不稳），关掉改用系统字体
    return get_redoc_html(
        openapi_url=app.openapi_url,
        title="RepoMind AI - ReDoc",
        redoc_js_url="/static/redoc/redoc.standalone.js",
        # 默认 favicon 也在外网（fastapi.tiangolo.com），置空禁用，保证零外网
        redoc_favicon_url="",
        with_google_fonts=False,
    )


@app.get("/")
def root():
    return {"message": "RepoMind AI 后端已启动"}


@app.get("/api/health")
def health():
    return {"status": "ok"}
