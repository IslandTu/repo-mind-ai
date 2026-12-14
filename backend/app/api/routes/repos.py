"""
Repository 的 API 路由（接口层，见 K16）。

职责：把 HTTP 请求 → 交给数据库（通过 get_db 注入会话）→ 返回 JSON。
关键设计：
- 用 APIRouter() 而不是 FastAPI()，这样能被 main.py 统一 include_router 挂载（K17）。
- 路由内的路径都是【相对 prefix】的：main.py 里 prefix="/api/repos" 会自动拼在每个路径前（K17 踩过的坑）。
- repo_id 必须标注 : UUID，FastAPI 才自动校验参数类型（非法 UUID 直接 422）。
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.models import Repository
from app.db.session import get_db
from app.schemas.repos import RepoCreate, RepoResponse
from app.services.repos_sync import sync_repos

router = APIRouter()


@router.post("", response_model=RepoResponse)
async def create_repo(
    payload: RepoCreate, db: Session = Depends(get_db)
) -> RepoResponse:
    """创建仓库：POST /api/repos。

    payload —— 请求体。FastAPI 按 RepoCreate 自动校验并注入（不是字符串，是解析好的对象）。
    db      —— 依赖注入给的会话（get_db 保证用完全自动关闭，见 K11）。
    """
    # 关键：payload 是 Pydantic 模型，db.add() 只认 ORM 模型，必须先"转换"（K16 踩的坑）
    repo = Repository(name=payload.name, owner=payload.owner)
    db.add(repo)  # 会话里登记这项待插入
    db.commit()  # 真正写入数据库
    db.refresh(
        repo
    )  # 重新从库读一次：created_at 是 server_default 数据库填的，commit 后要刷新才能拿到
    return repo  # FastAPI 按 response_model=RepoResponse 把 ORM 对象序列化成 JSON（from_attributes）


@router.get("", response_model=list[RepoResponse])
async def get_repo_list(db: Session = Depends(get_db)) -> list[RepoResponse]:
    """列出全部仓库：GET /api/repos。"""
    return db.query(
        Repository
    ).all()  # ORM：查全部行，返回对象列表（各字段见 models.py）


@router.get("/{repo_id}", response_model=RepoResponse)
async def get_repo(repo_id: UUID, db: Session = Depends(get_db)) -> RepoResponse:
    """查询单个仓库：GET /api/repos/{repo_id}。

    repo_id: UUID —— 类型注解让 FastAPI 自动校验：不是合法 UUID 直接返回 422，进不了这里。
    """
    # db.get(Repository, repo_id)：SQLAlchemy 2.0 按主键查，查不到返回 None（K18）。
    # 比 db.query().filter().first() 简洁；不用我们自己判断 Query 是真是假。
    repo = db.get(Repository, repo_id)
    if repo is None:
        # HTTPException：中断并返回 404 + 标准 JSON {"detail": "..."}，后面的代码不执行（K19）
        raise HTTPException(status_code=404, detail="仓库不存在")
    return repo


@router.delete("/{repo_id}", status_code=204)
async def delete_repo(repo_id: UUID, db: Session = Depends(get_db)) -> None:
    """删除仓库：DELETE /api/repos/{repo_id}。

    status_code=204：删除成功无响应体（REST 惯例，K19）。
    返回值 None + 204：FastAPI 不序列化任何东西给客户端。
    """
    repo = db.get(Repository, repo_id)
    if repo is None:
        raise HTTPException(status_code=404, detail="仓库不存在")
    db.delete(repo)  # 会话里登记删除
    db.commit()  # 真正执行 DELETE SQL
    # 注意：这里不需要 db.refresh()——记录都删了，没有东西可刷新（P2 踩过的坑）


@router.post("/{repo_id}/sync")
async def sync_repo(repo_id: UUID, db: Session = Depends(get_db)) -> dict:
    """手动触发仓库同步：POST /api/repos/{repo_id}/sync。

    作用：把该仓库在 GitHub 上的 Issue 拉到本地库（调 sync_repos 做 upsert）。
    为什么是 async + await？因为 sync_repos 内部 await list_issues（httpx 网络调用），
    所以本接口必须 async 才能 await 它（K25、K26——绝不 in asyncio.run 包一层）。
    """
    repo = db.get(Repository, repo_id)  # 先确认仓库存在（按主键查，K18）
    if repo is None:
        raise HTTPException(status_code=404, detail="仓库不存在")

    await sync_repos(db, repo)  # 直接 await——我们已经在 FastAPI 的事件循环里了（K26）
    return {"message": "同步完成"}
