"""
分析相关的 Pydantic schema：定义 LLM 输出和接口收发的数据形状。

两部分：
1. P4：IssueDrafts / IssueAnalysisOutput —— 定义"LLM 必须按什么形状返回"，
   并用 model_validate 做双保险的第二道闸（K35）：
   - 字段缺失 / 枚举值不在 Literal 范围内 / confidence 越界都会抛 ValidationError，
     让上层回落到规则兜底；
   - 和 prompts.py 里描述的 JSON 结构一一对应，改字段时两边要同步改。
2. P5：AnalysisResultResponse（分析记录详情/历史列表）和 IssueAnalysisResponse（/analyze 响应），
   定义接口返回给客户端的数据形状。
（Literal = 只允许指定几个取值，比 str 严格，比如 conclusion 只能那几个中文短语。）
"""

import uuid
from typing import Literal, Any
from datetime import datetime


from pydantic import BaseModel, Field


class IssueDrafts(BaseModel):
    """建议草稿：只生成文字草稿，不执行任何外部写操作（评论/标签/关闭都要人工确认）。"""

    # 等待澄清时的评论草稿（可为空）
    clarification_comment: str | None = None
    # 进入开发时的任务拆分建议（可为空）
    task_breakdown: str | None = None


class IssueAnalysisOutput(BaseModel):
    """Issue 分析 Agent 的最终输出形状 = 接口返回的 JSON 结构。"""

    # 一句话结论
    summary: str
    # 分诊结论：只能取这几个枚举值（与 prompt 里的说明保持一致）
    conclusion: Literal["进入开发", "等待澄清", "关闭", "拆分", "合并到已有 Issue"]
    # 结论的理由（说明 WHY，不能只重复 conclusion）
    conclusion_reason: str
    # 问题分类
    category: Literal[
        "Bug", "Feature", "Question", "Documentation", "Refactor", "Test", "Ops"
    ]
    # 优先级
    priority: Literal["P0", "P1", "P2", "P3"]
    # 复杂度
    complexity: Literal["S", "M", "L", "XL"]
    # 建议负责人（目前没有团队画像，兜底写"待分配"）
    suggested_owner: str
    # 负责人建议的理由
    owner_reason: str
    # 可执行的下一步动作清单；default_factory=list 防止可变默认值共享（K13 同理）
    checklist: list[str] = Field(default_factory=list)
    # 草稿；default_factory=IssueDrafts 保证即使 LLM 没给也能补一个空的
    drafts: IssueDrafts = Field(default_factory=IssueDrafts)
    # 置信度：0~1 之间的小数（Field(ge=0, le=1) 让 Pydantic 做范围校验）
    confidence: float = Field(ge=0, le=1)


class AnalysisResultResponse(BaseModel):
    """分析记录详情/历史列表的响应形状（P5）：对应数据库 AnalysisResult 表。

    from_attributes=True 允许直接从 ORM 对象构造（和 RepoResponse 一样的做法，P2）。
    """

    id: uuid.UUID  # 分析记录主键（analysis_id）
    target_type: str  # 分析对象类型，如 "issue"
    target_id: str  # 分析对象 id，如 str(github_issue_id)
    analysis_type: str  # 分析种类，如 "issue_analysis"
    input_snapshot: dict[str, Any]  # 当时喂给 Agent 的输入+上下文快照
    result_json: dict[str, Any]  # 分析结果（原样 dict，JSON 列读出已是 dict）
    model_name: str | None = None  # 当时使用的模型名
    created_at: datetime | None = None  # 分析时间（数据库 server_default 生成）
    model_config = {"from_attributes": True}


class IssueAnalysisResponse(BaseModel):
    """POST /analyze 的响应形状（P5）：创建了分析记录，把 analysis_id 和结果一起返回（K42）。"""

    analysis_id: uuid.UUID  # 刚落库的分析记录 id，客户端可用于查详情/历史
    result: IssueAnalysisOutput  # 分析结果（仍按 P4 的 IssueAnalysisOutput 校验一遍）
