"""
数据模型文件（ORM 模型）：这里的每个类 = 数据库里的一张表。

两个职责：
1. 描述"这张表长什么样"——有哪些列、什么类型、什么约束。
2. 提供 Python 侧的类型安全操作入口——以后代码里写 repo = Repository(...) 就相当于往表里插入一行。

注意：模型必须继承 app.db.session 里的 Base，SQLAlchemy 才会把类"登记"成表（见 K12）。
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, BigInteger, String, func, Uuid, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Repository(Base):
    """GitHub 仓库表：一条记录 = 一个接入的仓库。"""

    __tablename__ = (
        "repositories"  # 数据库里实际的名字（类名 Repository 只是 Python 侧的叫法）
    )

    id: Mapped[uuid.UUID] = (
        mapped_column(  # Mapped 是类型标注(给人和工具看的)，mapped_column 是列定义(给数据库看的)
            Uuid(as_uuid=True),  # 列类型：真正的 UUID（不是字符串），见 K13
            primary_key=True,  # 主键
            default=uuid.uuid4,  # 插入时不传就自动生成 UUID；注意写函数体而非 uuid.uuid4()，见 K13
        )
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
    """GitHub Issue 表（P3）：一条记录 = 某个仓库下的一个 Issue。

    主键直接用 GitHub 方的 github_issue_id（BigInteger），方便同步时按它 upsert（K24）。
    """

    __tablename__ = "issues"

    repo_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("repositories.id"),  # 外键：指向所属仓库（K23）
        index=True,  # 按仓库查 Issue 是高频操作，建索引
    )
    github_issue_id: Mapped[str] = mapped_column(
        BigInteger,  # 注意注解写 str 是历史写法，列类型是 BigInteger(int)；路由参数用 int
        primary_key=True,
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=True)  # Issue 标题
    state: Mapped[str] = mapped_column(String(200), nullable=True)  # 状态：open / closed
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)  # GitHub 创建时间（同步时从 ISO 字符串转成 datetime）
    )
    author: Mapped[str] = mapped_column(String(200), nullable=True)  # 作者登录名

    # 关系：多对一，指回所属仓库；与 Repository.issues 配对（back_populates，K23）
    repo: Mapped["Repository"] = relationship(back_populates="issues")


class AnalysisResult(Base):
    """分析结果快照表（P5）：一条记录 = 对某个对象（Issue/未来的 PR/CI）做的一次分析。

    为什么单独建表而不是把结果塞回 Issue 表：
    - 分析是"一次事件/一次快照"，用追加写（每次新插一行）保留完整历史（K40）；
    - 一张表通过 target_type + target_id 通吃多种对象（多态关联，K41）；
    - 会变的结构化内容放 JSON 列，需要查询的字段才提成普通列（K38）。
    """

    __tablename__ = "analysis_results"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),  # 真正的 UUID 类型
        index=True,
        primary_key=True,  # 主键：analysis_id，返回给客户端用于查详情
        default=uuid.uuid4,  # 不传自动生成（写函数体不是函数调用，见 K13）
    )

    # 多态关联：分析对象是谁（K41）
    target_type: Mapped[str] = mapped_column(
        String(80), index=True  # 对象类型：本阶段 "issue"，以后可 "pull_request" / "workflow_run"
    )
    target_id: Mapped[str] = mapped_column(
        String(120), index=True  # 对象 id：本阶段存 str(github_issue_id)；用字符串兼容不同对象的 id 类型
    )
    analysis_type: Mapped[str] = mapped_column(
        String(100), index=True  # 分析种类：本阶段 "issue_analysis"，以后可 "pr_review" 等
    )

    # 结构化快照内容：用 JSON 列存，避免 schema 一变就要改表结构（K38）
    input_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSON, default=dict  # 当时喂给 Agent 的 input_data + context，保证可复现/可审计（K39）
    )
    result_json: Mapped[dict[str, Any]] = mapped_column(
        JSON, default=dict  # 当时的分析结果 dict（LLM 或规则兜底），原样保存
    )

    model_name: Mapped[str] = mapped_column(
        String(200),
        nullable=True,  # 当时用的模型名；以后换模型/对比效果时用（可空，兼容历史数据）
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),  # 由数据库在落库时填时间（K14）
    )
