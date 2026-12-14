"""
仓库同步服务（同步层，见 K16/K22）：把 GitHub 上的数据拉下来存进本地数据库。

分层职责：
- 取数（github/ 下）负责"从 GitHub 拿 JSON"；
- 本文件负责"把 JSON 映射进 ORM 对象并入库"——即 upsert（K24）。

核心设计：GitHub 上的数据是"远端真实状态"，本地库是"缓存副本"。
每次同步要保证库里跟 GitHub 一致，且不产生重复——所以用 upsert 模式。
"""
from datetime import datetime

from app.db.models import Issue, Repository
from app.services.github.issues import list_issues


async def sync_repos(db, repo: Repository, token: str | None = None):
    """把某个仓库的 Issue 从 GitHub 同步进本地库（幂等，可反复调用）。

    db    —— SQLAlchemy 会话（由路由的 Depends(get_db) 注入，见 K11）。
    repo  —— 要同步的仓库对象（它带 owner / name，决定去 GitHub 拉谁）。
    token —— 可选。公开仓库不传也能拉；私有仓库必须传。

    为什么是 async：内部要 `await list_issues`（httpx 网络调用），见 K25。
    """
    # ① 取数：调用取数层，拿到"远端最新状态"（list[dict]，GitHub 的 JSON）
    remote_issues = await list_issues(
        owner=repo.owner, repo=repo.name, token=token, limit=30
    )

    # ② upsert：对每一条远端数据，决定"插新的"还是"更新旧的"
    for item in remote_issues:
        # 先按"这个仓库 + GitHub 原始 id"查本地在不在（这才是识别同一条的钥匙，K24）
        issue = (
            db.query(Issue)
            .filter(
                Issue.repo_id == repo.id,  # 属于这个仓库
                Issue.github_issue_id == item.get("id"),  # GitHub 方的稳定 id
            )
            .one_or_none()  # 找到 1 条返回，没有返回 None，多条会抛异常（说明数据有问题）
        )

        if issue is None:
            # ③ Insert：本地还没有 → 新建，把 GitHub 的 JSON 字段映射进 ORM 对象
            issue = Issue(
                repo_id=repo.id,
                github_issue_id=item.get("id"),
                title=item.get("title"),
                state=item.get("state"),
                # GitHub 的时间是字符串 "2026-12-14T16:25:16Z"，要转成 datetime 才能进 DateTime 列。
                # "Z" 是 UTC 的笑名，fromisoformat 不认，先换成 +00:00（K14 同款思路）。
                created_at=datetime.fromisoformat(
                    item.get("created_at").replace("Z", "+00:00")
                ),
                # 作者信息藏在 item["user"]["login"]，不是顶层 author（P3 踩过的坑）。
                # (item.get("user") or {}) 防止 user 为 None 时崩溃。
                author=(item.get("user") or {}).get("login"),
                repo=repo,  # 顺便建立关系对象，ORM 会用它处理外键
            )
            db.add(issue)  # 登记进会话（不 commit 不会真写库，等最后统一提交）
        else:
            # ④ Update：本地已有 → 更新可变字段（标题/状态 GitHub 上可能改过）
            issue.title = item.get("title", issue.title)
            issue.state = item.get("state", issue.state)

    # ⑤ 统一提交：一个事务一次性写完，避免每循环一次就 commit（性能差，还可能留半截）
    db.commit()