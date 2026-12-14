"""
Issue 的 Pydantic schema：接口收发数据的"形状"（传输层）。

注意用到的类型是 Python 原生类型（int 而非 BigInteger）——Fydantic 只认识 Python 类型，
数据库专用类型（BigInteger）只出现在 models.py 的 ORM 层（P3 踩过的坑，K16）。
"""
import uuid
from datetime import datetime

from pydantic import BaseModel


class IssueResponse(BaseModel):
    """响应模型：返回给客户端的 Issue 数据形状。

    为什么要有这么一层、不能直接把 ORM 对象甩出去：
    1. 收窄字段——ORM 对象里可能有 repo_id、github_issue_id 等内部/外键字段，按需暴露。
    2. 类型转换由 FastAPI 自动完成（datetime → 字符串 JSON）。
    注意本模型只声明"要返回什么"，不包含代码逻辑。
    """

    repo_id: uuid.UUID  # 所属仓库 id
    github_issue_id: int  # GitHub 方的稳定 id（用来 upsert 识别同一条）
    title: str  # Issue 标题
    state: str  # 状态：open / closed
    created_at: datetime  # 创建时间（GitHub 的 UTC 时间已转成 datetime）
    author: str  # 作者（从 user.login 提取）