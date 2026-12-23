"""
Agent 抽象基类：给所有 Agent 立一张"标准脸"（P4）。

为什么要抽象基类（ABC，K34）：
- 以后 P7 多 Agent 时会有 PR 审查 Agent、CI 排障 Agent、周报 Agent……
  它们都继承 BaseAgent，都有同一个 async run(input_data, context) 入口，
  调度器就能统一调用，不用为每个 Agent 写一套 if-else。
- @abstractmethod 强制子类必须实现 run：忘了写，实例化时直接 TypeError，
  把错误从"运行到一半"提前到"一出生"。
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseAgent(ABC):
    """所有 Agent 的基类：声明类属性 + 统一入口 run + 通用错误处理。"""

    # 子类需要赋值的类属性（下面只是类型注解，没有默认值，子类要自己填）：
    name: str  # Agent 名字（日志/错误响应里标识谁出错了）
    description: str  # 一句话职责说明
    available_tools: list[str]  # 可用的工具名列表（P6 接检索工具后再填）

    @abstractmethod
    async def run(
        self, input_data: dict[str, Any], context: dict[str, Any]
    ) -> dict[str, Any]:
        """Agent 的唯一对外入口：吃 input_data（待处理对象）+ context（额外上下文），返回 dict。

        声明成 async：内部通常要 await LLM/网络调用（K25）。
        """
        return {}

    def handle_error(self, error: Exception, context: dict[str, Any]) -> dict[str, Any]:
        """通用错误处理：把异常转成统一结构，避免异常直接冒泡成 500。"""
        return {
            "error": str(error),
            "agent": self.name,
        }
