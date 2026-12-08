"""
数据库会话层：整个数据层的工作台。

三件套（见 K11）：
- engine       —— 连接池，进程启动时建一次，负责管理底层数据库连接。
- SessionLocal —— 会话工厂（注意：是"生产会话的工厂"，不是会话本身）。
- get_db()     —— FastAPI 依赖注入函数：把"当前请求的会话"交给路由，用完全自动归还。
"""

from collections.abc import Generator  # 用于给 get_db 标注返回类型（生成器）

from sqlalchemy import create_engine  # 创建 Engine（跟数据库对话的入口）
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker  # ORM 三件套
from app.core.config import settings  # 项目配置（数据库地址等）


class Base(DeclarativeBase):
    """所有 ORM 模型的公共基类（"登记处"）。

    models.py 里每个模型都要 class Xxx(Base) 继承它，SQLAlchemy 才会把类注册成表。
    """

    # 不需要包体语句pass——类有了 docstring 就不是空类了（PIE790 检查点）


# 引擎：进程启动时创建一次，管理连接池（缓存的数据库连接）。它自己不做 CRUD。
engine = create_engine(
    settings.database_url,  # 数据库地址，来自 config（默认 SQLite 文件）
    pool_pre_ping=True,  # 取连接前先"ping"一下：连接长时间空闲会被数据库断开，先测活再复用
)


# 会话工厂（不是会话本身）。每次调用 SessionLocal() 产生一个全新的会话。
# autoflush=False：改动先攒在内存，commit 时才统一刷进数据库，避免中途意外 flush 造成问题。
# autocommit=False：不自动提交。必须显式 db.commit()，保证"要么全成功要么全回滚"的事务语义。
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI 依赖注入函数：产出"当前请求要用的数据库会话"。

    配合路由里的 `db: Session = Depends(get_db)` 使用，执行顺序：
      1. FastAPI 调用本函数，拿到 yield 出来的 db，注入路由参数；
      2. 路由执行（在这个会话里读写数据库）；
      3. 无论路由正常返回还是抛异常，finally 都保证 db.close() 执行——连接归还、绝不泄漏。

    这就是"路由里不需要自己记着关数据库"的原因（见 K11）。
    """
    db = (
        SessionLocal()
    )  # 每次请求一个独立会话（Session 有脏跟踪，不能跨请求共用，见 K11）
    try:
        yield db  # 把会话交给路由使用
    finally:
        db.close()  # 用完全自动归还
