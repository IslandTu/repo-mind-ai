"""
Pydantic schema：接口收发数据的"形状"（传输层，见 K16）。

和 db/models.py 的 ORM 模型分工不同：
- models 管"数据库表长什么样"（怎么存）。
- schemas 管"接口收了什么、回什么"（怎么传）。
当客户端 POST 数据进来、或我们要把 ORM 对象返回给客户端时，都在这一层校验/过滤。
"""
import uuid
from datetime import datetime

from pydantic import BaseModel


class RepoCreate(BaseModel):
    """请求模型：客户端 POST 创建仓库时必须传的字段。

    这里写什么字段，客户端就必须传什么；少了 FastAPI 自动 422，多了会被忽略。
    """

    name: str  # 仓库名，正是 Repository.name
    owner: str  # 仓库所有者，正是 Repository.owner


class RepoResponse(BaseModel):
    """响应模型：返回给客户端的数据形状。

    为什么必须单独设一层、不直接用 ORM 对象返回？
    1. ORM 对象带着 id/created_at 等内部字段，我们决定哪些暴露给前端。
    2. 面向客户端收窄字段 = 不泄漏内部结构（安全 + 职责清晰）。
    """

    id: uuid.UUID  # 主键，客户端要能拿到这个 id 去查/删
    name: str
    owner: str
    # 可选字段：仓库可能还没创建记录外的数据，给默认值避免 422
    created_at: datetime | None = None  # 数据库用 server_default 填的时间
    last_sync_at: datetime | None = None  # 上次同步时间，没同步过就是 None

    # Pydantic 关键配置：允许"从 ORM 对象直接构造本模型"。
    # 没有它，我们用 return repo（ORM 对象）时会报错——Pydantic 不知道从哪取字段。
    model_config = {"from_attributes": True}