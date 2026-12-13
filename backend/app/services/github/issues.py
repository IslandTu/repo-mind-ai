"""
GitHub Issue 数据加载器（分层中的"取数层"）。

职责：只知道"怎么从 GitHub 拿 Issue"，不知道"怎么存进数据库"。
数据入库属于 repos_sync 那层（P3-2 会写）。
"""
from app.services.github.client import GitHubClient


async def list_issues(
    owner: str, repo: str, token: str | None = None, limit=30
) -> list[dict]:
    """
    拉取一个 GitHub 仓库的 Issue 列表。

    owner —— 仓库所有者（用户名或组织名），如 "octocat"。
    repo  —— 仓库名，如 "Hello-World"。
    token —— 可选。公开仓库不传也能拉；私有仓库必须传。
    limit —— 一次最多拉多少条（per_page 上限 100）。

    GitHub API 路径：GET /repos/{owner}/{repo}/issues
    最关键的一行在 return：
    GitHub 内部把 Pull Request 实现成"特殊的 Issue"，所以 /issues 返回里会混入 PR。
    过滤掉带 pull_request 字段的条目，保证拿到的都是真 Issue。
    """
    client = GitHubClient(token)
    items = await client.get(
        f"/repos/{owner}/{repo}/issues",
        # state=all 要求拉全部状态；per_page 控制每页条数（httpx 会拼进 URL 查询串）
        params={"state": "all", "per_page": limit},
    )
    # 列表推导式过滤：dict 里有 "pull_request" 键就说明它是 PR 而非 Issue
    return [i for i in items if "pull_request" not in i]