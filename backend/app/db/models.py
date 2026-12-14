"""
数据模型文件（ORM 模型）：这里的每个类 = 数据库里的一张表。

两个职责：
1. 描述"这张表长什么样"——有哪些列、什么类型、什么约束。
2. 提供 Python 侧的类型安全操作入口——以后代码里写 repo = Repository(...) 就相当于往表里插入一行。

注意：模型必须继承 app.db.session 里的 Base，SQLAlchemy 才会把类"登记"成表（见 K12）。
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, BigInteger, String, func, Uuid, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Repository(Base):
    """GitHub 仓库表：一条记录 = 一个接入的仓库。"""

    __tablename__ = (
        "repositories"  # 数据库里实际的名字（类名 Repository 只是 Python 侧的叫法）
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),  # 列类型：真正的 UUID（不是字符串），见 K13
        primary_key=True,  # 主键
        default=uuid.uuid4,  # 插入时不传就自动生成 UUID；注意写函数体而非 uuid.uuid4()，见 K13
    )

    name: Mapped[str] = mapped_column(
        String(200),  # 定长字符串，上限 200 字符
        index=True,  # 建索引：以后按仓库名查询不走全表扫描（见 K12 索引）
        nullable=False,  # 必填字段，不允许 NULL
    )

    owner: Mapped[str] = mapped_column(
        String(200),
        index=True,  # owner 也是常见查询维度（按用户看他有哪些仓库），故建索引
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),  # 带时区的时间类型
        server_default=func.now(),  # 建表 DDL 里带 DEFAULT，落库时由数据库填，而非 Python 端（见 K14）
    )

    last_sync_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=True,  # 仓库可能还没同步过，允许 NULL（None 表示"从未同步"）
    )

    issues: Mapped[list["Issue"]] = relationship(back_populates="repo")


class Issue(Base):
    __tablename__ = "issues"
    repo_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("repositories.id"), index=True
    )
    github_issue_id: Mapped[str] = mapped_column(
        BigInteger, primary_key=True, index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=True)
    state: Mapped[str] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    author: Mapped[str] = mapped_column(String(200), nullable=True)

    repo: Mapped["Repository"] = relationship(back_populates="issues")
