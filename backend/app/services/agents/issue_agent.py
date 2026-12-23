"""
Issue 分析 Agent：读懂一个 GitHub Issue，输出结构化建议（P4）。

整体流程（K33）：
1. 先用纯规则算出一份"兜底结果" fallback（保证接口永远有合法输出，K36）；
2. 再调 LLM（chat_json）让它按 IssueAnalysisOutput 的 JSON 结构分析；
3. LLM 成功且通过 Pydantic 校验 -> 用 LLM 结果；失败/为空 -> 用 fallback。

为什么要有 fallback：
- LLM 会没 key、会超时、会输出乱格式；"LLM 是增强，不是命脉"，
  不能因为外部服务不可用就让接口 500。

规则版 fallback 只在"标题 + 状态"上做判断（目前 Issue 表里只有这些字段），
写得简单够用即可——丰富上下文是 P5/P6（RAG、团队画像）的事。
"""

from typing import Any

from app.schemas.analysis import IssueDrafts, IssueAnalysisOutput
from app.services.agents.base import BaseAgent
from app.services.llm.client import LLMClient
from app.services.llm.prompts import ISSUE_ANALYSIS_PROMPT


class IssueAgent(BaseAgent):
    """Issue 分析 Agent：LLM 分析为主，规则兜底为保底。"""

    # 继承 BaseAgent 要求的类属性（K34）
    name = "issue_analyze_agent"
    description = (
        "分析 GitHub Issue 的分诊结论、优先级、复杂度、负责人、证据和下一步动作。"
    )
    available_tools = []  # 目前不接检索工具（P6 再接）

    def __init__(self, llm: LLMClient | None = None) -> None:
        # 允许注入 LLMClient，方便测试时替换成假的/无 key 的客户端
        self.llm = llm or LLMClient()

    async def run(
        self, input_data: dict[str, Any], context: dict[str, Any]
    ) -> dict[str, Any]:
        """统一入口：先准备兜底结果，再尝试 LLM，校验失败就回落。"""
        # 1. 先算规则兜底：保证无论后面发生什么，手上都有一份合法结果
        fallback = self._fallback_analysis(input_data, context)
        try:
            # 2. 调 LLM：把 Issue 信息和上下文打包交给 chat_json（失败/没 key 返回 {}）
            llm_output = await self.llm.chat_json(
                ISSUE_ANALYSIS_PROMPT,
                {"issue": input_data, "context": context},
            )
            # 3. LLM 没返回（没 key / 网络错 / 输出非 JSON）→ 直接用兜底
            if not llm_output:
                return fallback
            # 4. Pydantic 校验输出形状；通过后 model_dump() 转回 dict 交还调用方
            #    （校验失败会抛 ValidationError，被下面的 except 接住走兜底）
            return IssueAnalysisOutput.model_validate(llm_output).model_dump()
        except Exception:
            # LLM 输出缺字段/枚举非法/类型不对等 → 统一回落到规则兜底
            return fallback

    def _fallback_analysis(
        self, input_data: dict[str, Any], context: dict[str, Any]
    ) -> dict[str, Any]:
        """纯规则兜底分析：用几条 if/elif 关键词规则拼出完整、合法的输出 dict。"""
        # 取标题并转小写做关键词匹配；labels 目前可能没有，默认空列表
        title = str(input_data.get("title") or "").strip()
        text = title.lower()
        labels = [label.lower() for label in input_data.get("labels", [])]

        # 各维度分别用规则判定（每个都是独立方法，方便单独看懂和测试）
        category = self._classify_category(text, labels)
        priority = self._classify_priority(text, labels)
        complexity = self._estimate_complexity(text, labels)
        suggested_owner, owner_reason = self._suggest_owner(input_data, text, context)
        conclusion, conclusion_reason = self._choose_conclusion(
            input_data, text, labels
        )
        checklist = self._build_checklist(conclusion, category)
        drafts = self._build_drafts(input_data, conclusion, checklist)

        # 直接用 Pydantic 模型构造再 model_dump()：让 schema 保证返回值字段齐全、枚举合法
        return IssueAnalysisOutput(
            summary=f"Issue「{title}」的规则兜底分析结果：{conclusion}。",
            conclusion=conclusion,
            conclusion_reason=conclusion_reason,
            category=category,
            priority=priority,
            complexity=complexity,
            suggested_owner=suggested_owner,
            owner_reason=owner_reason,
            checklist=checklist,
            drafts=drafts,
            confidence=0.4,  # 规则结果没有模型推理，置信度固定给低分
        ).model_dump()

    def _classify_category(self, text: str, labels: list[str]) -> str:
        """按关键词规则判断问题分类：按顺序首个命中即返回，都不中默认 Feature。"""
        joined = " ".join(labels) + " " + text
        rules = [
            (
                "Bug",
                [
                    "bug",
                    "error",
                    "fail",
                    "crash",
                    "fix",
                    "报错",
                    "崩溃",
                    "异常",
                    "失败",
                ],
            ),
            ("Documentation", ["doc", "readme", "文档", "说明"]),
            ("Test", ["test", "测试"]),
            ("Ops", ["ci", "workflow", "deploy", "docker", "权限"]),
            ("Refactor", ["refactor", "重构"]),
            ("Feature", ["feature", "enhancement", "需求", "新增", "建议"]),
            ("Question", ["question", "how", "为什么", "怎么"]),
        ]
        for category, tokens in rules:
            if any(token in joined for token in tokens):
                return category
        return "Feature"

    def _classify_priority(self, text: str, labels: list[str]) -> str:
        """按关键词规则判断优先级：P0 最严重 → P3 最低，未命中默认 P2。"""
        joined = " ".join(labels) + " " + text
        rules = [
            (
                "P0",
                [
                    "p0",
                    "sev0",
                    "critical",
                    "security",
                    "data loss",
                    "数据丢失",
                    "全量不可用",
                    "安全",
                ],
            ),
            (
                "P1",
                [
                    "p1",
                    "sev1",
                    "crash",
                    "cannot login",
                    "500",
                    "生产",
                    "阻塞",
                    "无法",
                    "blocker",
                ],
            ),
            ("P3", ["p3", "minor", "polish", "typo", "文案", "低优", "微调"]),
        ]
        for priority, tokens in rules:
            if any(token in joined for token in tokens):
                return priority
        return "P2"

    def _estimate_complexity(self, text: str, labels: list[str]) -> str:
        """按关键词和标题长度粗估复杂度：XL/L/S，默认 M。"""
        joined = " ".join(labels) + " " + text
        # 架构级/迁移类关键词 → 最高复杂度 XL
        if any(
            token in joined
            for token in [
                "xl",
                "architecture",
                "migration",
                "rewrite",
                "跨模块",
                "架构",
            ]
        ):
            return "XL"
        # 集成/多模块类关键词 → L
        if any(
            token in joined
            for token in ["large", "complex", "integration", "schema", "多模块"]
        ):
            return "L"
        # 短且是文档/文案类小改动 → S
        if len(text) < 280 and any(
            token in joined for token in ["typo", "copy", "文案", "doc"]
        ):
            return "S"
        # 其余按标题长度：短标题 M，长标题（信息多）L
        return "M" if len(text) < 1400 else "L"

    def _choose_conclusion(
        self,
        input_data: dict[str, Any],
        text: str,
        labels: list[str],
    ) -> tuple[str, str]:
        """决定分诊结论和理由：关闭 > 等待澄清 > 进入开发（固定优先级判断）。"""
        state = str(input_data.get("state") or "").lower()
        joined = " ".join(labels) + " " + text
        # ① 已关闭，或标题带"无效/不处理"信号 → 关闭
        if state == "closed" or any(
            token in joined
            for token in [
                "invalid",
                "wontfix",
                "won't fix",
                "not planned",
                "无效",
                "不处理",
            ]
        ):
            return "关闭", "Issue 已关闭或带有无效/不处理信号，建议归档并保留关闭说明。"
        # ② 标题太短或只有模糊词（bug/help 等）→ 信息不足，等待澄清
        #    注意这里的 `in set` 本身就是布尔表达式，直接用，不要套 any()（K36）
        if len(text.strip()) < 10 or text.strip() in {"bug", "help", "问题", "issue"}:
            return "等待澄清", "标题信息不足，缺少复现步骤/验收标准"
        # ③ 默认：标题已指向明确问题，可进入开发
        return "进入开发", "Issue 标题已指向明确问题，可进入开发流程"

    def _suggest_owner(
        self, input_data: dict[str, Any], issue_text: str, context: dict[str, Any]
    ) -> tuple[str, str]:
        """负责人建议：目前没有团队画像数据，统一返回"待分配"避免编造（遵循 prompt 红线）。"""
        return (
            "待分配",
            "当前 Issue 未接入团队成员画像，需人工确认负责人。",
        )

    def _build_checklist(self, conclusion: str, category: str) -> list[str]:
        """按结论/分类套模板生成可执行的下一步清单。"""
        if conclusion == "等待澄清":
            return [
                "请补充问题背景、影响范围和用户场景。",
                "Bug 类问题补充复现步骤、期望结果、实际结果和日志/截图。",
                "Feature 类需求补充验收标准和非目标范围。",
                "澄清后重新运行 Issue Agent 分析。",
            ]
        if conclusion == "关闭":
            return [
                "确认关闭原因是无效、重复、已完成还是不计划处理。",
                "补充一条简短关闭评论，说明依据和替代路径。",
                "经人工确认后更新标签或关闭 Issue。",
            ]
        # 进入开发：通用步骤模板
        baseline = [
            "确认 Issue 验收标准和不做范围。",
            "定位相关代码/文档位置并补充设计备注。",
            "创建开发分支并实现最小修复/功能增量。",
            "补充自动化测试或手工验证步骤。",
            "提交 PR 并在描述中关联该 Issue。",
        ]
        # Bug 类在实现前多一步：先写能复现问题的失败测试
        if category == "Bug":
            baseline.insert(2, "先写一个能复现问题的失败测试或最小复现脚本。")
        return baseline

    def _build_drafts(
        self, input_data: dict[str, Any], conclusion: str, checklist: list[str]
    ) -> IssueDrafts:
        """根据结论生成可选草稿：等待澄清→评论草稿；进入开发→任务拆分建议。"""
        # 我们的 Issue 没有 number 字段，用 github_issue_id 标识编号（P4 踩过的坑，K36）
        github_issue_id = input_data.get("github_issue_id")
        title = str(input_data.get("title") or "该 Issue")
        clarification = None
        task_breakdown = None
        if conclusion == "等待澄清":
            clarification = (
                f"针对 Issue #{github_issue_id} {title}，目前信息还不足以直接进入开发。"
                "请补充：影响范围、复现步骤/使用场景、期望结果、实际结果，以及是否有日志、截图或相关版本信息。"
            )
        if conclusion == "进入开发":
            task_breakdown = "建议步骤：\n" + "\n".join(f"- {x}" for x in checklist)
        return IssueDrafts(
            clarification_comment=clarification, task_breakdown=task_breakdown
        )
