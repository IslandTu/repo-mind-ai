"""
GitHub API 客户端：封装"向 GitHub 发 HTTP 请求"这件底层事。

设计意图（分层思想）：
- 本文件只关心"网络"——拼 URL、带请求头、处理响应，不关心业务。
- 上层（issues.py / pull_requests.py）只关心"取什么数据"，调用 client 的方法。
- 最上层（未来的 repos_sync.py）只关心"存进数据库"。
三层各管各的，谁都不越界（见 K16 的分层思想）。

为什么用 httpx 而不是 requests：
- httpx 支持 async/await，FastAPI 接口是 async 的，用它可以边等 GitHub 边处理其他请求。
- requests 是同步的，一个慢请求会阻塞整个应用（见 K20 异步概念）。
"""

import httpx
from typing import Any


class GitHubClient:
    def __init__(
        self, token: str | None = None, base_url: str | None = "https://api.github.com"
    ):
        """
        token    —— GitHub 个人访问令牌（可选）。公开仓库不需要，私有仓库才必填。
        base_url —— API 根地址。默认 GitHub 官方；企业版/代理可换，例如 Gitee 兼容 API。
        """
        self.token = token
        self.base_url = base_url

    def _headers(self) -> dict[str, str]:
        """
        拼装请求头。

        两行"必修课"（面试/写真实的 GitHub 集成都要知道）：
        1. Accept: application/vnd.github+json —— 告诉 GitHub"请返回官方 JSON 格式"。
        2. X-GitHub-Api-Version: 2022-11-28  —— 指定 API 版本。GitHub API 会演进，
           不指定版本将来行为可能变化；锁定版本保证你的代码行为稳定。
        3. 只有传了 token 才加 Authorization 头，公开仓库不加也能拉。
        """
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    async def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        """
        向 GitHub 发起一次 GET 请求并返回解析后的 JSON。

        path   —— API 路径，如 "/repos/octocat/Hello-World/issues"。
        params —— 查询参数（dict），httpx 会自动拼成 ?state=all&per_page=30 的 URL。
        raise_for_status() —— 状态码 4xx/5xx 直接抛异常，省得调用方自己检查。
        """
        # async with：httpx 的连接池会随请求结束自动释放，不会泄漏连接
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self.base_url}{path}",
                params=params,  # httpx 自动把 dict 编码成 URL 查询串
                headers=self._headers(),
            )
            response.raise_for_status()  # 非 2xx 直接抛，错误留给上层处理
            return response.json()  # 自动解析 JSON -> Python dict / list
